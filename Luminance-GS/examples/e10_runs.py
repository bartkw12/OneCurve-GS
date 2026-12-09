"""E10 batch runner: train each fixed-target arm through e10_train.py, then re-score it through e10_train.py
(Implementation_guides/A4_enhancer_target_plan.md, sections 7.2 and 7.3). Resumable like run_rung0.py: a run is skipped
when its stats/val_step{max-1}.json exists (an incomplete run folder is deleted and redone), a re-score when its
rescore/val_summary.json exists. Logs go to <root>/logs/, a status line per run to <root>/runs.csv, and a file
<root>/STOP stops it before the next run. Nothing here is imported by the main code; run_rung0.py and rescore_runs.py
are only imported (VARIANTS["rung2id"], MODEL_FLAGS), never changed.

Root: results/enhfit/ (or a git-ignored results/enhfit/smoke*/). The re-score passes the run's own target folder and
kind from its cfg.json (a run without them is refused), with the LOM reference depth results/rung0/<scene>_baseline_seed0.

    python e10_runs.py --variants enhfit enhraw r2idfix --dry_run
    python e10_runs.py --variants enhfit enhraw r2idfix [enhfitrgb]
    python e10_runs.py --root ../results/enhfit/smoke_e10 --targets ../results/enhfit/smoke_a4_linear/targets \\
        --scenes buu --seeds 0 --max_steps 300 --variants enhfit enhraw r2idfix enhfitrgb      (smoke)
"""

import argparse
import csv
import json
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from protected import refuse_finished  # noqa: E402
from paths import portable  # noqa: E402  (M7 7b: cfg.json's recorded paths, read in this clone)
from rescore_runs import MODEL_FLAGS  # noqa: E402  (imported only)
from run_rung0 import VARIANTS as RUNG0_VARIANTS  # noqa: E402  (imported only)

RESULTS = EXAMPLES.parent / "results"
ENHFIT = RESULTS / "enhfit"
DATA = EXAMPLES.parent / "data" / "LOM_full"
RUNG0 = RESULTS / "rung0"
SCENES = ["buu", "chair", "sofa", "bike", "shrub"]  # decision scenes first, shrub (tier 3) last
BASE = RUNG0_VARIANTS["rung2id"]  # ["--curve_model", "rung2", "--rung2_F_init", "identity"]
KIND = {"enhfit": "fit", "enhraw": "raw", "enhfitrgb": "fitrgb", "r2idfix": "r2idfix_seed{seed}"}


def run_name(scene: str, variant: str, seed: int) -> str:
    return f"{scene}_{variant}_seed{seed}"


def guard_root(root: Path) -> Path:
    root = refuse_finished(root, "e10_runs")
    if not (root == ENHFIT.resolve() or (root.parent == ENHFIT.resolve() and root.name.startswith("smoke"))):
        raise SystemExit(f"[e10_runs] refusing root {root}: use results/enhfit or results/enhfit/smoke*")
    return root


