"""E7's CPU preview (E7_E8_V1_plan.md 4.3): the exact final pseudo-targets of rung2idmix, before its batch.

Why it is exact: in the detached default F, s and gamma are trained only by the curve loss on the photos, and they do
not depend on the colour mode (E5's built-in check: max |d| 0 between rung2idlum and rung2id at the same seed). So
rung2idmix's final pseudo-target is 0.5 rgb + 0.5 luminance of rung2id's own final curves (diagnostics/curve_state.pt).

For each rung2id run (seeds 0-2; LOM in results/rung2, the varying set in results/vexp) and each training view, the
rgb, luminance and mix pseudo-targets are scored against the training view's GT exactly as the re-score does
(Diagnostics._score_views: clamp(map_pixels(trainset[i] / 255)), diagnostics.load_train_gt, psnr, psnr_gt_mean,
color_metrics), plus the clipped share. Training views only; no validation view is read.

Built-in check: the rgb arm reproduces rung2id's rescore/pseudo_targets.csv and the luminance arm (rung2id's curves in
luminance mode) reproduces rung2idlum's, in pseudo_psnr_gtmean (max |d| < 5e-5 dB, i.e. 0.0000 dB) and pseudo_sat_ratio.

Predictions, logged with numbers.json's sha256 before the E7 batch (plan 4.3): for each decision scene and set, the
sign of mix - rgb in pseudo-target bm PSNR (mean over views, then seeds) and whether mix's pseudo-target saturation
ratio lies strictly between the two modes'. Gate: if mix is below rgb in every decision scene on both sets, ask Bart
before the batch.

Run from Luminance-GS/examples (CPU, a few minutes):
    python e7_preview.py                     # -> results/rung2/preview_e7/
    python e7_preview.py --scenes buu --seeds 0 --out ../results/rung2/smoke_e7/preview   # quick check
"""

import argparse
import contextlib
import csv
import hashlib
import io
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from datasets.colmap import Dataset, Parser  # noqa: E402
from diagnostics import color_metrics, load_train_gt, nchw, psnr, psnr_gt_mean  # noqa: E402
from protected import refuse_finished  # noqa: E402
from paths import portable  # noqa: E402  (M7 7b: cfg.json's recorded data_dir, read in this clone)
from rung2 import COLORS, ExposureCurve, init_heights  # noqa: E402

RESULTS = EXAMPLES.parent / "results"
SETS = {"lom": RESULTS / "rung2", "vexp": RESULTS / "vexp"}
SCENES = ["buu", "chair", "sofa", "bike", "shrub"]
DECISION = ["buu", "chair", "sofa", "bike"]
OUT_DEFAULT = RESULTS / "rung2" / "preview_e7"
CHECK_TOL = 5e-5  # dB: "0.0000 dB" at 4 decimals
MODES = ("rgb", "luminance", "mix")


def guard_out(out: Path) -> Path:
    out = refuse_finished(out, "e7_preview")
    in_smoke = any(p.name.startswith("smoke") and RESULTS.resolve() in p.parents for p in out.parents)
    if not (in_smoke or out == OUT_DEFAULT.resolve()):
        raise SystemExit(f"[e7_preview] refusing to write to {out}")
    return out


def read_csv(p: Path):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def load_curve(run_dir: Path) -> ExposureCurve:
    st = torch.load(run_dir / "diagnostics" / "curve_state.pt", map_location="cpu")
    assert st.get("curve_model") == "rung2" and st.get("zones", 1) == 1, f"{run_dir.name}: not a Rung 2 curve state"
    sd = st["rung2"]
    m = ExposureCurve(sd["knots"], init_heights("identity", sd["knots"]), sd["s_init"], prior=st["prior"])
    m.load_state_dict(sd)
    return m.eval()


