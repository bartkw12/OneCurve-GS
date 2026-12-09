"""V1a (E7_E8_V1_plan.md 2.1): test-view stills with the ground truth, from the runs' existing renders (CPU).

Fixed before looking (D6): seed 0 for every model; the main figure uses each scene's first test view (val_0000), every
other test view goes to the appendix; models as below. Nothing is written into a run folder.

Per scene and test view: input | model renders | GT. Row 1: the renders as they are (renders/val_<i>_enh.png, the
trainer's final eval). Row 2: brightness-matched, each render scaled by mean(GT) / mean(render) and clipped (the bm PSNR
definition), so colour and detail compare at equal brightness. The input is the view's low/ photo, undistorted as the
loader does (display only; row 2 matches it to the GT too). Each panel is labelled with that view's raw and bm PSNR
from the run's rescore/val_metrics.csv (psnr, psnr_gtmean), the float values the tables use.

Built-in check (plan 2.1, changed at step 0): for every view used, the PSNR recomputed from the PNG against the GT
loaded by the trainer's Dataset equals the re-score's psnr_png within 0.01 dB; otherwise no figure is written.

Run from Luminance-GS/examples:
    python final_figures.py                       # -> results/final_figures/v1a/
    python final_figures.py --scenes buu --out ../results/final_figures/smoke_v1a
"""

import argparse
import contextlib
import csv
import io
import json
import sys
from pathlib import Path

import cv2
import imageio.v2 as imageio
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from datasets.colmap import Dataset, Parser  # noqa: E402
from diagnostics import nchw, psnr  # noqa: E402
from protected import refuse_finished  # noqa: E402
from paths import portable  # noqa: E402  (M7 7b: cfg.json's recorded data_dir, read in this clone)

RESULTS = EXAMPLES.parent / "results"
OUT_ROOT = RESULTS / "final_figures"
SCENES = ["buu", "chair", "sofa", "bike", "shrub"]
SEED = 0
# label -> (root, run-folder variant); main figure first, then the appendix models (D6)
MAIN = {"official": ("rung0", "baseline"), "detach": ("rung0", "detach"), "rung2": ("rung2", "rung2"),
        "rung2id": ("rung2", "rung2id")}
APPENDIX = {**MAIN, "rung2idlum": ("rung2", "rung2idlum"), "rung3": ("rung3", "rung3"), "rung3b": ("rung3b", "rung3b"),
            "rung2idmix": ("rung2", "rung2idmix")}  # rung2idmix only if E7 has run
PNG_TOL = 0.01  # dB


def guard_out(out: Path) -> Path:
    out = refuse_finished(out, "final_figures")
    if not (out == OUT_ROOT.resolve() or OUT_ROOT.resolve() in out.parents):
        raise SystemExit(f"[final_figures] refusing to write outside results/final_figures/: {out}")
    return out


def run_dir(scene, label, models):
    root, variant = models[label]
    return RESULTS / root / f"{scene}_{variant}_seed{SEED}"


def read_csv(p: Path):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def load_parser(rd: Path):
    c = json.loads((rd / "cfg.json").read_text())
    with contextlib.redirect_stdout(io.StringIO()):
        p = Parser(data_dir=str(portable(c["data_dir"])), exp_name=c["exp_name"], method=c.get("method", ""),
                   factor=c["data_factor"], normalize=True, test_every=c["test_every"])
    return p, Dataset(p, split="val")


def load_input(parser, idx: int) -> np.ndarray:
    """The view's low/ photo, undistorted and cropped as datasets.colmap.Dataset does (cf. diagnostics.load_train_gt)."""
    image = imageio.imread(parser.image_paths[idx])[..., :3]
    cam = parser.camera_ids[idx]
    if len(parser.params_dict[cam]) > 0:
        image = cv2.remap(image, parser.mapx_dict[cam], parser.mapy_dict[cam], cv2.INTER_LINEAR)
        x, y, w, h = parser.roi_undist_dict[cam]
        image = image[y: y + h, x: x + w]
    return image


def bm(img: np.ndarray, gt: np.ndarray) -> np.ndarray:
    """Scale to the GT's mean brightness and clip (diagnostics.psnr_gt_mean's scaling), as uint8 for display."""
    x = img.astype(np.float64) / 255.0
    g = gt.astype(np.float64) / 255.0
    return (np.clip(x * (g.mean() / max(x.mean(), 1e-8)), 0, 1) * 255.0 + 0.5).astype(np.uint8)


