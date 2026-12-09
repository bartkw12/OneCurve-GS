"""M7 step 6 (Implementation_guides/M7_plan.md, section 7.4 step 6): the README's media.

    hero      bike rung2id (seed 0, last checkpoint) on V1's P1 camera path (the 312-frame path through the captured
              views; the camera order is checked against results/final_figures/v1c/paths.json). Each frame shows the
              model's dark render at its true brightness (x1, no gain: what the low-light photos look like) next to,
              or wiped into, its enhanced render. Two layouts, side by side and a moving wipe; masters (30 fps MP4) in
              results/final_figures/readme/ (git-ignored), web encodes docs/assets/hero_bike_{side,wipe}.webp/.mp4.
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hero", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--viewer", type=Path)
    a = ap.parse_args()
    before = {p.name: sha256(p) for p in WATCH}
    ASSETS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    man_path = OUT / "manifest.json"
    manifest = json.loads(man_path.read_text()) if man_path.exists() else {}
    jobs = ([("hero", mode_hero)] if a.hero else []) + \
           ([("compare", mode_compare)] if a.compare else []) + \
           ([("viewer", lambda: mode_viewer(a.viewer))] if a.viewer else [])
    if not jobs:
        ap.error("give --hero, --compare and/or --viewer")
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
