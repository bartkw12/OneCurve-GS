"""M7 step 6 (Implementation_guides/M7_plan.md, section 7.4 step 6): the README's media.

    hero      bike rung2id (seed 0, last checkpoint) on V1's P1 camera path (the 312-frame path through the captured
              views; the camera order is checked against results/final_figures/v1c/paths.json). Each frame shows the
              model's dark render at its true brightness (x1, no gain: what the low-light photos look like) next to,
              or wiped into, its enhanced render. Two layouts, side by side and a moving wipe; masters (30 fps MP4) in
              results/final_figures/readme/ (git-ignored), web encodes docs/assets/hero_bike_{side,wipe}.webp/.mp4.
    figures   the README's two diagrams, light and dark SVG (CPU): docs/assets/method_{light,dark}.svg (one training
              step, official against OneCurve-GS) and docs/assets/curves_bike_{light,dark}.svg (bike on the ±1 set,
              seed 0: every view's curve at step 10k from diagnostics/curves_step10000.npz, local only, coloured by
              its applied gain from results/vexp/dataset/gains.json).
    compare   V1's existing 2x2 comparison video of bike (official, detach, rung2, rung2id; results/final_figures/
              videos/bike/bike_compare_P1.mp4, local only) -> docs/assets/compare_bike.webp and .mp4. No GPU.
    viewer    Bart's OBS recording of the interactive viewer (archive/media/*.mkv, local only) -> docs/assets/
              viewer_bike.webp and .mp4: the viser control panel cropped off (left 1576 px kept), 2x speed, audio
              dropped (log 2026-12-09). No GPU.

Rendering reuses render_3d.py unchanged (Run, path_p1, render_path, _header, write_video), so the frames are exactly
what eval() renders. Its sha256 (and final_figures.py's, which it imports) is checked before and after. Conversions
use ffmpeg (on PATH; 8.1.1 on Bart's PC). Writes results/final_figures/readme/ (never a protected folder) and
docs/assets/; manifest.json there records every input's and output's sha256 and the settings.

Run from Luminance-GS/examples:
    python readme_media.py --hero               # GPU, about a minute: both layouts
    python readme_media.py --figures            # CPU, seconds
    python readme_media.py --compare
    python readme_media.py --viewer "../../archive/media/2026-12-09 13-55-46.mkv"
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

REPO = EXAMPLES.parent.parent
RESULTS = EXAMPLES.parent / "results"
OUT = RESULTS / "final_figures" / "readme"
ASSETS = REPO / "docs" / "assets"
SCENE, MODEL = "bike", "rung2id"
V1_PATHS = RESULTS / "final_figures" / "v1c" / "paths.json"
V1_COMPARE = RESULTS / "final_figures" / "videos" / "bike" / "bike_compare_P1.mp4"
WATCH = [EXAMPLES / "render_3d.py", EXAMPLES / "final_figures.py"]
# web encodes: 15 fps, loop forever; WebP for the page (GitHub shows animated WebP inline), H.264 MP4 as the fallback
WEB_FPS, WEBP_Q, MP4_CRF = 15, 82, 23
LABEL_DARK, LABEL_ENH = "low light, as captured (×1)", "OneCurve-GS (rung2id): enhanced"


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def ffmpeg(*args):
    exe = shutil.which("ffmpeg")
    if exe is None:
        raise SystemExit("[readme_media] ffmpeg is not on PATH")
    subprocess.run([exe, "-v", "error", "-y", *map(str, args)], check=True)


def web_encodes(src: Path, stem: str, vf: str, speed: float = 1.0):
    """src -> docs/assets/<stem>.webp and .mp4, through the filter chain vf (crop/scale), at speed× and WEB_FPS."""
    pts = f"setpts=PTS/{speed}," if speed != 1.0 else ""
    webp, mp4 = ASSETS / f"{stem}.webp", ASSETS / f"{stem}.mp4"
    ffmpeg("-i", src, "-an", "-vf", f"{pts}{vf}fps={WEB_FPS}", "-c:v", "libwebp_anim", "-quality", WEBP_Q,
           "-compression_level", 6, "-loop", 0, webp)
    ffmpeg("-i", src, "-an", "-vf", f"{pts}{vf}fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "slow",
           "-crf", MP4_CRF, "-movflags", "+faststart", mp4)
    return [webp, mp4]


def label(img, text, edge, side):
    """Text in a translucent dark box beside the divider at x = edge: side 'left' ends 6 px left of it, 'right' starts
    6 px right of it. Left out when it would not fit on its own side (display only)."""
    from PIL import Image, ImageDraw
    from final_figures import font
    im = Image.fromarray(img).convert("RGBA")
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    f = font(17)
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
    w, h = x1 - x0 + 16, y1 - y0 + 12
    x = edge - 6 - w if side == "left" else edge + 6
    if x < 4 or x + w > im.size[0] - 4:
        return img
    d.rectangle([x, 8, x + w, 8 + h], fill=(0, 0, 0, 150))
    d.text((x + 8 - x0, 8 + 6 - y0), text, font=f, fill=(255, 255, 255, 255))
    return np.asarray(Image.alpha_composite(im, over).convert("RGB"))


def render_frames():
    """bike rung2id on V1's P1: (dark ×1, enhanced) uint8 frames, and the path info."""
    import torch
    from final_figures import MAIN, run_dir
    from render_3d import Run, path_p1, render_path
    run = Run(run_dir(SCENE, MODEL, MAIN))
    run.load(run.last_step)
    poses, info = path_p1(run)
    v1 = json.loads(V1_PATHS.read_text())[SCENE]["P1"]
    if info["order"] != v1["order"] or info["n_frames"] != v1["n_frames"]:
        raise SystemExit("[readme_media] P1 differs from V1's recorded path")
    to8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    frames = [(to8(d), to8(e)) for e, d, z, a in render_path(run, poses)]
    meta = {"run": str(run.dir.relative_to(REPO).as_posix()), "ckpt": run.ckpt.name, "ckpt_sha256": sha256(run.ckpt),
            "P1": {k: info[k] for k in ("n_frames", "n_cameras", "azimuth_span_deg")},
            "mean_enhanced": float(np.mean([e.mean() for _, e in frames]) / 255),
            "mean_dark_x1": float(np.mean([d.mean() for d, _ in frames]) / 255)}
    del run
    torch.cuda.empty_cache()
    return frames, meta


