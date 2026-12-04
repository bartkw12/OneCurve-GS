"""Render a finished run's Gaussians without the trainer (E7_E8_V1_plan.md 2.3; V1c and E8's R1b/R3).

The trainer cannot be imported (it parses the CLI at import), and its --ckpt mode writes stats/, renders/ and videos/
into --result_dir. This script loads only the checkpoint's splats and renders exactly as Runner.rasterize_splats and
Runner.eval / Diagnostics._score_val do:
    colors = cat(sh0, shN), colors_low = colors * adjust_k + adjust_b, rasterization_dual(packed=cfg.packed (False),
    sh_degree=cfg.sh_degree (3), near/far from cfg.json, classic, render_mode="RGB+ED"), the validation views' K and size.
The curve is never used: the enhanced branch is the 3D model's normal-light render.

Modes (run from Luminance-GS/examples):
    --score RUN [RUN ...] --steps 9999 24999
        Validation metrics of each run at the checkpoints ckpts/ckpt_<step>.pt, computed as Diagnostics._score_val does
        (psnr, ssim, lpips, psnr_gtmean, psnr_png, psnr_gtmean_png, colour metrics; summary = nanmean over views).
        Writes <root>/ckpt_scores/<run>/val_step<step>.json and .csv, next to the run, never inside it.
        When <step> is the run's last step and rescore/val_summary.json exists, the summary is compared with it
        (test 2: |d psnr|, |d psnr_gtmean| <= 1e-3 dB) and the result is stored in the JSON.
    --check_png RUN [RUN ...]
        Test 1: the first validation view rendered from the final checkpoint, truncated as eval() writes it, against
        renders/val_0000_enh.png (max |d| <= 1 level). Writes nothing.
    --v1c SCENE [SCENE ...]
        Plan 2.3's fixed renders (seed 0, last checkpoint): the four main models on P1 in every scene, as "dark x gain |
        enhanced | depth" videos and a 2x2 comparison of the enhanced renders; rung2id on P2; the appendix models on P1
        for bike and buu. P1: every camera ordered by azimuth around the median sparse point (up = minus the mean
        camera y), starting after the largest gap, then generate_interpolated_path (about 10 s at 30 fps). P2: an arc
        at the median radius and height, 15 degrees beyond the captured azimuth range on each side, looking at
        focus_point_fn. One dark-display gain and one depth range per scene, from rung2id's P1 (fixed rule).
        Videos -> results/final_figures/videos/<scene>/ (git-ignored); keyframe PNGs and paths.json ->
        results/final_figures/v1c/.

Writes only under results/ and outside every run folder; refuses protected.py folders. Reads run folders only.
"""

import argparse
import contextlib
import csv
import io
import json
import sys
import time
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
import torch

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))
sys.path.append(str(EXAMPLES.parent / "gsplat"))

from datasets.colmap import Dataset, Parser  # noqa: E402
from diagnostics import color_metrics, nchw, psnr, psnr_gt_mean, to_png_levels  # noqa: E402
from protected import refuse_finished  # noqa: E402

RESULTS = EXAMPLES.parent / "results"
PSNR_TOL = 1e-3   # test 2 (plan 2.3): --score at the final step against rescore/val_summary.json
PNG_TOL = 1       # test 1: levels


# ------------------------------------------------------------------ guards
def is_run_dir(p: Path) -> bool:
    return (p / "cfg.json").exists() and (p / "ckpts").is_dir()


def guard_out(out: Path) -> Path:
    """Under results/, outside every run folder, never a finished folder (rule 6)."""
    out = refuse_finished(out, "render_3d")
    if RESULTS.resolve() not in out.parents:
        raise SystemExit(f"[render_3d] refusing to write outside results/: {out}")
    for p in [out, *out.parents]:
        if is_run_dir(p):
            raise SystemExit(f"[render_3d] refusing to write inside a run folder: {out}")
    return out