@torch.no_grad()
def preview_run(run_dir: Path):
    """One rung2id run: per training view and mode, the scored pseudo-target."""
    cfg = json.loads((run_dir / "cfg.json").read_text())
    assert cfg.get("rung2_F_init") == "identity" and cfg.get("rung2_color", "rgb") == "rgb" \
        and int(cfg.get("rung3_zones", 1)) == 1 and cfg.get("rung2_attach", "none") == "none", f"{run_dir}: not rung2id"
    with contextlib.redirect_stdout(io.StringIO()):
        parser = Parser(data_dir=str(portable(cfg["data_dir"])), exp_name=cfg["exp_name"], method=cfg.get("method", ""),
                        factor=cfg["data_factor"], normalize=True, test_every=cfg["test_every"])
    trainset = Dataset(parser, split="train", patch_size=cfg.get("patch_size"))
    m = load_curve(run_dir)
    assert m.N == len(trainset), f"{run_dir.name}: {m.N} exposures for {len(trainset)} views"
    rows = []
    for i in range(len(trainset)):
        data = trainset[i]
        pixels = data["image"][None] / 255.0
        idx = int(trainset.indices[i])
        gt = torch.from_numpy(load_train_gt(parser, idx)).float()[None] / 255.0
        assert gt.shape == pixels.shape
        ids = data["image_id"] if "image_id" in data else i
        k = torch.as_tensor([int(ids)])
        for mode in MODES:
            pseudo = torch.clamp(m.map_pixels(pixels, k, "none", mode), 0.0, 1.0)
            cm = color_metrics(pseudo[0], gt[0])
            rows.append({"view": parser.image_names[idx], "mode": mode,
                         "pseudo_psnr": psnr(nchw(pseudo), nchw(gt)),
                         "pseudo_psnr_gtmean": psnr_gt_mean(nchw(pseudo), nchw(gt)),
                         "pseudo_sat_ratio": cm["sat_ratio"], "pseudo_hue_err_sat_deg": cm["hue_err_sat_deg"],
                         "pseudo_ang_err_deg": cm["ang_err_deg"], "mean_pseudo": float(pseudo.mean()),
                         "clip_share": m.clipped_share(pixels, k, mode)})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", nargs="+", default=SCENES, choices=SCENES)
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    a = ap.parse_args()
    out = guard_out(a.out)
    assert set(MODES) <= set(COLORS)
    torch.set_num_threads(4)
    t0 = time.time()

    per_view, check, runs = [], [], {}
    for set_, root in SETS.items():
        for sc in a.scenes:
            for s in a.seeds:
                rd = root / f"{sc}_rung2id_seed{s}"
                rows = preview_run(rd)
                runs[(set_, sc, s)] = rows
                for r in rows:
                    per_view.append({"set": set_, "scene": sc, "seed": s, **r})
                # built-in check against the re-scores (rung2id for rgb, rung2idlum for luminance)
                for mode, variant in (("rgb", "rung2id"), ("luminance", "rung2idlum")):
                    ref = {x["view"]: x for x in read_csv(root / f"{sc}_{variant}_seed{s}" / "rescore" / "pseudo_targets.csv")}
                    mine = {r["view"]: r for r in rows if r["mode"] == mode}
                    assert set(ref) == set(mine), f"{set_}/{sc}/{s}: view names differ from {variant}'s re-score"
                    d_bm = max(abs(mine[v]["pseudo_psnr_gtmean"] - float(ref[v]["pseudo_psnr_gtmean"])) for v in mine)
                    d_sat = max(abs(mine[v]["pseudo_sat_ratio"] - float(ref[v]["pseudo_sat_ratio"])) for v in mine)
                    check.append({"set": set_, "scene": sc, "seed": s, "mode": mode, "against": variant,
                                  "max_abs_d_pseudo_bm_db": d_bm, "max_abs_d_pseudo_sat_ratio": d_sat,
                                  "pass": d_bm < CHECK_TOL})
                print(f"[e7_preview] {set_} {sc} seed {s}: {len(rows) // 3} views; check "
                      + ", ".join(f"{c['mode']} {c['max_abs_d_pseudo_bm_db']:.1e} dB" for c in check[-2:]), flush=True)
    check_pass = all(c["pass"] for c in check)

    # per run: mean over views; per scene and set: mean over seeds (and paired mix - rgb by seed)
    def run_mean(set_, sc, s, mode, key):
        return float(np.nanmean([r[key] for r in runs[(set_, sc, s)] if r["mode"] == mode]))

    summary, preds = {}, {}
    keys = ("pseudo_psnr_gtmean", "pseudo_psnr", "pseudo_sat_ratio", "pseudo_hue_err_sat_deg", "pseudo_ang_err_deg",
            "clip_share")
    for set_ in SETS:
        for sc in a.scenes:
            cell = {}
            for mode in MODES:
                for key in keys:
                    cell[f"{mode}:{key}"] = [run_mean(set_, sc, s, mode, key) for s in a.seeds]
            d = np.array(cell["mix:pseudo_psnr_gtmean"]) - np.array(cell["rgb:pseudo_psnr_gtmean"])
            sat = {mode: float(np.mean(cell[f"{mode}:pseudo_sat_ratio"])) for mode in MODES}
            between = min(sat["rgb"], sat["luminance"]) < sat["mix"] < max(sat["rgb"], sat["luminance"])
            summary[f"{set_}/{sc}"] = {**cell, "mix_minus_rgb_bm": d.tolist()}
            if sc in DECISION:
                preds[f"{set_}/{sc}"] = {"mix_minus_rgb_pseudo_bm_db": float(d.mean()),
                                         "sign": "+" if d.mean() > 0 else "-",
                                         "mix_sat_between_modes": bool(between), "sat": sat}
    complete = set(preds) == {f"{st}/{sc}" for st in SETS for sc in DECISION}
    gate = (all(p["sign"] == "-" for p in preds.values())) if complete else None  # None: not every decision cell
    meta = {"date": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0), "scenes": a.scenes,
            "seeds": a.seeds, "argv": sys.argv[1:],
            "script_sha256_16": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16],
            "rung2_sha256_16": hashlib.sha256((EXAMPLES / "rung2.py").read_bytes()).hexdigest()[:16]}
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "per_view.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(per_view[0].keys()))
        w.writeheader()
        w.writerows(per_view)
    (out / "numbers.json").write_text(json.dumps(
        {"meta": meta, "check_pass": check_pass, "check": check, "gate_mix_below_rgb_everywhere": gate,
         "predictions": preds, "summary": summary}, indent=1), encoding="utf-8")

    md = ["# E7 preview: the exact final pseudo-targets of rung2idmix (0.5 rgb + 0.5 luminance of rung2id's curves)\n",
          f"Seeds {', '.join(map(str, a.seeds))}; training views only, scored as the re-score does. Generated "
          f"{meta['date']} by `e7_preview.py` ({meta['script_sha256_16']}). Every number is *measured*.\n",
          f"**Built-in check** (rgb vs rung2id's re-score, luminance vs rung2idlum's; |Δ pseudo bm| < {CHECK_TOL:g} dB): "
          f"**{'pass' if check_pass else 'FAIL'}** (max {max(c['max_abs_d_pseudo_bm_db'] for c in check):.1e} dB).\n",
          f"**Gate** (mix below rgb in every decision scene on both sets): **"
          f"{'not read (not every decision scene and set computed)' if gate is None else 'fires: ask Bart' if gate else 'does not fire'}**.\n",
          "## Predictions (decision scenes; logged with this file's sha256 before the batch)\n",
          "| set / scene | mix − rgb, pseudo bm PSNR (dB) | sign | sat ratio rgb / mix / luminance | mix between |",
          "|---|---|---|---|---|"]
    for k, p in preds.items():
        md.append(f"| {k} | {p['mix_minus_rgb_pseudo_bm_db']:+.3f} | {p['sign']} | {p['sat']['rgb']:.3f} / "
                  f"{p['sat']['mix']:.3f} / {p['sat']['luminance']:.3f} | {'yes' if p['mix_sat_between_modes'] else 'no'} |")
    md += ["\n## Pseudo-targets per scene (mean over views, then seeds)\n",
           "| set / scene | mode | pseudo bm PSNR | raw PSNR | sat ratio | hue err (°) | angle err (°) | clipped share |",
           "|---|---|---|---|---|---|---|---|"]
    for k, cell in summary.items():
        for mode in MODES:
            v = [float(np.mean(cell[f"{mode}:{key}"])) for key in keys]
            md.append(f"| {k} | {mode} | {v[0]:.2f} | {v[1]:.2f} | {v[2]:.3f} | {v[3]:.2f} | {v[4]:.2f} | {v[5]:.4f} |")
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[2:4]))
    print(f"[e7_preview] wrote {out} in {time.time() - t0:.0f} s")
    if not check_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