def rescore_cmd(run_dir: Path) -> list:
    cfg = json.loads((run_dir / "cfg.json").read_text())
    if not cfg.get("pseudo_target_dir") or not cfg.get("e10_kind"):
        raise SystemExit(f"[e10_runs] {run_dir.name}: cfg.json has no E10 target (not an e10_train.py run)")
    scene = portable(cfg["data_dir"]).name
    cmd = [sys.executable, "e10_train.py", "--pseudo_target_dir", str(portable(cfg["pseudo_target_dir"])),
           "--e10_kind", cfg["e10_kind"],
           "--data_dir", str(portable(cfg["data_dir"])), "--exp_name", cfg["exp_name"], "--data_factor", str(cfg["data_factor"]),
           "--test_every", str(cfg["test_every"]), "--result_dir", str(run_dir / "rescore"),
           "--rescore_run", str(run_dir), "--ref_depth_run", str(RUNG0 / f"{scene}_baseline_seed0")]
    for flag in MODEL_FLAGS:  # never pass a null value as the text "None"
        if cfg.get(flag) is not None:
            cmd += [f"--{flag}", str(cfg[flag])]
    return cmd


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", nargs="+", default=SCENES, choices=SCENES)
    ap.add_argument("--variants", nargs="+", required=True, choices=list(KIND))
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--max_steps", type=int, default=10_000)
    ap.add_argument("--root", type=Path, default=ENHFIT)
    ap.add_argument("--targets", type=Path, default=ENHFIT / "targets")
    ap.add_argument("--dry_run", action="store_true")
    args = ap.parse_args()
    root = guard_root(args.root)
    targets = args.targets.resolve()
    if not (targets / "manifest.json").exists():
        raise SystemExit(f"[e10_runs] no manifest.json in {targets} (run enhancer_fit.py first)")
    if any(s not in (0, 1, 2) for s in args.seeds):
        raise SystemExit("[e10_runs] r2idfix's targets exist for seeds 0-2 only; E10 uses seeds 0-2")
    (root / "logs").mkdir(parents=True, exist_ok=True)
    status_path = root / "runs.csv"
    new_status = not status_path.exists()

    # seed-major order, decision scenes before shrub within each seed block
    jobs = [(sc, v, s) for s in args.seeds for sc in args.scenes for v in args.variants]
    done_file = f"val_step{args.max_steps - 1:04d}.json"
    todo = [j for j in jobs if not (root / run_name(*j) / "stats" / done_file).exists()]
    print(f"[e10_runs] {len(jobs)} runs, {len(jobs) - len(todo)} already trained, {len(todo)} to go -> {root}")
    stop_file = root / "STOP"
    for k, (scene, variant, seed) in enumerate(jobs, 1):
        name = run_name(scene, variant, seed)
        run_dir = root / name
        if not args.dry_run and stop_file.exists():
            print(f"[e10_runs] {stop_file} exists: stopping before {name}. Delete it and rerun the same command.", flush=True)
            break
        kind = KIND[variant].format(seed=seed)
        if (scene, variant, seed) in todo:
            cmd = [sys.executable, "e10_train.py", "--pseudo_target_dir", str(targets), "--e10_kind", kind,
                   "--data_dir", str(DATA / scene), "--exp_name", "low", "--result_dir", str(run_dir),
                   "--seed", str(seed), "--max_steps", str(args.max_steps), "--diagnostics"] + BASE
            if args.max_steps != 10_000:
                cmd += ["--eval_steps", str(args.max_steps), "--save_steps", str(args.max_steps),
                        "--diag_steps", "1", str(args.max_steps)]
            print(f"[e10_runs] ({k}/{len(jobs)}) {datetime.now():%H:%M:%S} {name} [{kind}]", flush=True)
            if args.dry_run:
                print("    " + " ".join(cmd))
                continue
            if run_dir.exists():
                shutil.rmtree(run_dir)  # incomplete earlier attempt
            tic = time.time()
            with open(root / "logs" / f"{name}.log", "w", encoding="utf-8", errors="replace") as log:
                ret = subprocess.call(cmd, cwd=EXAMPLES, stdout=log, stderr=subprocess.STDOUT)
            minutes = (time.time() - tic) / 60
            ok = ret == 0 and (run_dir / "stats" / done_file).exists()
            print(f"[e10_runs]     {'done' if ok else 'FAILED (return code %d)' % ret} in {minutes:.1f} min", flush=True)
            with open(status_path, "a", newline="") as f:
                w = csv.writer(f)
                if new_status:
                    w.writerow(["finished", "run", "scene", "variant", "seed", "ok", "return_code", "minutes", "stage"])
                    new_status = False
                w.writerow([f"{datetime.now():%Y-%m-%d %H:%M:%S}", name, scene, variant, seed, ok, ret, f"{minutes:.2f}",
                            "train"])
            if not ok:
                continue
        elif args.dry_run:
            continue
        # re-score (the run's own target, from its cfg.json)
        if (run_dir / "rescore" / "val_summary.json").exists() or args.dry_run:
            continue
        if (run_dir / "rescore").exists():
            shutil.rmtree(run_dir / "rescore")  # incomplete earlier attempt
        tic = time.time()
        with open(root / "logs" / f"rescore_{name}.log", "w", encoding="utf-8", errors="replace") as log:
            ret = subprocess.call(rescore_cmd(run_dir), cwd=EXAMPLES, stdout=log, stderr=subprocess.STDOUT)
        ok = ret == 0 and (run_dir / "rescore" / "val_summary.json").exists()
        print(f"[e10_runs]     re-score {'done' if ok else 'FAILED (return code %d)' % ret} in {time.time() - tic:.0f} s",
              flush=True)
    print("[e10_runs] stopped by the STOP file" if not args.dry_run and stop_file.exists() else "[e10_runs] all done")


if __name__ == "__main__":
    main()