# ------------------------------------------------------------------ loading
class Run:
    """A finished run: its cfg.json, the trainer's Parser and validation Dataset, and one checkpoint's splats."""

    def __init__(self, run_dir: Path, device="cuda"):
        self.dir = Path(run_dir).resolve()
        self.cfg = json.loads((self.dir / "cfg.json").read_text())
        c = self.cfg
        assert not c.get("app_opt", False), "app_opt runs are not supported"
        assert not c.get("antialiased", False) and not c.get("packed", False), "the project's runs are classic, unpacked"
        with contextlib.redirect_stdout(io.StringIO()):
            self.parser = Parser(data_dir=c["data_dir"], exp_name=c["exp_name"], method=c.get("method", ""),
                                 factor=c["data_factor"], normalize=True, test_every=c["test_every"])
        self.valset = Dataset(self.parser, split="val")
        self.device = device
        self.splats = None
        self.step = None

    @property
    def last_step(self) -> int:
        return int(self.cfg["max_steps"]) - 1

    def load(self, step: int):
        path = self.dir / "ckpts" / f"ckpt_{step}.pt"
        if not path.exists():
            raise SystemExit(f"[render_3d] missing {path}")
        ck = torch.load(path, map_location=self.device)
        assert int(ck["step"]) == step, f"{path}: holds step {ck['step']}"
        self.splats = {k: v.detach() for k, v in ck["splats"].items()}
        self.step, self.ckpt = step, path
        return self

    @torch.no_grad()
    def render(self, c2w: torch.Tensor, K: torch.Tensor, width: int, height: int):
        """Runner.rasterize_splats with eval()'s arguments: (enhanced RGB+ED, dark RGB+ED, enhanced alpha)."""
        from rendering_double import rasterization_dual
        s, c = self.splats, self.cfg
        colors = torch.cat([s["sh0"], s["shN"]], 1)
        colors_low = colors * s["adjust_k"] + s["adjust_b"]
        enh, low, a_enh, _, _ = rasterization_dual(
            means=s["means3d"], quats=s["quats"], scales=torch.exp(s["scales"]),
            opacities=torch.sigmoid(s["opacities"]), colors=colors, colors_low=colors_low,
            viewmats=torch.linalg.inv(c2w), Ks=K, width=width, height=height,
            packed=bool(c.get("packed", False)), absgrad=bool(c.get("absgrad", False)),
            sparse_grad=bool(c.get("sparse_grad", False)), rasterize_mode="classic",
            sh_degree=int(c["sh_degree"]), near_plane=float(c["near_plane"]), far_plane=float(c["far_plane"]),
            render_mode="RGB+ED")
        return enh, low, a_enh

    def val_view(self, i: int):
        data = self.valset[i]
        gt = data["image"][None].to(self.device) / 255.0
        c2w, K = data["camtoworld"][None].to(self.device), data["K"][None].to(self.device)
        name = self.parser.image_names[int(self.valset.indices[i])]
        return name, gt, c2w, K


# ------------------------------------------------------------------ --score
_METRICS = {}


def metrics(device):
    """The trainer's metric modules (Runner.__init__), built once."""
    if not _METRICS:
        from torchmetrics.image import PeakSignalNoiseRatio, StructuralSimilarityIndexMeasure
        from torchmetrics.image.lpip import LearnedPerceptualImagePatchSimilarity
        _METRICS.update(ssim=StructuralSimilarityIndexMeasure(data_range=1.0).to(device),
                        psnr=PeakSignalNoiseRatio(data_range=1.0).to(device),
                        lpips=LearnedPerceptualImagePatchSimilarity(normalize=True).to(device))
    return _METRICS


@torch.no_grad()
def score(run: Run):
    """Diagnostics._score_val on the loaded checkpoint: one row per validation view, and the nanmean summary."""
    m = metrics(run.device)
    rows = []
    for i in range(len(run.valset)):
        name, gt, c2w, K = run.val_view(i)
        height, width = gt.shape[1:3]
        enh, _, _ = run.render(c2w, K, width, height)
        pred = torch.clamp(enh[..., :3], 0.0, 1.0)
        p, g = nchw(pred), nchw(gt)
        png = nchw(to_png_levels(pred)).double()
        rows.append({"view": name, "psnr": m["psnr"](p, g).item(), "ssim": m["ssim"](p, g).item(),
                     "lpips": m["lpips"](p, g).item(), "psnr_gtmean": psnr_gt_mean(p, g),
                     "psnr_png": psnr(png, g.double()), "psnr_gtmean_png": psnr_gt_mean(png, g.double()),
                     "mean_render": float(pred.mean()), "mean_gt": float(gt.mean()),
                     **color_metrics(pred[0], gt[0])})
    summary = {k: float(np.nanmean([r[k] for r in rows])) for k in rows[0] if k != "view"}
    return rows, summary


