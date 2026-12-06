"""E10: train (or re-score) rung2id with a fixed per-view pseudo-target, through a wrapper of the UNCHANGED trainer
(Implementation_guides/A4_enhancer_target_plan.md, section 7; readings logged 2026-12-06, "A4/E10 step 0 and
predictions"). Exploratory; nothing here is imported by the main code.

simple_trainer_ours.py is imported as it is. E10Runner subclasses its Runner: after the parent's __init__ it loads the
targets A4 wrote (results/enhfit/targets/<scene>/, checked against manifest.json), and its rung2_forward calls the
parent's (so the curve and its loss are unchanged) and replaces only pixels_enh. The trainer's main() builds the runner
by name, so T.Runner = E10Runner makes training, the in-run diagnostics and the re-score (--rescore_run) all use the
fixed target (all go through curve_forward -> rung2_forward). With --rung2_attach none nothing rendered reaches the
pseudo-target, so the target is the only difference from rung2id.

Kinds (A4 plan 1.5): fit, fitrgb and r2idfix_seed{0,1,2} are [N, 3, 256] tables gathered at the input's 8-bit levels;
raw is the aligned Zero-DCE image of each view through raw.npz's anchor lookup.

    python e10_train.py --pseudo_target_dir ../results/enhfit/targets --e10_kind fit \\
        --data_dir ../data/LOM_full/buu --exp_name low --result_dir ../results/enhfit/buu_enhfit_seed0 --seed 0 \\
        --curve_model rung2 --rung2_F_init identity --diagnostics
--e10_passthrough (smoke only) loads and checks the targets but keeps the curve's own pixels_enh, to show that the
wrapper itself changes nothing (plan 7.3, check 2). Use e10_runs.py for batches and re-scores.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent
RESULTS = EXAMPLES.parent / "results"
ENHFIT = RESULTS / "enhfit"
LOM = EXAMPLES.parent / "data" / "LOM_full"
KINDS = ["fit", "fitrgb", "raw", "r2idfix_seed0", "r2idfix_seed1", "r2idfix_seed2"]
# rung2id's configuration (run_rung0.VARIANTS["rung2id"] on the Config defaults); anything else is refused
REQUIRED = {"curve_model": "rung2", "rung2_F_init": "identity", "rung3_zones": 1, "rung2_attach": "none",
            "rung2_color": "rgb", "rung2_prior": "F", "rung2_s_init": "measured", "rung2_knots": 32,
            "rung2_knot_spacing": "quadratic", "dark_branch": "shared", "patch_size": None, "batch_size": 1,
            "exp_name": "low", "rung3_target": "zone", "rung3_curves": "free", "detach_pseudo_target": False,
            "detach_curve_in_target": False, "freeze_color_basis": False}


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inside(p: Path, root: Path) -> bool:
    p, root = Path(p).resolve(), Path(root).resolve()
    return p == root or root in p.parents


def check_cfg(cfg, tdir: Path, kind: str):
    """Refuse anything but rung2id on LOM, with results and targets inside results/enhfit/ (before anything is written)."""
    bad = [f"--{k} {getattr(cfg, k)!r} (needs {v!r})" for k, v in REQUIRED.items() if getattr(cfg, k) != v]
    if not inside(cfg.data_dir, LOM):
        bad.append(f"--data_dir {cfg.data_dir} (needs a scene under {LOM})")
    if not inside(cfg.result_dir, ENHFIT) or inside(cfg.result_dir, ENHFIT / "targets"):
        bad.append(f"--result_dir {cfg.result_dir} (needs a folder inside {ENHFIT}, outside targets/)")
    if not inside(tdir, ENHFIT):
        bad.append(f"--pseudo_target_dir {tdir} (needs results/enhfit/targets or a smoke folder's targets)")
    if kind not in KINDS:
        bad.append(f"--e10_kind {kind} (one of {KINDS})")
    if bad:
        raise SystemExit("[e10_train] refused: " + "; ".join(bad))


def make_runner(T, np, torch):
    class E10Runner(T.Runner):
        def __init__(self, cfg):
            super().__init__(cfg)
            tdir, kind, scene = Path(cfg.pseudo_target_dir), cfg.e10_kind, Path(cfg.data_dir).name
            man = json.loads((tdir / "manifest.json").read_text())
            ent = man["scenes"][scene]
            names = [self.parser.image_names[int(self.trainset.indices[i])] for i in range(len(self.trainset))]
            if ent["views"] != names:
                raise SystemExit(f"[e10_train] {scene}: the manifest's views differ from the trainset's order")
            file = tdir / ent["kinds"][kind]["file"]
            if sha256(file) != ent["kinds"][kind]["sha256"]:
                raise SystemExit(f"[e10_train] {file}: sha256 differs from the manifest")
            H, W = self.trainset[0]["image"].shape[:2]
            if [H, W, 3] != ent["shape"]:
                raise SystemExit(f"[e10_train] {scene}: image shape {[H, W, 3]} differs from the manifest's {ent['shape']}")
            if kind == "raw":
                z = np.load(file)
                if list(z["names"]) != names:
                    raise SystemExit(f"[e10_train] {file}: view names differ")
                imgs = np.stack([z[f"view_{k:03d}"] for k in range(len(names))])  # [N, H, W, 3] uint8
                lut = torch.from_numpy(z["lut"].astype(np.float32)).to(self.device)
                self.e10_target = lut[torch.from_numpy(imgs).to(self.device).long()]  # [N, H, W, 3] float32, T_a
                self.e10_table = None
            else:
                tab = np.load(file)
                if tab.shape != (len(names), 3, 256):
                    raise SystemExit(f"[e10_train] {file}: table shape {tab.shape}")
                self.e10_table = torch.from_numpy(tab.astype(np.float32)).to(self.device)  # [N, 3, 256]
                self.e10_target = None
            self.e10_checked = False
            print(f"[e10_train] fixed pseudo-target {kind} for {scene} ({len(names)} views) from {file}"
                  + (" -- PASSTHROUGH (curve's own target kept)" if cfg.e10_passthrough else ""), flush=True)

        def rung2_forward(self, pixels, image_ids):
            out = super().rung2_forward(pixels, image_ids)  # the curve and its loss exactly as rung2id
            if self.cfg.e10_passthrough:
                return out
            k = int(image_ids.reshape(-1)[0])
            if self.e10_table is not None:
                lv = torch.round(pixels * 255.0)
                if not self.e10_checked:  # the trainer's input is exact 8-bit levels (data["image"] / 255)
                    err = float((pixels * 255.0 - lv).abs().max())
                    if err > 1e-4:
                        raise SystemExit(f"[e10_train] input is not 8-bit levels (max error {err:.2e})")
                    self.e10_checked = True
                lv = lv.long()
                tab = self.e10_table[k]  # [3, 256]
                target = torch.stack([tab[c][lv[..., c]] for c in range(3)], dim=-1)
            else:
                target = self.e10_target[k][None]
            if target.shape != pixels.shape:
                raise SystemExit(f"[e10_train] target {tuple(target.shape)} vs input {tuple(pixels.shape)}")
            out["pixels_enh"] = target
            return out

    return E10Runner


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--pseudo_target_dir", type=Path, required=True)
    ap.add_argument("--e10_kind", required=True)
    ap.add_argument("--e10_passthrough", action="store_true")
    own, rest = ap.parse_known_args()
    # the trainer parses sys.argv with tyro when it is imported (simple_trainer_ours.py, module level), so it must see
    # only its own arguments, as when it is run directly
    sys.argv = [sys.argv[0]] + rest

    import numpy as np
    import torch
    import tyro
    import simple_trainer_ours as T  # unchanged

    cfg = tyro.cli(T.Config, args=rest)
    cfg.adjust_steps(cfg.steps_scaler)
    check_cfg(cfg, own.pseudo_target_dir, own.e10_kind)
    tdir = own.pseudo_target_dir.resolve()
    # recorded on cfg, so the run's cfg.json (and a re-score's) carries them
    cfg.pseudo_target_dir = str(tdir)
    cfg.e10_kind = own.e10_kind
    cfg.e10_passthrough = bool(own.e10_passthrough)
    cfg.e10_manifest_sha256 = sha256(tdir / "manifest.json")
    T.Runner = make_runner(T, np, torch)
    T.main(cfg)


if __name__ == "__main__":  # Windows: the DataLoader workers re-import this script
    main()