def font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        with contextlib.suppress(OSError):
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def montage(cols, row_labels, scale=1.0):
    """cols = [(title, [img_row1, img_row2], [caption_row1, caption_row2])] -> one PIL image."""
    h, w = cols[0][1][0].shape[:2]
    pw, ph = int(round(w * scale)), int(round(h * scale))
    f_t, f_c = font(max(14, int(22 * scale))), font(max(12, int(18 * scale)))
    head, cap, left, gap = int(36 * max(scale, 0.6)), int(28 * max(scale, 0.6)), int(40 * max(scale, 0.6)), 6
    W = left + len(cols) * (pw + gap)
    H = head + len(row_labels) * (ph + cap + gap)
    canvas = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(canvas)
    for j, (title, imgs, caps) in enumerate(cols):
        x = left + j * (pw + gap)
        d.text((x + pw // 2, head // 2), title, fill="black", font=f_t, anchor="mm")
        for i, (img, c) in enumerate(zip(imgs, caps)):
            y = head + i * (ph + cap + gap)
            canvas.paste(Image.fromarray(img).resize((pw, ph), Image.LANCZOS), (x, y))
            if c:
                d.text((x + pw // 2, y + ph + cap // 2), c, fill="black", font=f_c, anchor="mm")
    for i, lab in enumerate(row_labels):
        y = head + i * (ph + cap + gap) + ph // 2
        tmp = Image.new("RGB", (ph, left), "white")
        ImageDraw.Draw(tmp).text((ph // 2, left // 2), lab, fill="black", font=f_c, anchor="mm")
        canvas.paste(tmp.rotate(90, expand=True), (0, y - ph // 2))
    return canvas


def scene_views(scene, models):
    """Load every test view of a scene for the given models; run the built-in PNG check."""
    labels = [m for m in models if (run_dir(scene, m, models) / "renders").is_dir()]
    parser, valset = load_parser(run_dir(scene, labels[0], models))
    views, checks = [], []
    metrics = {m: {r["view"]: r for r in read_csv(run_dir(scene, m, models) / "rescore" / "val_metrics.csv")}
               for m in labels}
    for i in range(len(valset)):
        idx = int(valset.indices[i])
        name = parser.image_names[idx]
        gt = valset[i]["image"].numpy().astype(np.uint8)  # the trainer's GT (high/), as eval and the re-score load it
        v = {"i": i, "name": name, "gt": gt, "input": load_input(parser, idx), "renders": {}, "labels": {}}
        assert v["input"].shape == gt.shape, f"{scene} {name}: input {v['input'].shape} vs GT {gt.shape}"
        g = torch.from_numpy(gt.astype(np.float64) / 255.0)[None]
        for m in labels:
            rd = run_dir(scene, m, models)
            png = imageio.imread(rd / "renders" / f"val_{i:04d}_enh.png")[..., :3]
            row = metrics[m][name]
            mine = psnr(nchw(torch.from_numpy(png.astype(np.float64) / 255.0)[None]), nchw(g))
            d = abs(mine - float(row["psnr_png"]))
            checks.append({"scene": scene, "view": name, "model": m, "psnr_from_png": mine,
                           "psnr_png_rescore": float(row["psnr_png"]), "abs_d": d, "pass": d <= PNG_TOL})
            v["renders"][m] = png
            v["labels"][m] = (float(row["psnr"]), float(row["psnr_gtmean"]))
        views.append(v)
    return labels, views, checks


def figure(scene, v, labels, scale):
    cols = [("input (dark)", [v["input"], bm(v["input"], v["gt"])], ["", "matched to GT mean"])]
    for m in labels:
        p, b = v["labels"][m]
        cols.append((m, [v["renders"][m], bm(v["renders"][m], v["gt"])], [f"PSNR {p:.2f}", f"bm PSNR {b:.2f}"]))
    cols.append(("ground truth", [v["gt"], v["gt"]], ["", ""]))
    return montage(cols, ["as rendered", "brightness-matched"], scale)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", nargs="+", default=SCENES, choices=SCENES)
    ap.add_argument("--out", type=Path, default=OUT_ROOT / "v1a")
    a = ap.parse_args()
    out = guard_out(a.out)
    all_checks, written = [], []
    loaded = {}
    for sc in a.scenes:
        labels, views, checks = scene_views(sc, APPENDIX)
        loaded[sc] = (labels, views)
        all_checks += checks
        print(f"[final_figures] {sc}: {len(views)} test views, models {labels}; PNG check max |d| "
              f"{max(c['abs_d'] for c in checks):.2e} dB", flush=True)
    bad = [c for c in all_checks if not c["pass"]]
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "png_check.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_checks[0].keys()))
        w.writeheader()
        w.writerows(all_checks)
    if bad:
        raise SystemExit(f"[final_figures] PNG check failed for {len(bad)} views (first: {bad[0]}); no figure written")
    for sc, (labels, views) in loaded.items():
        main_labels = [m for m in MAIN if m in labels]
        p = out / f"main_{sc}_val0000.png"
        figure(sc, views[0], main_labels, 1.0).save(p)
        written.append(p.name)
        for v in views:
            p = out / f"appendix_{sc}_val{v['i']:04d}_{Path(v['name']).stem}.png"
            figure(sc, v, labels, 0.5).save(p)
            written.append(p.name)
    (out / "manifest.json").write_text(json.dumps(
        {"seed": SEED, "scenes": a.scenes, "main_models": list(MAIN), "appendix_models": list(APPENDIX),
         "png_check": {"n": len(all_checks), "max_abs_d_db": max(c["abs_d"] for c in all_checks), "tol_db": PNG_TOL},
         "files": written}, indent=1))
    print(f"[final_figures] PNG check passes ({len(all_checks)} views, max |d| "
          f"{max(c['abs_d'] for c in all_checks):.2e} dB); wrote {len(written)} figures to {out}")


if __name__ == "__main__":
    main()