def side_by_side(frames):
    from render_3d import _header
    W = frames[0][0].shape[1]
    hdr = _header([LABEL_DARK, LABEL_ENH], W)
    return [np.concatenate([hdr, np.concatenate([d, e], axis=1)], axis=0) for d, e in frames]


def wipe(frames):
    """A divider sweeps right and back once over the clip: dark ×1 left of it, enhanced right of it."""
    out, n = [], len(frames)
    W = frames[0][0].shape[1]
    for t, (d, e) in enumerate(frames):
        s = 0.5 - 0.42 * np.cos(2 * np.pi * t / n)  # 0.08 -> 0.92 -> 0.08 of the width
        x = int(round(s * W))
        f = e.copy()
        f[:, :x] = d[:, :x]
        f[:, max(x - 1, 0):x + 1] = 255
        out.append(label(label(f, "as captured (×1)", x, "left"), "OneCurve-GS", x, "right"))
    return out


def mode_hero():
    """Both layouts: masters in results/final_figures/readme/, web encodes docs/assets/hero_bike_{side,wipe}.*
    (side by side scaled to 960 px wide; the wipe at the renders' native 499 px, not upscaled)."""
    from render_3d import guard_out, write_video
    out = guard_out(OUT)
    out.mkdir(parents=True, exist_ok=True)
    tic = time.time()
    frames, meta = render_frames()
    masters, outs = {}, []
    for name, fn, vf in (("side", side_by_side, "scale=960:-2:flags=lanczos,"), ("wipe", wipe, "")):
        masters[name] = out / f"hero_{SCENE}_{name}.mp4"
        n = write_video(masters[name], fn(frames))
        outs += web_encodes(masters[name], f"hero_bike_{name}", vf)
    return {**meta, "frames": n, "masters": {k: v.name for k, v in masters.items()},
            "seconds": round(time.time() - tic, 1)}, outs


def mode_compare():
    if not V1_COMPARE.exists():
        raise SystemExit(f"[readme_media] {V1_COMPARE} is local only and missing (render_3d.py --v1c bike)")
    outs = web_encodes(V1_COMPARE, "compare_bike", "scale=720:-2:flags=lanczos,")
    return {"source": V1_COMPARE.relative_to(REPO).as_posix(), "source_sha256": sha256(V1_COMPARE)}, outs


def mode_viewer(mkv: Path):
    """As logged 2026-12-09: crop the viser panel (keep the left 1576 px), 2× speed, no audio."""
    mkv = Path(mkv).resolve()
    webp, mp4 = ASSETS / "viewer_bike.webp", ASSETS / "viewer_bike.mp4"
    ffmpeg("-i", mkv, "-an", "-vf", "crop=1576:1080:0:0,setpts=PTS/2,fps=15,scale=960:-2:flags=lanczos",
           "-c:v", "libwebp_anim", "-quality", 82, "-compression_level", 6, "-loop", 0, webp)
    ffmpeg("-i", mkv, "-an", "-vf", "crop=1576:1080:0:0,setpts=PTS/2,fps=30,scale=1280:-2:flags=lanczos,format=yuv420p",
           "-c:v", "libx264", "-preset", "slow", "-crf", 24, "-movflags", "+faststart", mp4)
    return {"source": mkv.name, "source_sha256": sha256(mkv)}, [webp, mp4]