def mode_score(runs, steps, out_root):
    for rd in runs:
        run = Run(rd)
        out = guard_out((out_root or run.dir.parent / "ckpt_scores") / run.dir.name)
        for step in steps:
            tic = time.time()
            run.load(run.last_step if step == -1 else step)
            rows, summ = score(run)
            rec = {"run": str(run.dir), "ckpt": str(run.ckpt), "step": run.step, "max_steps": int(run.cfg["max_steps"]),
                   "n_views": len(rows), **summ, "seconds": time.time() - tic,
                   "script_sha256_16": __import__("hashlib").sha256(Path(__file__).read_bytes()).hexdigest()[:16]}
            ref = run.dir / "rescore" / "val_summary.json"
            if run.step == run.last_step and ref.exists():
                r = json.loads(ref.read_text())
                d = {k: abs(summ[k] - r[k]) for k in ("psnr", "psnr_gtmean", "ssim", "lpips")}
                rec["check_vs_rescore"] = {**{f"abs_d_{k}": v for k, v in d.items()},
                                           "pass": d["psnr"] <= PSNR_TOL and d["psnr_gtmean"] <= PSNR_TOL}
            out.mkdir(parents=True, exist_ok=True)
            (out / f"val_step{run.step:05d}.json").write_text(json.dumps(rec, indent=1))
            with open(out / f"val_step{run.step:05d}.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
            chk = rec.get("check_vs_rescore")
            print(f"[render_3d] {run.dir.name} step {run.step}: psnr {summ['psnr']:.4f}, bm {summ['psnr_gtmean']:.4f}, "
                  f"ssim {summ['ssim']:.4f}, lpips {summ['lpips']:.4f}"
                  + (f"; vs rescore |d psnr| {chk['abs_d_psnr']:.2e}, |d bm| {chk['abs_d_psnr_gtmean']:.2e} -> "
                     f"{'PASS' if chk['pass'] else 'FAIL'}" if chk else "") + f" ({rec['seconds']:.0f} s)", flush=True)
        del run
        torch.cuda.empty_cache()


# ------------------------------------------------------------------ --check_png
def mode_check_png(runs):
    bad = 0
    for rd in runs:
        run = Run(rd).load(Run(rd).last_step)
        name, gt, c2w, K = run.val_view(0)
        enh, _, _ = run.render(c2w, K, gt.shape[2], gt.shape[1])
        mine = (torch.clamp(enh[0, ..., :3], 0.0, 1.0).cpu().numpy() * 255).astype(np.uint8)  # eval()'s truncation
        theirs = imageio.imread(run.dir / "renders" / "val_0000_enh.png")[..., :3]
        d = np.abs(mine.astype(int) - theirs.astype(int))
        ok = mine.shape == theirs.shape and d.max() <= PNG_TOL
        bad += not ok
        print(f"[render_3d] {run.dir.name} val_0000 ({name}): max |d| {d.max()} levels, "
              f"{(d > 0).mean() * 100:.3f}% pixels differ -> {'PASS' if ok else 'FAIL'}")
    return bad


# ------------------------------------------------------------------ V1c: paths and videos
P1_FRAMES, P2_FRAMES, FPS = 300, 240, 30   # P1 about 10 s at 30 fps (plan 2.3); P2 240 frames
P2_EXTEND_DEG = 15.0                        # P2 extends the captured azimuth range by this on each side
ALPHA_MIN = 0.5                             # depth panel: pixels with alpha below this are black
DEPTH_PCT = (2.0, 98.0)                     # depth panel: one range per scene, these percentiles over the path


def _unit(v):
    return v / np.linalg.norm(v)


def camera_frame(run: Run):
    """Scene centre (median of the sparse points), world up (minus the mean camera y, OpenCV y is down), and a
    horizontal basis e1 (towards the mean camera), e2 = up x e1."""
    poses = np.asarray(run.parser.camtoworlds, np.float64)
    centre = np.median(np.asarray(run.parser.points, np.float64), axis=0)
    up = _unit(-poses[:, :3, 1].mean(0))
    off = poses[:, :3, 3] - centre
    horiz = off - (off @ up)[:, None] * up
    e1 = _unit(horiz.mean(0))
    e2 = np.cross(up, e1)
    az = np.arctan2(horiz @ e2, horiz @ e1)
    return poses, centre, up, e1, e2, az, horiz


def path_p1(run: Run, n_frames=P1_FRAMES):
    """P1: every camera (training and test) ordered by azimuth, the arc starting after the largest gap, then
    datasets.traj.generate_interpolated_path. Returns (poses [M, 4, 4], info)."""
    from datasets.traj import generate_interpolated_path
    poses, centre, up, e1, e2, az, _ = camera_frame(run)
    order = np.argsort(az)
    a = az[order]
    gaps = np.diff(np.concatenate([a, a[:1] + 2 * np.pi]))
    start = (int(np.argmax(gaps)) + 1) % len(a)
    order = np.roll(order, -start)
    key = poses[order]
    step = np.linalg.norm(np.diff(key[:, :3, 3], axis=0), axis=1)
    scale = float(np.median(np.linalg.norm(poses[:, :3, 3] - centre, axis=1)))
    n_interp = max(1, int(round(n_frames / (len(key) - 1))))
    path = generate_interpolated_path(key[:, :3, :4], n_interp)
    out = np.concatenate([path, np.repeat(np.array([[[0, 0, 0, 1.0]]]), len(path), 0)], axis=1)
    info = {"n_cameras": len(key), "order": [run.parser.image_names[i] for i in order], "n_frames": len(out),
            "max_keyframe_step": float(step.max()), "max_step_over_scale": float(step.max() / scale),
            "azimuth_span_deg": float(np.degrees(np.ptp(np.unwrap(az[order]))))}
    return out, info


def path_p2(run: Run, n_frames=P2_FRAMES, extend_deg=P2_EXTEND_DEG):
    """P2: an arc at the cameras' median horizontal radius and median height, over the captured azimuth range extended
    by extend_deg on each side, looking at datasets.traj.focus_point_fn of the cameras (OpenCV: x right, y down)."""
    from datasets.traj import focus_point_fn
    poses, centre, up, e1, e2, az, horiz = camera_frame(run)
    a = np.unwrap(az[np.argsort(az)])
    r = float(np.median(np.linalg.norm(horiz, axis=1)))
    h = float(np.median((poses[:, :3, 3] - centre) @ up))
    focus = focus_point_fn(poses[:, :3, :4])
    th = np.linspace(a.min() - np.radians(extend_deg), a.max() + np.radians(extend_deg), n_frames)
    out = []
    for t in th:
        p = centre + r * (np.cos(t) * e1 + np.sin(t) * e2) + h * up
        z = _unit(focus - p)
        x = _unit(np.cross(-up, z))
        y = np.cross(z, x)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, p
        out.append(m)
    info = {"n_frames": n_frames, "radius": r, "height": h, "focus": focus.tolist(),
            "azimuth_deg": [float(np.degrees(th[0])), float(np.degrees(th[-1]))],
            "captured_azimuth_deg": [float(np.degrees(a.min())), float(np.degrees(a.max()))]}
    return np.stack(out), info


@torch.no_grad()
def render_path(run: Run, poses: np.ndarray):
    """Yields (enhanced [H, W, 3] in [0, 1], dark [H, W, 3] >= 0, depth [H, W], alpha [H, W]) per pose, with the
    validation views' K and size (eval()'s rendering)."""
    _, gt, _, K = run.val_view(0)
    H, W = gt.shape[1:3]
    for m in poses:
        c2w = torch.from_numpy(m).float().to(run.device)[None]
        enh, low, a = run.render(c2w, K, W, H)
        yield (torch.clamp(enh[0, ..., :3], 0, 1).cpu().numpy(), torch.clamp(low[0, ..., :3], min=0).cpu().numpy(),
               enh[0, ..., 3].cpu().numpy(), a[0, ..., 0].cpu().numpy())


def display_constants(run: Run, poses: np.ndarray):
    """One display gain (mean enhanced / mean dark over the path) and one depth range (2nd-98th percentile of the
    depth where alpha >= 0.5, every 7th pixel) per scene."""
    se = sd = 0.0
    depths = []
    for e, d, z, a in render_path(run, poses):
        se, sd = se + e.mean(), sd + d.mean()
        depths.append(z[a >= ALPHA_MIN][::7])
    z = np.concatenate(depths)
    lo, hi = np.percentile(z, DEPTH_PCT)
    return {"dark_gain": float(se / max(sd, 1e-8)), "depth_lo": float(lo), "depth_hi": float(hi)}


def _pad16(img):
    h, w = img.shape[:2]
    H, W = -(-h // 16) * 16, -(-w // 16) * 16
    out = np.full((H, W, 3), 255, np.uint8)
    out[:h, :w] = img
    return out


def _header(titles, w, h=34):
    from PIL import Image, ImageDraw
    from final_figures import font
    strip = Image.new("RGB", (w * len(titles), h), "white")
    d = ImageDraw.Draw(strip)
    for j, t in enumerate(titles):
        d.text((j * w + w // 2, h // 2), t, fill="black", font=font(20), anchor="mm")
    return np.asarray(strip)


def triple(e, d, z, a, const):
    import matplotlib
    dark = np.clip(d * const["dark_gain"], 0, 1)
    zn = np.clip((z - const["depth_lo"]) / max(const["depth_hi"] - const["depth_lo"], 1e-8), 0, 1)
    dep = matplotlib.colormaps["turbo"](zn)[..., :3]
    dep[a < ALPHA_MIN] = 0.0
    return (np.concatenate([dark, e, dep], axis=1) * 255 + 0.5).astype(np.uint8)


def write_video(path: Path, frames):
    import imageio as iio
    path.parent.mkdir(parents=True, exist_ok=True)
    w = iio.get_writer(str(path), fps=FPS, macro_block_size=1, quality=8)
    n = 0
    for f in frames:
        w.append_data(_pad16(f))
        n += 1
    w.close()
    return n


def keyframes_png(path: Path, frames_list, n=4):
    idx = np.linspace(0, len(frames_list) - 1, n).round().astype(int)
    imageio.imwrite(path, np.concatenate([frames_list[i] for i in idx], axis=0))


def mode_v1c(scenes, out_root: Path, only=None):
    """Plan 2.3's fixed set: the four main models in every scene on P1 (dark | enhanced | depth, plus a 2x2 comparison
    of the enhanced renders), rung2id on P2 in every scene, the appendix models on P1 for bike and buu. Seed 0, last
    checkpoint. Videos -> <out>/videos/ (git-ignored); keyframe PNGs and paths.json -> <out>/v1c/."""
    from final_figures import APPENDIX, MAIN, run_dir
    out_root = guard_out(out_root)
    vid, still = out_root / "videos", out_root / "v1c"
    still.mkdir(parents=True, exist_ok=True)
    log = {}
    for sc in scenes:
        tic = time.time()
        ref = Run(run_dir(sc, "rung2id", MAIN))
        ref.load(ref.last_step)
        p1, i1 = path_p1(ref)
        p2, i2 = path_p2(ref)
        const = display_constants(ref, p1)  # one gain and one depth range per scene, from rung2id's P1 (fixed rule)
        log[sc] = {"P1": i1, "P2": {k: v for k, v in i2.items()}, "display": const, "videos": []}
        models = [m for m in (APPENDIX if sc in ("bike", "buu") else MAIN) if (run_dir(sc, m, APPENDIX) / "ckpts").is_dir()]
        if only:
            models = [m for m in models if m in only]
        enh_frames = {}
        for m in models:
            run = ref if m == "rung2id" else Run(run_dir(sc, m, APPENDIX))
            if run is not ref:
                run.load(run.last_step)
            W = run.valset[0]["image"].shape[1]
            hdr = _header([f"dark render ×{const['dark_gain']:.1f}", f"{m}: enhanced", "depth"], W)
            frames, enh = [], []
            for e, d, z, a in render_path(run, p1):
                frames.append(np.concatenate([hdr, triple(e, d, z, a, const)], axis=0))
                if m in MAIN:
                    enh.append((e * 255 + 0.5).astype(np.uint8))
            n = write_video(vid / sc / f"{sc}_{m}_P1.mp4", frames)
            keyframes_png(still / f"{sc}_{m}_P1_keyframes.png", frames)
            log[sc]["videos"].append(f"{sc}_{m}_P1.mp4 ({n} frames)")
            if m in MAIN:
                enh_frames[m] = enh
            if m == "rung2id":
                hdr2 = _header([f"dark render ×{const['dark_gain']:.1f}", "rung2id: enhanced (beyond the captured views)",
                                "depth"], W)
                f2 = [np.concatenate([hdr2, triple(e, d, z, a, const)], axis=0) for e, d, z, a in render_path(run, p2)]
                n = write_video(vid / sc / f"{sc}_rung2id_P2.mp4", f2)
                keyframes_png(still / f"{sc}_rung2id_P2_keyframes.png", f2)
                log[sc]["videos"].append(f"{sc}_rung2id_P2.mp4 ({n} frames)")
            if run is not ref:
                del run
                torch.cuda.empty_cache()
        if all(m in enh_frames for m in MAIN):
            W = enh_frames["rung2id"][0].shape[1]
            hdr = _header(list(MAIN)[:2], W), _header(list(MAIN)[2:], W)
            comp = [np.concatenate([hdr[0], np.concatenate([enh_frames[m][t] for m in list(MAIN)[:2]], 1),
                                    hdr[1], np.concatenate([enh_frames[m][t] for m in list(MAIN)[2:]], 1)], 0)
                    for t in range(len(enh_frames["rung2id"]))]
            n = write_video(vid / sc / f"{sc}_compare_P1.mp4", comp)
            keyframes_png(still / f"{sc}_compare_P1_keyframes.png", comp, n=3)
            log[sc]["videos"].append(f"{sc}_compare_P1.mp4 ({n} frames)")
        log[sc]["seconds"] = round(time.time() - tic)
        print(f"[render_3d] {sc}: P1 {i1['n_frames']} frames ({i1['n_cameras']} cameras, azimuth span "
              f"{i1['azimuth_span_deg']:.0f}°, max keyframe step {i1['max_keyframe_step']:.2f} = "
              f"{i1['max_step_over_scale']:.2f} of the scale); P2 {i2['azimuth_deg'][0]:.0f}° to "
              f"{i2['azimuth_deg'][1]:.0f}°; gain ×{const['dark_gain']:.2f}; {len(log[sc]['videos'])} videos "
              f"({log[sc]['seconds']} s)", flush=True)
        del ref
        torch.cuda.empty_cache()
    (still / "paths.json").write_text(json.dumps(log, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--v1c", nargs="+", metavar="SCENE", help="plan 2.3's fixed renders for these scenes")
    g.add_argument("--score", nargs="+", type=Path, metavar="RUN")
    g.add_argument("--check_png", nargs="+", type=Path, metavar="RUN")
    g.add_argument("--score_root", type=Path, metavar="ROOT",
                   help="--score every run folder in ROOT whose checkpoints for all --steps exist; skips those already "
                        "scored (E8: --score_root ../results/long50k --steps 9999 24999)")
    ap.add_argument("--steps", nargs="+", type=int, default=[-1], help="--score: checkpoint steps (-1 = the last)")
    ap.add_argument("--out", type=Path, default=None, help="--score: root for <run>/ (default <run root>/ckpt_scores)")
    ap.add_argument("--models", nargs="+", default=None, help="--v1c: only these models (tests)")
    a = ap.parse_args()
    if a.v1c:
        mode_v1c(a.v1c, a.out or RESULTS / "final_figures", a.models)
    elif a.score_root:
        root = a.score_root.resolve()
        out_root = a.out or root / "ckpt_scores"
        runs = [d for d in sorted(root.iterdir()) if is_run_dir(d) and -1 not in a.steps
                and all((d / "ckpts" / f"ckpt_{s}.pt").exists() for s in a.steps)
                and not all((out_root / d.name / f"val_step{s:05d}.json").exists() for s in a.steps)]
        print(f"[render_3d] {len(runs)} runs to score in {root}")
        mode_score(runs, a.steps, a.out)
    elif a.score:
        mode_score(a.score, a.steps, a.out)
    else:
        sys.exit(1 if mode_check_png(a.check_png) else 0)


if __name__ == "__main__":
    main()
