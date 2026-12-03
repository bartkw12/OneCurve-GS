"""A3: an oracle error budget for the curve models (Implementation_guides/A3_oracle_budget_plan.md; predictions P1-P5
logged 2026-12-02, "A3 predictions", before any A3 code or run). CPU only. It reads the LOM training views' normal-light
images (training views only, never test views), so it is an oracle diagnostic: it decides nothing, and no parameter of
any method is tuned on it.

Per LOM scene, five curve-model classes are fitted by least squares to the training views' GT and scored as
pseudo-targets with the re-score's raw and brightness-matched PSNR (diagnostics.psnr, psnr_gt_mean), next to rung2id's
trained curves (seeds 0-2) and the 2D low-light enhancers LOM ships:

    O-R2    F(min(1, 2^{s_k} x)) on R, G and B                        K + N      Rung 2's class
    O-view  F_k(x) per view on R, G and B                             N K        the per-view class
    O-R3    sum_m w_m F_m(min(1, 2^{s_k} x)), M6's fixed weights      2K + N     Rung 3's class
    O-RGB   F_c(min(1, 2^{s_k} x_c)) per channel                      3K + N     per-channel colour curves
    O-lum   E5's luminance mode with F and s_k                        K + N      the colour-preserving class

Every curve is on Rung 2's knots (K = 32, quadratic; F(0) = 0, F(1) = 1, strictly increasing through softplus
increments), every s has Rung 2's gauge (mean 0; built into the forward), and everything is float64.

Fitting (a deviation from plan section 2, which fitted on a nearest 1/4-size grid): each class's output depends on a
pixel only through its 8-bit input level (O-R3 also through the pixel's fixed weight, O-lum through the pixel's grey
sum), so the sum of squared errors over ALL full-resolution pixels is an exact function of per-level statistics
(counts, sums of GT, and for O-R3 sums of w, w^2 and w GT). The fits minimise that exact full-resolution MSE: Adam
(lr decaying to 1%), keeping the best iterate, then an L-BFGS polish (strong Wolfe). Starts: O-R2 from the identity and
s_init; O-R3 and O-RGB from O-R2's solution (nested, so they can only improve); O-view from the identity and from
O-R2's composed curves, O-lum from the identity with s_init and from O-R2's solution, the better of the two each.
Deterministic, no seeds.

Built-in checks (plan section 5, extended): rung2id's curves (the "actual" method), scored through O-R2's code,
reproduce their rescore/pseudo_targets.csv within 0.01 dB in every view; so do M6's rung3 through O-R3's code (M6's
weights) and E5's rung2idlum through O-lum's (these two were added after the buu smoke, to validate the O-R3 and O-lum
code; they can only make a prediction "not testable"). Each fitted class's training MSE is at most that of the trained
method in it (same class, least squares); O-R3 and O-RGB never fit worse than O-R2; the L-BFGS phase changes the loss
by less than 1e-6 relative over its last 10% (convergence); this script's copy of the GT loader reproduces
diagnostics.load_train_gt. O-view is only approximately nested (reported). A prediction whose inputs fail a check
reads "not testable".

Note (rule 8, found while coding): LOM's Exposure_correction/{HE, IAT, MSEC} outputs come from the over_exp photos,
not the low-light ones (their grey levels rank-correlate with over_exp/ 0.83-0.99, with low/ 0.73-0.93; buu and bike,
view 10). They are scored in a separate over_exp-context table, never with the low-light rows.

    python oracle_budget.py --scenes buu --out ../results/oracle/smoke_a3     (smoke; git-ignored)
    python oracle_budget.py                                                  (-> results/oracle/summary/)
"""

import argparse
import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import cv2
import imageio.v2 as imageio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as nnf  # noqa: E402

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from diagnostics import load_train_gt, nchw, psnr, psnr_gt_mean  # noqa: E402
from protected import refuse_finished  # noqa: E402
from rung0_analyze import INK, INK2, MUTED, SCENES, SEEDS, SERIES, SURFACE, md_table, read_csv, savefig  # noqa: E402
from rung2 import ExposureCurve, make_knots  # noqa: E402
from rung2_preview import load_gt, load_set  # noqa: E402
from rung3 import build_zones  # noqa: E402

RESULTS = EXAMPLES.parent / "results"
ORACLE = RESULTS / "oracle"
RUNG2 = RESULTS / "rung2"
K = 32
LN2 = math.log(2.0)
LUM_EPS = 1e-6          # rung2.LUM_EPS: the floor on the grey level in luminance mode
H_FLOOR = 1e-9          # smallest increment when a start's heights are turned into theta
DECISION = ["buu", "chair", "sofa", "bike"]  # shrub is reported but never decides
D_THRESH = 0.5          # the predictions' threshold, dB bm PSNR (Bart, 2026-12-02)
ACTUAL_TOL = 0.01       # check: rung2id scored here vs its rescore/pseudo_targets.csv, dB, every view
CONV_TOL = 1e-6         # check: relative loss change over the last 10% of the L-BFGS phase
CLASSES = ["O-R2", "O-view", "O-R3", "O-RGB", "O-lum"]
LOW_ENH = ["enh_IAT", "enh_LLVE", "enh_MBLLEN", "enh_RetiNexNet", "enh_SCI", "enh_zerodce"]
UNSUPERVISED = {"enh_SCI", "enh_zerodce"}  # the others were trained on other paired data
OVER_ENH = ["HE", "IAT", "MSEC"]           # Exposure_correction/: computed from over_exp/, context only
LR_THETA, LR_S = 0.05, 0.01
# the trained methods scored through the A3 code of their class: label -> (run variant, class, root)
METHODS = {"actual": ("rung2id", "O-R2", RUNG2), "rung3 (M6)": ("rung3", "O-R3", RESULTS / "rung3"),
           "rung2idlum (E5)": ("rung2idlum", "O-lum", RUNG2)}