# ------------------------------------------------------------------ --figures: the README's two diagrams (CPU)
# light and dark versions (GitHub <picture>), transparent backgrounds; brand colours from docs/assets/brand/
THEME = {"light": {"ink": "#14213d", "ink2": "#55617a", "grid": "#e1e4ea", "box": "#f4f6fb", "accent": "#e8731f",
                   "accent_box": "#fdf0e6", "cool": "#2f4f8f", "cool_box": "#eaf0f9", "F": "#191919"},
         "dark": {"ink": "#f2f5fb", "ink2": "#a7b2c8", "grid": "#30363d", "box": "#161b22", "accent": "#ff9a3d",
                  "accent_box": "#2b1d10", "cool": "#9dbdea", "cool_box": "#121d33", "F": "#ffffff"}}
DIVERGING = {"light": ("#257de0", "#9a9a9a", "#ec4647"), "dark": ("#338ced", "#8a8a8a", "#eb6263")}  # dataviz pair


def _rc(plt, t):
    return plt.rc_context({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
                           "font.size": 10, "text.color": t["ink"], "axes.labelcolor": t["ink2"],
                           "xtick.color": t["ink2"], "ytick.color": t["ink2"], "axes.edgecolor": t["grid"],
                           "svg.fonttype": "path", "savefig.transparent": True})


def method_diagram(plt, mode, path):
    """One training step for view k, official against OneCurve-GS (the boxes name the parts; numbers from T1)."""
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    t = THEME[mode]
    fig = plt.figure(figsize=(11.0, 4.6))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 110)
    ax.set_ylim(0, 46)
    ax.axis("off")

    def box(x, y, w, h, title, sub, edge, fill, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", lw=1.4, ec=edge,
                                    fc=fill))
        ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=10.5,
                fontweight="bold" if bold else "normal", color=t["ink"])
        ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=8.6, color=t["ink2"])

    def arrow(x0, y0, x1, y1, color):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=12, lw=1.4, color=color,
                                     shrinkA=0, shrinkB=0))

    rows = [  # y, label, colour, boxes, parameter note
        (27.5, "Luminance-GS (official)", t["cool"], t["cool_box"],
         [("dark photo k", "+ camera pose"), ("two networks", "bias + shape (CrossAttention)"),
          (r"per-view curve $L_k$", "255 values, colour basis")], "255,343–255,448 curve parameters"),
        (6.0, "OneCurve-GS (ours)", t["accent"], t["accent_box"],
         [("dark photo k", "mean brightness → s_k init"), (r"exposure $\times 2^{s_k}$", "one number per view"),
          ("shared curve F", "monotone, 32 knots, F(0) = 0")], "55–76 curve parameters (K + N + 1)")]
    for y, label, edge, fill, boxes, note in rows:
        ax.text(2, y + 13.2, label, fontsize=11.5, fontweight="bold", color=edge, va="bottom")
        ax.text(66, y + 13.2, note, fontsize=9.2, color=t["ink2"], va="bottom", ha="right")
        xs = [2, 23, 44]
        for (title, sub), x in zip(boxes, xs):
            box(x, y, 18, 10, title, sub, edge, fill)
        for x in xs[:-1]:
            arrow(x + 18.6, y + 5, x + 22.4, y + 5, edge)
        box(66, y, 14, 10, "pseudo-target k", "the bright goal", edge, fill, bold=True)
        arrow(62.6, y + 5, 65.4, y + 5, edge)
        arrow(80.6, y + 5, 85.4, 21.5 if y > 20 else 18.5, edge)
    ax.text(33, 2.0, r"$L_k(x) = F(\,\min(1,\ 2^{s_k}x)\,)$", fontsize=12, color=t["accent"], ha="center",
            va="center")
    # the shared 3DGS block
    ax.add_patch(FancyBboxPatch((86, 9), 22, 23, boxstyle="round,pad=0.3,rounding_size=1.6", lw=1.4, ec=t["ink2"],
                                fc=t["box"]))
    ax.text(97, 28.4, "3D Gaussians", ha="center", fontsize=11, fontweight="bold", color=t["ink"])
    for i, (a_, b_) in enumerate((("enhanced render", r"≈ pseudo-target  ($\mathcal{L}_{enh}$)"),
                                  ("dark render", r"≈ dark photo  ($\mathcal{L}_{low}$)"))):
        ax.text(97, 23.2 - 8.2 * i, a_, ha="center", fontsize=9.8, color=t["ink"])
        ax.text(97, 20.0 - 8.2 * i, b_, ha="center", fontsize=8.6, color=t["ink2"])
    ax.text(97, 6.0, "same for both: only the curve differs;\nits target is detached from the image loss",
            ha="center", va="top", fontsize=8.2, color=t["ink2"], linespacing=1.3)
    fig.savefig(path, transparent=True)
    plt.close(fig)


def curves_figure(plt, mode, path):
    """Bike, ±1 set, seed 0: every training view's curve at step 10k, coloured by its applied gain u_k."""
    import matplotlib.colors as mcolors
    t = THEME[mode]
    gains = {r["view"]: r["u"] for r in json.loads((RESULTS / "vexp" / "dataset" / "gains.json").read_text())["rows"]
             if r["scene"] == SCENE}
    cmap = mcolors.LinearSegmentedColormap.from_list("div", DIVERGING[mode])
    norm = mcolors.Normalize(-1, 1)
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9))
    panels = (("vexp/bike_baseline_seed0", "Luminance-GS: one curve per view", "255,413 curve parameters", 1.0,
               "curve input (the view's colour-basis channel, min–max encoded)"),
              ("vexp/bike_rung2id_seed0", r"OneCurve-GS: $F(\min(1,\,2^{s_k}x))$", "69 curve parameters", 0.35,
               "curve input x (the RGB value)"))
    src = {}
    for ax, (run, title, note, xmax, xlabel) in zip(axes, panels):
        p = RESULTS / run / "diagnostics" / "curves_step10000.npz"
        z = np.load(p)
        src[run] = sha256(p)
        x = np.arange(255) / 254.0
        names = [str(v) for v in z["view_names"]]
        for name, c in sorted(zip(names, z["curve_adj"]), key=lambda nc: abs(gains[nc[0]])):
            ax.plot(x, c, color=cmap(norm(gains[name])), lw=1.0, alpha=0.9)
        if "rung2id" in run:
            ax.plot(x, z["curve_global"], color=t["F"], lw=2.4, label="shared F")
            ax.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=t["ink2"])
        ax.set_xlim(0, xmax)
        ax.set_ylim(0, 1.02)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold", color=t["ink"], pad=22)
        ax.text(0.0, 1.025, note, transform=ax.transAxes, ha="left", va="bottom", fontsize=9, color=t["ink2"])
        ax.set_xlabel(xlabel, fontsize=9)
        ax.grid(color=t["grid"], lw=0.6)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("curve output", fontsize=9)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=axes, fraction=0.025, pad=0.02)
    cb.set_label("applied gain $u_k$ (stops)", color=t["ink2"], fontsize=9)
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=t["ink2"], labelsize=8)
    fig.savefig(path, transparent=True, bbox_inches="tight")
    plt.close(fig)
    return src


def mode_figures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    outs, src = [], {}
    for mode in ("light", "dark"):
        with _rc(plt, THEME[mode]):
            p = ASSETS / f"method_{mode}.svg"
            method_diagram(plt, mode, p)
            outs.append(p)
            p = ASSETS / f"curves_bike_{mode}.svg"
            src = curves_figure(plt, mode, p)
            outs.append(p)
    return {"curves_sources": {k: v for k, v in src.items()},
            "gains": (RESULTS / "vexp" / "dataset" / "gains.json").relative_to(REPO).as_posix()}, outs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hero", action="store_true")
    ap.add_argument("--figures", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--viewer", type=Path)
    a = ap.parse_args()
    before = {p.name: sha256(p) for p in WATCH}
    ASSETS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    man_path = OUT / "manifest.json"
    manifest = json.loads(man_path.read_text()) if man_path.exists() else {}
    jobs = ([("hero", mode_hero)] if a.hero else []) + ([("figures", mode_figures)] if a.figures else []) + \
           ([("compare", mode_compare)] if a.compare else []) + \
           ([("viewer", lambda: mode_viewer(a.viewer))] if a.viewer else [])
    if not jobs:
        ap.error("give --hero, --figures, --compare and/or --viewer")
    for name, fn in jobs:
        info, outs = fn()
        info["outputs"] = {p.relative_to(REPO).as_posix(): {"bytes": p.stat().st_size, "sha256": sha256(p)}
                           for p in outs}
        manifest[name] = info
        print(f"[readme_media] {name}: " + ", ".join(f"{Path(k).name} {v['bytes'] / 2**20:.2f} MB"
                                                    for k, v in info["outputs"].items()))
    after = {p.name: sha256(p) for p in WATCH}
    if after != before:
        raise SystemExit(f"[readme_media] imported files changed during the run: {before} -> {after}")
    manifest["imports_unchanged"] = {k: v[:16] for k, v in after.items()}
    manifest["script_sha256_16"] = sha256(Path(__file__))[:16]
    man_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