XL = torch.arange(256, dtype=torch.float64) / 255.0  # every 8-bit input level


# ------------------------------------------------------------------ output guard
def guard(out: Path) -> Path:
    """Only results/oracle/summary* or a git-ignored results/oracle/smoke*; never a finished folder (rule 6)."""
    out = refuse_finished(out, "oracle_budget")
    if out.parent != ORACLE.resolve() or not (out.name.startswith("summary") or out.name.startswith("smoke")):
        raise SystemExit(f"[oracle_budget] refusing to write to {out}: use results/oracle/summary* or smoke*")
    return out


# ------------------------------------------------------------------ images
def load_aligned(parser, index: int, folder: str) -> np.ndarray:
    """A training view's image from <scene>/<folder>/ (same name, any case of the extension), undistorted and cropped
    as diagnostics.load_train_gt does for high/ (a copy, so the trainer-imported diagnostics.py stays untouched)."""
    low_path = Path(parser.image_paths[index])
    d = low_path.parent.parent / folder
    cands = [p for p in d.iterdir() if p.stem == low_path.stem and p.suffix.lower() in (".jpg", ".jpeg", ".png")]
    if len(cands) != 1:
        raise SystemExit(f"[oracle_budget] {d}: {len(cands)} files for view {low_path.name}")
    image = imageio.imread(cands[0])[..., :3]
    camera_id = parser.camera_ids[index]
    if len(parser.params_dict[camera_id]) > 0:
        mapx, mapy = parser.mapx_dict[camera_id], parser.mapy_dict[camera_id]
        image = cv2.remap(image, mapx, mapy, cv2.INTER_LINEAR)
        x, y, w, h = parser.roi_undist_dict[camera_id]
        image = image[y: y + h, x: x + w]
    return image


def levels(img: torch.Tensor) -> np.ndarray:
    """[1, H, W, 3] float in [0, 1] holding 8-bit levels -> [H, W, 3] int64 levels."""
    return np.clip(np.rint(img[0].numpy().astype(np.float64) * 255.0), 0, 255).astype(np.int64)


def score(pseudo: np.ndarray, gt: torch.Tensor) -> tuple:
    """The re-score's raw and bm PSNR of a [H, W, 3] pseudo-target against gt [1, H, W, 3] (float32, as there)."""
    p = torch.from_numpy(np.clip(pseudo, 0.0, 1.0).astype(np.float32))[None]
    return psnr(nchw(p), nchw(gt)), psnr_gt_mean(nchw(p), nchw(gt))


# ------------------------------------------------------------------ level statistics (exact full-resolution SSE)
def level_stats(lv: list, gt: list, w_lit: torch.Tensor) -> dict:
    """Per view k: per level l (and channel c) counts n and GT sums g; per level the sums of w, w^2 and w g over the
    three channels (O-R3; w = the pixel's lit weight); per (grey sum S, level l) the counts and GT sums (O-lum). All
    float64. G2 = sum of GT^2 and total = number of channel values, so MSE = (sum n p^2 - 2 p g + G2) / total."""
    N = len(lv)
    nc, gc = np.zeros((3, N, 256)), np.zeros((3, N, 256))
    W1, W2, WG = np.zeros((N, 256)), np.zeros((N, 256)), np.zeros((N, 256))
    lk, lS, ll, ln, lg = [], [], [], [], []
    G2, total = 0.0, 0
    for k in range(N):
        x, g = lv[k], gt[k][0].numpy().astype(np.float64)
        w = w_lit[k].numpy().astype(np.float64)
        S = x.sum(-1)
        key_n, key_g = np.zeros(766 * 256), np.zeros(766 * 256)
        for c in range(3):
            xc, gcc = x[..., c].ravel(), g[..., c].ravel()
            nc[c, k] = np.bincount(xc, minlength=256)
            gc[c, k] = np.bincount(xc, weights=gcc, minlength=256)
            W1[k] += np.bincount(xc, weights=w.ravel(), minlength=256)
            W2[k] += np.bincount(xc, weights=w.ravel() ** 2, minlength=256)
            WG[k] += np.bincount(xc, weights=w.ravel() * gcc, minlength=256)
            key = S.ravel() * 256 + xc
            key_n += np.bincount(key, minlength=766 * 256)
            key_g += np.bincount(key, weights=gcc, minlength=766 * 256)
        nz = np.nonzero(key_n)[0]
        lk.append(np.full(len(nz), k))
        lS.append(nz // 256)
        ll.append(nz % 256)
        ln.append(key_n[nz])
        lg.append(key_g[nz])
        G2 += float((g ** 2).sum())
        total += g.size
    t = lambda a: torch.from_numpy(np.asarray(a, dtype=np.float64))  # noqa: E731
    return {"N": N, "nc": t(nc), "gc": t(gc), "n": t(nc.sum(0)), "g": t(gc.sum(0)), "W1": t(W1), "W2": t(W2),
            "WG": t(WG), "lum_k": torch.from_numpy(np.concatenate(lk).astype(np.int64)), "lum_S": t(np.concatenate(lS)),
            "lum_l": t(np.concatenate(ll)), "lum_n": t(np.concatenate(ln)), "lum_g": t(np.concatenate(lg)),
            "G2": G2, "total": float(total)}


# ------------------------------------------------------------------ curves (float64)
def theta64(h: torch.Tensor) -> torch.Tensor:
    """[C, K+1] heights (0 to 1, non-decreasing) -> [C, K] theta with softplus(theta) = K d (increments floored)."""
    d = torch.clamp(torch.diff(h.double(), dim=-1), min=H_FLOOR)
    d = d / d.sum(-1, keepdim=True)
    return torch.log(torch.expm1(d * d.shape[-1]))


def heights64(theta: torch.Tensor) -> torch.Tensor:
    c = torch.cumsum(nnf.softplus(theta), dim=-1)
    return torch.cat([c.new_zeros(c.shape[0], 1), c / c[:, -1:]], dim=1)


def interp_rows(y: torch.Tensor, knots: torch.Tensor, h: torch.Tensor) -> torch.Tensor:
    """Row-wise rung2.interp: y [C, L] in [0, 1], heights h [C, K+1] on shared knots [K+1] -> [C, L]."""
    j = torch.searchsorted(knots[1:-1].contiguous(), y.contiguous(), right=True)
    y0, y1 = knots[j], knots[j + 1]
    h0, h1 = torch.gather(h, 1, j), torch.gather(h, 1, j + 1)
    return h0 + (h1 - h0) * (y - y0) / (y1 - y0)


class Oracle(torch.nn.Module):
    """One class on the level statistics. theta [C, K] (C = 1, N, 2 or 3 curves), s [N] (none for O-view); the gauge
    mean s = 0 is built into gain()."""

    def __init__(self, cls: str, knots: torch.Tensor, h0: torch.Tensor, s0, st: dict):
        super().__init__()
        self.cls, self.st = cls, st
        self.register_buffer("knots", knots.double())
        self.theta = torch.nn.Parameter(theta64(h0))
        self.s = None if s0 is None else torch.nn.Parameter(torch.as_tensor(s0).double().clone())

    def n_params(self) -> int:
        return self.theta.numel() + (0 if self.s is None else self.s.numel())

    def heights(self) -> torch.Tensor:
        return heights64(self.theta)

    def gain(self) -> torch.Tensor:
        return torch.exp(LN2 * (self.s - self.s.mean()))

    def level_curves(self) -> torch.Tensor:
        """The class's curves at every 8-bit level: O-R2 [N, 256]; O-view [N, 256]; O-R3 [2, N, 256] (shadow, lit);
        O-RGB [3, N, 256]. (O-lum works on grey sums; see lum_ratio.)"""
        h, N = self.heights(), self.st["N"]
        if self.cls == "O-view":
            return interp_rows(XL[None].expand(N, -1), self.knots, h)
        y = torch.clamp(self.gain()[:, None] * XL[None], max=1.0).reshape(1, -1)  # [1, N * 256]
        C = h.shape[0]
        return interp_rows(y.expand(C, -1), self.knots, h).reshape(C, N, 256).squeeze(0)

    def lum_ratio(self, k: torch.Tensor, S: torch.Tensor) -> torch.Tensor:
        """O-lum: r = F(min(1, 2^{s_k} Y)) / max(Y, 1e-6) with Y = S / 765, the channel-mean grey."""
        Y = S / 765.0
        y = torch.clamp(self.gain()[k] * Y, max=1.0)
        return interp_rows(y[None], self.knots, self.heights())[0] / torch.clamp(Y, min=LUM_EPS)

    def mse(self) -> torch.Tensor:
        st = self.st
        if self.cls == "O-lum":
            p = torch.clamp(st["lum_l"] / 255.0 * self.lum_ratio(st["lum_k"], st["lum_S"]), max=1.0)
            sse = (st["lum_n"] * p * p - 2.0 * p * st["lum_g"]).sum()
        elif self.cls == "O-R3":
            a, b = self.level_curves()
            dd = b - a
            sse = (st["n"] * a * a + 2 * a * dd * st["W1"] + dd * dd * st["W2"] - 2 * a * st["g"]
                   - 2 * dd * st["WG"]).sum()
        elif self.cls == "O-RGB":
            p = self.level_curves()
            sse = (st["nc"] * p * p - 2.0 * p * st["gc"]).sum()
        else:
            p = self.level_curves()
            sse = (st["n"] * p * p - 2.0 * p * st["g"]).sum()
        return (sse + st["G2"]) / st["total"]

    @torch.no_grad()
    def pseudo(self, k: int, lv: np.ndarray, w_lit=None) -> np.ndarray:
        """[H, W, 3] float64 pseudo-target of view k (levels lv [H, W, 3]), the same function the fit used."""
        if self.cls == "O-lum":
            S = torch.from_numpy(lv.sum(-1).astype(np.float64))
            r = self.lum_ratio(torch.full(S.shape, k, dtype=torch.long).reshape(-1), S.reshape(-1)).reshape(S.shape)
            return np.clip(lv / 255.0 * r.numpy()[..., None], 0.0, 1.0)
        c = self.level_curves().numpy()
        if self.cls in ("O-R2", "O-view"):
            return c[k][lv]
        if self.cls == "O-RGB":
            return np.stack([c[ch, k][lv[..., ch]] for ch in range(3)], -1)
        a, b = c[0, k][lv], c[1, k][lv]
        return a + w_lit[..., None] * (b - a)


def optimise(model: Oracle, adam_steps: int, lbfgs_rounds: int) -> dict:
    """Adam (lr decaying to 1%), keeping the best iterate, then an L-BFGS polish; returns the losses and convergence."""
    groups = [{"params": [model.theta], "lr": LR_THETA}] + ([{"params": [model.s], "lr": LR_S}] if model.s is not None
                                                            else [])
    opt = torch.optim.Adam(groups)
    sched = torch.optim.lr_scheduler.ExponentialLR(opt, gamma=0.01 ** (1.0 / max(adam_steps, 1)))
    start = float(model.mse())
    best, best_state = start, {k: v.detach().clone() for k, v in model.named_parameters()}
    for _ in range(adam_steps):
        loss = model.mse()
        if float(loss) < best:
            best, best_state = float(loss), {k: v.detach().clone() for k, v in model.named_parameters()}
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        sched.step()
    if float(model.mse()) < best:
        best, best_state = float(model.mse()), {k: v.detach().clone() for k, v in model.named_parameters()}
    with torch.no_grad():
        for k, v in model.named_parameters():
            v.copy_(best_state[k])
    lb = torch.optim.LBFGS(list(model.parameters()), lr=1.0, max_iter=20, history_size=50,
                           line_search_fn="strong_wolfe", tolerance_grad=1e-14, tolerance_change=1e-16)

    def closure():
        lb.zero_grad(set_to_none=True)
        lo = model.mse()
        lo.backward()
        return lo

    traj = [best]
    for _ in range(lbfgs_rounds):
        lb.step(closure)
        traj.append(float(model.mse()))
    reverted = not np.isfinite(traj[-1]) or traj[-1] > best
    if reverted:  # never worse than Adam's best
        with torch.no_grad():
            for k, v in model.named_parameters():
                v.copy_(best_state[k])
        traj.append(best)
    i = int(0.9 * (len(traj) - 1))
    final = float(model.mse())
    return {"mse_start": start, "mse_adam": best, "mse": final, "fit_psnr": -10 * math.log10(final),
            "conv_rel_change_last10pct": (traj[i] - traj[-1]) / traj[-1], "lbfgs_rel_gain": (best - final) / final,
            "lbfgs_reverted": bool(reverted)}


def fit_class(cls: str, starts: dict, knots, st, a) -> tuple:
    """Fit cls from every start in starts {name: (h0, s0)}; keep the lowest MSE. Returns (model, info)."""
    runs = {}
    for name, (h0, s0) in starts.items():
        m = Oracle(cls, knots, h0, s0, st)
        runs[name] = (m, optimise(m, a.adam_steps, a.lbfgs_rounds))
    pick = min(runs, key=lambda n: runs[n][1]["mse"])
    m, info = runs[pick]
    return m, {**info, "start": pick, "mse_by_start": {n: r[1]["mse"] for n, r in runs.items()},
               "n_params": m.n_params()}


# ------------------------------------------------------------------ one scene
def scene_budget(sc: str, a) -> dict:
    t0 = time.time()
    d = load_set(sc, "lom")
    gt = load_gt(d)
    N, names = len(d["images"]), d["names"]
    lv = [levels(img) for img in d["images"]]
    w_lit = build_zones(d["images"], d["s0"], 16, 2)["weights"][:, 1]  # [N, H, W], M6's fixed lit weights at s_init
    st = level_stats(lv, gt, w_lit)
    knots = make_knots(K, "quadratic").double()
    ident = knots[None].clone()
    checks, fits, models = {}, {}, {}

    # check: this script's aligned loader reproduces load_train_gt on high/
    checks["gt_loader_max_abs"] = max(int(np.abs(load_aligned(d["parser"], i, "high").astype(np.int64)
                                                 - load_train_gt(d["parser"], i).astype(np.int64)).max())
                                      for i in d["idx"])

    # the five classes
    models["O-R2"], fits["O-R2"] = fit_class("O-R2", {"identity": (ident, d["s0"])}, knots, st, a)
    r2 = models["O-R2"]
    h_r2, s_r2 = r2.heights().detach(), r2.s.detach()
    comp = torch.stack([interp_rows(torch.clamp(g * knots, max=1.0)[None], knots, h_r2)[0] for g in r2.gain().detach()])
    models["O-view"], fits["O-view"] = fit_class(
        "O-view", {"identity": (ident.expand(N, -1), None), "O-R2 composed": (comp, None)}, knots, st, a)
    models["O-R3"], fits["O-R3"] = fit_class("O-R3", {"O-R2": (h_r2.expand(2, -1), s_r2)}, knots, st, a)
    models["O-RGB"], fits["O-RGB"] = fit_class("O-RGB", {"O-R2": (h_r2.expand(3, -1), s_r2)}, knots, st, a)
    models["O-lum"], fits["O-lum"] = fit_class(
        "O-lum", {"identity": (ident, d["s0"]), "O-R2": (h_r2, s_r2)}, knots, st, a)

    # scores at full resolution
    per_view, scores = [], {}

    def add(source, k, pseudo, seed=None):
        raw, bm = score(pseudo, gt[k])
        per_view.append({"scene": sc, "view": names[k], "source": source, "seed": "" if seed is None else seed,
                         "psnr": raw, "psnr_gtmean": bm})
        return raw, bm

    for cls, m in models.items():
        v = np.array([add(cls, k, m.pseudo(k, lv[k], w_lit[k].numpy().astype(np.float64) if cls == "O-R3" else None))
                      for k in range(N)])
        scores[cls] = {"psnr": float(v[:, 0].mean()), "psnr_gtmean": float(v[:, 1].mean())}

    # the trained methods, seeds 0-2, each scored through the A3 code of its class: rung2id ("actual", plan section 4)
    # through O-R2's, M6's rung3 through O-R3's (M6's weights), E5's rung2idlum through O-lum's. Each must reproduce its
    # own rescore/pseudo_targets.csv within 0.01 dB in every view, which checks loading, the GT, the scoring and that
    # class's pseudo-target code; and its training MSE bounds the fitted class's (same class, least squares).
    for tag, (variant, cls, root) in METHODS.items():
        vals, gaps, mses = {"psnr": [], "psnr_gtmean": []}, [], []
        for s in SEEDS:
            rd = root / f"{sc}_{variant}_seed{s}"
            state = json.loads((rd / "diagnostics" / "rung2_state.json").read_text())
            if state["view_names"] != names:
                raise SystemExit(f"[oracle_budget] {rd.name}: training views differ from the loader's")
            want = {"O-R3": ("rgb", 2), "O-lum": ("luminance", 1), "O-R2": ("rgb", 1)}[cls]
            cfg = json.loads((rd / "cfg.json").read_text())
            if (cfg.get("rung2_color", "rgb"), int(cfg.get("rung3_zones", 1))) != want or \
                    cfg.get("rung3_target", "zone") != "zone" or cfg.get("rung2_F_init") != "identity":
                raise SystemExit(f"[oracle_budget] {rd.name}: cfg does not match {cls}'s class")
            if abs(float(np.mean(state["s_final"]))) > 1e-5:
                raise SystemExit(f"[oracle_budget] {rd.name}: mean s {np.mean(state['s_final'])} is not 0")
            h = torch.tensor(state["heights_zones"] if cls == "O-R3" else [state["heights"]], dtype=torch.float64)
            o = Oracle(cls, knots, h, torch.tensor(state["s_final"]), st)
            ref = {r["view"]: r for r in read_csv(rd / "rescore" / "pseudo_targets.csv")}
            v = []
            for k in range(N):
                raw, bm = add(tag, k, o.pseudo(k, lv[k], w_lit[k].numpy().astype(np.float64)), s)
                v.append((raw, bm))
                gaps.append(max(abs(raw - float(ref[names[k]]["pseudo_psnr"])),
                                abs(bm - float(ref[names[k]]["pseudo_psnr_gtmean"]))))
            v = np.array(v)
            vals["psnr"].append(float(v[:, 0].mean()))
            vals["psnr_gtmean"].append(float(v[:, 1].mean()))
            mses.append(float(o.mse()))
        scores[tag] = {"psnr": float(np.mean(vals["psnr"])), "psnr_gtmean": float(np.mean(vals["psnr_gtmean"])),
                       "psnr_by_seed": vals["psnr"], "psnr_gtmean_by_seed": vals["psnr_gtmean"]}
        checks[f"{tag}_max_gap_db"] = float(max(gaps))
        checks[f"{tag}_mse_by_seed"] = mses
        checks[f"{cls}_le_{tag}"] = bool(fits[cls]["mse"] <= min(mses) * (1 + 1e-12))

    # the 2D enhancers LOM ships (low-light inputs), and the over_exp-input exposure correction (context only)
    enh = {}
    for grp, methods in (("Low_light_enhance", LOW_ENH), ("Exposure_correction", OVER_ENH)):
        for mth in methods:
            tag = mth if grp == "Low_light_enhance" else f"over_exp:{mth}"
            v = np.array([add(tag, k, load_aligned(d["parser"], i, f"{grp}/{mth}").astype(np.float64) / 255.0)
                          for k, i in enumerate(d["idx"])])
            enh[tag] = {"psnr": float(v[:, 0].mean()), "psnr_gtmean": float(v[:, 1].mean())}

    # checks of this scene (the method checks are set above)
    checks["r3_le_r2"] = bool(fits["O-R3"]["mse"] <= fits["O-R2"]["mse"] * (1 + 1e-12))
    checks["rgb_le_r2"] = bool(fits["O-RGB"]["mse"] <= fits["O-R2"]["mse"] * (1 + 1e-12))
    checks["view_le_r2"] = bool(fits["O-view"]["mse"] <= fits["O-R2"]["mse"] * (1 + 1e-12))  # reported only
    checks["converged"] = {c: bool(abs(fits[c]["conv_rel_change_last10pct"]) < CONV_TOL) for c in CLASSES}
    curves = {c: models[c].heights().detach().numpy().tolist() for c in ("O-R2", "O-R3", "O-RGB", "O-lum")}
    s_fit = {c: (models[c].s - models[c].s.mean()).detach().numpy().tolist() for c in ("O-R2", "O-R3", "O-RGB", "O-lum")}
    print(f"[oracle_budget] {sc}: {N} views, {time.time() - t0:.0f} s; bm PSNR actual {scores['actual']['psnr_gtmean']:.2f}, "
          + ", ".join(f"{c} {scores[c]['psnr_gtmean']:.2f}" for c in CLASSES), flush=True)
    return {"scene": sc, "views": N, "seconds": round(time.time() - t0, 1), "scores": scores, "enhancers": enh,
            "fits": fits, "checks": checks, "heights": curves, "s": s_fit, "s_init": d["s0"].tolist(),
            "lum_groups": int(st["lum_n"].numel()), "per_view": per_view}


# ------------------------------------------------------------------ readings
def pooled(res: dict, scenes: list, fn) -> dict:
    g = {sc: fn(res[sc]) for sc in scenes}
    out = dict(g)
    out["pooled"] = float(np.mean([g[sc] for sc in scenes]))
    ns = [sc for sc in scenes if sc != "shrub"]
    out["pooled_no_shrub"] = float(np.mean([g[sc] for sc in ns])) if ns else float("nan")
    return out


def readings(res: dict, scenes: list) -> tuple:
    bm = lambda c: pooled(res, scenes, lambda r: r["scores"][c]["psnr_gtmean"])  # noqa: E731
    B = {c: bm(c) for c in CLASSES + list(METHODS)}
    dec = [sc for sc in DECISION if sc in scenes]
    gap = {"O-view − O-R2": {g: B["O-view"][g] - B["O-R2"][g] for g in B["O-R2"]},
           "O-R2 − actual": {g: B["O-R2"][g] - B["actual"][g] for g in B["O-R2"]},
           "O-R3 − O-R2": {g: B["O-R3"][g] - B["O-R2"][g] for g in B["O-R2"]},
           "O-RGB − O-R2": {g: B["O-RGB"][g] - B["O-R2"][g] for g in B["O-R2"]},
           "O-lum − O-R2": {g: B["O-lum"][g] - B["O-R2"][g] for g in B["O-R2"]}}
    ck = {sc: res[sc]["checks"] for sc in scenes}
    conv = lambda c: all(ck[sc]["converged"][c] for sc in scenes)  # noqa: E731
    method_ok = lambda tag, cls: all(ck[sc][f"{tag}_max_gap_db"] <= ACTUAL_TOL and ck[sc][f"{cls}_le_{tag}"]  # noqa: E731
                                     for sc in scenes)
    base_ok = method_ok("actual", "O-R2") and conv("O-R2")  # O-R2 enters every prediction
    r3_ok = conv("O-R3") and all(ck[sc]["r3_le_r2"] for sc in scenes) and method_ok("rung3 (M6)", "O-R3")
    testable = {"P1": base_ok and conv("O-view"), "P2": base_ok and r3_ok, "P3": base_ok and r3_ok,
                "P4": base_ok and conv("O-lum") and method_ok("rung2idlum (E5)", "O-lum"),
                "P5": base_ok and conv("O-RGB") and all(ck[sc]["rgb_le_r2"] for sc in scenes)}
    holds = {"P1": all(gap["O-view − O-R2"][sc] < D_THRESH for sc in dec),
             "P2": gap["O-R3 − O-R2"]["pooled"] < D_THRESH,
             "P3": all(gap["O-R2 − actual"][sc] > gap["O-R3 − O-R2"][sc] for sc in dec),
             "P4": all(B["O-lum"][sc] < B["O-R2"][sc] for sc in dec),
             "P5": all(gap["O-RGB − O-R2"][sc] < D_THRESH for sc in dec)}
    p2_ns = gap["O-R3 − O-R2"]["pooled_no_shrub"] < D_THRESH
    full = len(dec) == len(DECISION) and "shrub" in scenes
    verdict = {p: ("not testable" if not testable[p] else "holds" if holds[p] else "fails") if full
               else "n/a (needs all five scenes)" for p in holds}
    f = lambda x: f"{x:+.2f}"  # noqa: E731
    per = lambda key: ", ".join(f"{sc} {f(gap[key][sc])}" for sc in dec)  # noqa: E731
    lines = [
        f"- **P1** (O-view − O-R2 < {D_THRESH} dB bm PSNR in every decision scene): {per('O-view − O-R2')} "
        f"(shrub {f(gap['O-view − O-R2'].get('shrub', float('nan')))}) -> **{verdict['P1']}**.",
        f"- **P2** (O-R3 − O-R2 < {D_THRESH} dB pooled): pooled {f(gap['O-R3 − O-R2']['pooled'])}, without shrub "
        f"{f(gap['O-R3 − O-R2']['pooled_no_shrub'])}"
        + ("" if p2_ns == holds["P2"] else " -> **differs without shrub**") + f" -> **{verdict['P2']}**.",
        f"- **P3** (O-R2 − actual > O-R3 − O-R2 in every decision scene): "
        + ", ".join(f"{sc} {f(gap['O-R2 − actual'][sc])} vs {f(gap['O-R3 − O-R2'][sc])}" for sc in dec)
        + f" -> **{verdict['P3']}**.",
        f"- **P4** (O-lum < O-R2 in every decision scene): O-lum − O-R2 {per('O-lum − O-R2')} -> **{verdict['P4']}**.",
        f"- **P5** (O-RGB − O-R2 < {D_THRESH} dB in every decision scene): {per('O-RGB − O-R2')} -> **{verdict['P5']}**."]
    return B, gap, verdict, lines


# ------------------------------------------------------------------ figure
def figure(res: dict, scenes: list, B: dict, out: Path):
    figs = out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    groups = list(scenes) + ["pooled"]
    xs = np.arange(len(groups))
    fig, axes = plt.subplots(2, 1, figsize=(9.5, 8.2), sharex=True)
    series = [("actual (rung2id)", "actual", INK, "o"), ("O-R2", "O-R2", SERIES[0], "o"),
              ("O-view", "O-view", SERIES[1], "s"), ("O-R3", "O-R3", SERIES[2], "^"),
              ("O-RGB", "O-RGB", SERIES[3], "D"), ("O-lum", "O-lum", SERIES[4], "v")]
    for i, (lab, key, col, mk) in enumerate(series):
        off = (i - (len(series) - 1) / 2) * 0.1
        axes[0].plot(xs + off, [B[key][g] for g in groups], ls="none", marker=mk, ms=8, color=col,
                     markeredgecolor=SURFACE, markeredgewidth=1.0, label=lab)
    axes[0].set_ylabel("pseudo-target bm PSNR (dB)")
    axes[0].set_title("Curve-model classes fitted to the GT (oracle) and the actual method", loc="left")
    axes[0].legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.04))
    enh = [("actual (rung2id)", lambda r: r["scores"]["actual"]["psnr_gtmean"], INK, "o")]
    marks = ["s", "^", "D", "v", "P", "X"]
    for j, mth in enumerate(LOW_ENH):
        enh.append((mth.replace("enh_", "") + (" (unsup.)" if mth in UNSUPERVISED else ""),
                    lambda r, m=mth: r["enhancers"][m]["psnr_gtmean"], INK2 if mth in UNSUPERVISED else MUTED, marks[j]))
    for i, (lab, fn, col, mk) in enumerate(enh):
        vals = pooled(res, scenes, fn)
        off = (i - (len(enh) - 1) / 2) * 0.09
        axes[1].plot(xs + off, [vals[g] for g in groups], ls="none", marker=mk, ms=8, color=col,
                     markeredgecolor=SURFACE, markeredgewidth=1.0, label=lab)
    axes[1].set_ylabel("pseudo-target bm PSNR (dB)")
    axes[1].set_title("2D low-light enhancers LOM ships, scored the same way (per view; no 3D consistency)", loc="left")
    axes[1].set_xticks(xs)
    axes[1].set_xticklabels(groups)
    axes[1].legend(loc="upper center", ncol=4, bbox_to_anchor=(0.5, -0.1))
    fig.subplots_adjust(hspace=0.55)
    savefig(fig, "oracle_budget_bm_psnr", figs)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", nargs="+", default=SCENES, choices=SCENES)
    ap.add_argument("--out", type=Path, default=ORACLE / "summary")
    ap.add_argument("--adam_steps", type=int, default=3000)
    ap.add_argument("--lbfgs_rounds", type=int, default=150)
    ap.add_argument("--threads", type=int, default=4, help="CPU threads (a GPU batch may be running)")
    a = ap.parse_args()
    out = guard(a.out)
    torch.set_num_threads(a.threads)
    t0 = time.time()
    scenes = [s for s in SCENES if s in a.scenes]
    res = {sc: scene_budget(sc, a) for sc in scenes}
    B, gap, verdict, pred_lines = readings(res, scenes)
    out.mkdir(parents=True, exist_ok=True)

    raw = {c: pooled(res, scenes, lambda r, c=c: r["scores"][c]["psnr"]) for c in CLASSES + list(METHODS)}
    groups = list(scenes) + ["pooled", "pooled_no_shrub"]
    cols = ["actual"] + CLASSES + ["rung3 (M6)", "rung2idlum (E5)"]
    t_bm = [{"scene": g, **{c: f"{B[c][g]:.2f}" for c in cols}} for g in groups]
    t_raw = [{"scene": g, **{c: f"{raw[c][g]:.2f}" for c in cols}} for g in groups]
    for row, g in zip(t_bm, groups):
        if g in res:
            for tag in METHODS:
                row[tag] += f" ± {np.std(res[g]['scores'][tag]['psnr_gtmean_by_seed'], ddof=1):.3f}"
    rgap = {"O-view − O-R2": ("O-view", "O-R2"), "O-R2 − actual": ("O-R2", "actual"), "O-R3 − O-R2": ("O-R3", "O-R2"),
            "O-RGB − O-R2": ("O-RGB", "O-R2"), "O-lum − O-R2": ("O-lum", "O-R2")}
    extra = {"O-R3 − rung3 (M6)": ("O-R3", "rung3 (M6)"), "O-lum − rung2idlum (E5)": ("O-lum", "rung2idlum (E5)")}
    t_gap = [{"scene": g, **{f"{k} (bm)": f"{gap[k][g]:+.2f}" for k in gap},
              **{f"{k} (raw)": f"{raw[x][g] - raw[y][g]:+.2f}" for k, (x, y) in rgap.items()}} for g in groups]
    t_gap2 = [{"scene": g, **{f"{k} (bm)": f"{B[x][g] - B[y][g]:+.2f}" for k, (x, y) in extra.items()},
               **{f"{k} (raw)": f"{raw[x][g] - raw[y][g]:+.2f}" for k, (x, y) in extra.items()}} for g in groups]
    low_enh = {m: pooled(res, scenes, lambda r, m=m: r["enhancers"][m]["psnr_gtmean"]) for m in LOW_ENH}
    low_raw = {m: pooled(res, scenes, lambda r, m=m: r["enhancers"][m]["psnr"]) for m in LOW_ENH}
    t_enh = [{"method": m.replace("enh_", ""), "training": "unsupervised" if m in UNSUPERVISED else "other paired data",
              **{g: f"{low_enh[m][g]:.2f} / {low_raw[m][g]:.2f}" for g in groups}} for m in LOW_ENH]
    t_enh.append({"method": "actual (rung2id)", "training": "unsupervised (this project)",
                  **{g: f"{B['actual'][g]:.2f} / {raw['actual'][g]:.2f}" for g in groups}})
    ov = {m: pooled(res, scenes, lambda r, m=m: r["enhancers"][f"over_exp:{m}"]["psnr_gtmean"]) for m in OVER_ENH}
    ov_raw = {m: pooled(res, scenes, lambda r, m=m: r["enhancers"][f"over_exp:{m}"]["psnr"]) for m in OVER_ENH}
    t_over = [{"method": m, **{g: f"{ov[m][g]:.2f} / {ov_raw[m][g]:.2f}" for g in groups}} for m in OVER_ENH]
    t_fit = [{"scene": sc, "class": c, "params": res[sc]["fits"][c]["n_params"],
              "fit MSE": f"{res[sc]['fits'][c]['mse']:.6f}", "fit PSNR": f"{res[sc]['fits'][c]['fit_psnr']:.3f}",
              "start (chosen)": res[sc]["fits"][c]["start"],
              "MSE by start": "; ".join(f"{n} {v:.6f}" for n, v in res[sc]["fits"][c]["mse_by_start"].items()),
              "L-BFGS gain (rel.)": f"{res[sc]['fits'][c]['lbfgs_rel_gain']:.1e}"
                                    + (" (reverted)" if res[sc]["fits"][c]["lbfgs_reverted"] else ""),
              "last-10% change (rel.)": f"{res[sc]['fits'][c]['conv_rel_change_last10pct']:.1e}"}
             for sc in scenes for c in CLASSES]
    t_chk = [{"scene": sc,
              **{f"{tag} vs its rescore, max abs Δ dB": f"{res[sc]['checks'][f'{tag}_max_gap_db']:.4f}"
                 for tag in METHODS},
              **{f"{cls} MSE ≤ {tag}'s": str(res[sc]["checks"][f"{cls}_le_{tag}"]) for tag, (_, cls, _) in METHODS.items()},
              "O-R3 ≤ O-R2": str(res[sc]["checks"]["r3_le_r2"]), "O-RGB ≤ O-R2": str(res[sc]["checks"]["rgb_le_r2"]),
              "O-view ≤ O-R2 (reported)": str(res[sc]["checks"]["view_le_r2"]),
              "converged (all classes)": str(all(res[sc]["checks"]["converged"].values())),
              "GT loader vs load_train_gt, max abs Δ level": res[sc]["checks"]["gt_loader_max_abs"]} for sc in scenes]
    chk_ok = all(all(res[sc]["checks"][f"{tag}_max_gap_db"] <= ACTUAL_TOL and res[sc]["checks"][f"{cls}_le_{tag}"]
                     for tag, (_, cls, _) in METHODS.items())
                 and res[sc]["checks"]["r3_le_r2"] and res[sc]["checks"]["rgb_le_r2"]
                 and all(res[sc]["checks"]["converged"].values()) and res[sc]["checks"]["gt_loader_max_abs"] == 0
                 for sc in scenes)
    view_below = [sc for sc in scenes if not res[sc]["checks"]["view_le_r2"]]

    meta = {"date": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0), "torch": torch.__version__,
            "args": {k: str(v) for k, v in vars(a).items()}, "scenes": scenes,
            **{f"{n}_sha256_16": hashlib.sha256((EXAMPLES / n).read_bytes()).hexdigest()[:16]
               for n in ("oracle_budget.py", "rung2.py", "rung3.py", "rung2_preview.py", "diagnostics.py")}}
    dec = [f"- **Built-in checks** (plan section 5): {'all pass' if chk_ok else '**a check FAILS** (see the table)'}"
           f"{'' if not view_below else f'; O-view fits worse than O-R2 in {view_below} (only approximately nested; reported)'}."
           ] + pred_lines + ["- **Nothing is decided by these** (plan section 4): they say where the remaining error lies."]
    per_view = [r for sc in scenes for r in res[sc]["per_view"]]
    with open(out / "per_view.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_view[0]))
        w.writeheader()
        w.writerows(per_view)
    numbers = {"meta": meta, "decisions": dec, "verdicts": verdict, "bm": B, "raw": raw, "gaps_bm": gap,
               "low_light_enhancers_bm": low_enh, "low_light_enhancers_raw": low_raw,
               "over_exp_context_bm": ov, "over_exp_context_raw": ov_raw, "checks_ok": chk_ok,
               "scenes": {sc: {k: v for k, v in res[sc].items() if k != "per_view"} for sc in scenes}}
    (out / "numbers.json").write_text(json.dumps(numbers, indent=1, default=float), encoding="utf-8")
    md = ["# A3: oracle error budget for the curve models (LOM training views)\n",
          f"Predictions P1–P5 logged 2026-12-02 (\"A3 predictions\"), before any A3 code or run; threshold {D_THRESH} dB bm "
          f"PSNR; decision scenes {', '.join(DECISION)}; shrub reported only. Every number is *measured*. Fits: exact "
          f"least squares over all full-resolution training pixels (level statistics), deterministic. GT: training "
          f"views only. Generated {meta['date']} in {meta['seconds']} s by `oracle_budget.py` "
          f"({meta['oracle_budget.py_sha256_16']}).\n",
          "## Readings\n", "\n".join(dec), ""]
    tables = {
        "bm PSNR of the pseudo-targets per class (mean over training views; actual = rung2id, mean ± sd over seeds 0–2)":
            t_bm,
        "Raw PSNR of the pseudo-targets per class": t_raw,
        "Gaps (dB; bm and raw)": t_gap,
        "Within-class target cost of M6 and E5 (reported only): each oracle class against the trained method of the "
        "same class": t_gap2,
        "2D low-light enhancers LOM ships, scored the same way (bm / raw PSNR; per view, no 3D consistency)": t_enh,
        "Context only, NOT low-light: LOM's Exposure_correction outputs, which are computed from the over_exp photos "
        "(bm / raw PSNR against the same GT)": t_over,
        "Fits: parameters, training MSE (exact, full resolution), the start kept, convergence": t_fit,
        "Built-in checks (plan section 5)": t_chk}
    for title, rows in tables.items():
        md += [f"\n## {title}\n", md_table(rows)]
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    figure(res, scenes, B, out)
    print("\n".join(dec))
    print(f"[oracle_budget] wrote {out} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
