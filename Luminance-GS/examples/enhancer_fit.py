"""A4: 2D-enhancer targets fitted through the shared curve (Implementation_guides/A4_enhancer_target_plan.md; readings
and guesses logged 2026-12-06, "A4/E10 step 0 and predictions", before any A4 code or run). CPU only. Exploratory: it
decides nothing; it gates E10 (plan section 3).

Per LOM scene, LOM's 2D low-light enhancer outputs (Zero-DCE primary; SCI and MBLLEN reported) replace the GT as the
least-squares target of A3's curve-model classes, and each fit is scored against the training views' GT exactly as A3
scores (diagnostics.psnr, psnr_gt_mean through oracle_budget.score):

    O-R2    F(min(1, 2^{s_k} x)) on R, G and B                        K + N
    O-view  F_k(x) per view                                           N K
    O-WB    F(min(1, 2^{s_k + w_c} x_c)), sum_c w_c = 0               K + N + 2   (new; OracleWB below)
    O-RGB   F_c(min(1, 2^{s_k} x_c)) per channel                      3K + N

Brightness anchoring (plan 1.1; Bart's option a, made linear on 2026-12-06 after the buu smoke showed that the first
rule, a power T^gamma, flattened Zero-DCE's contrast: log "A4: anchor made linear"): each enhancer output T (in [0, 1])
gets one gain a per scene, T_a = min(1, a T), with a chosen so that the mean of T_a over all training pixels and
channels equals m, the mean of rung2id's final pseudo-targets (seeds 0-2). No GT enters m or a. bm PSNR ignores a
global scale, so the anchor changes it only through clipped values (reported). Readings and E10 use T_a; unanchored T
is reported with raw and O-R2 only.

oracle_budget.py is imported unchanged (its sha256 is checked before and after). Its fit_class builds the base Oracle
and its optimise gives Adam only theta and s, so O-WB is a subclass with the channel offsets packed into s (length
N + 3) and its own small fit loop that calls optimise (plan section 9, finding 4).

E10's targets (plan 1.5) are written for anchored Zero-DCE: per scene fit.npy (O-R2), fitrgb.npy (O-RGB) and
r2idfix_seed{0,1,2}.npy (rung2id's final pseudo-targets) as [N, 3, 256] float32 tables (pseudo-target value per view,
channel and 8-bit input level; pseudo[..., c] = table[k, c, round(255 x[..., c])]), and raw.npz (the aligned uint8
Zero-DCE images, one key per view, plus the 256-entry float32 anchor lookup). A full run writes them to
results/enhfit/targets/ (once; refused if the folder exists), through a .partial folder renamed at the end.

    python enhancer_fit.py --scenes buu --out ../results/enhfit/smoke_a4      (smoke; git-ignored)
    python enhancer_fit.py                                                    (-> results/enhfit/summary/, targets/)
"""

import argparse
import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

import oracle_budget  # noqa: E402  (unchanged; sets matplotlib's Agg backend on import)
from oracle_budget import (LN2, XL, Oracle, fit_class, interp_rows, level_stats, levels, load_aligned,  # noqa: E402
                           optimise, score)
import matplotlib.pyplot as plt  # noqa: E402
from protected import refuse_finished  # noqa: E402
from rung0_analyze import INK, MUTED, SCENES, SEEDS, SERIES, SURFACE, md_table, read_csv, savefig  # noqa: E402
from rung2 import make_knots  # noqa: E402
from rung2_preview import load_gt, load_set  # noqa: E402

RESULTS = EXAMPLES.parent / "results"
ENHFIT = RESULTS / "enhfit"
TARGETS = ENHFIT / "targets"
RUNG2 = RESULTS / "rung2"
A3_NUMBERS = RESULTS / "oracle" / "summary" / "numbers.json"
OB_SHA16 = "da444d1cc746d463"  # oracle_budget.py as logged (A3 and "A4/E10 step 0 and predictions")
K = 32
DECISION = ["buu", "chair", "sofa", "bike"]  # shrub is reported but never decides
D_THRESH = 0.5      # the readings' threshold, dB bm PSNR
Q4_MIN = 0.1        # Q4 is "n/a" where O-RGB - O-R2 is below this (dB)
TOL_DB = 0.01       # reproduction and round-trip checks, dB
M_TOL = 1e-4        # anchor checks: mean(T_a) vs m, and m vs the CSVs' mean_pseudo
CONV_TOL = 1e-6     # relative loss change over the last 10% of the L-BFGS phase (as A3)
ENH = ["enh_zerodce", "enh_SCI", "enh_MBLLEN"]
PRIMARY = "enh_zerodce"
SHORT = {"enh_zerodce": "Zero-DCE", "enh_SCI": "SCI", "enh_MBLLEN": "MBLLEN"}
FULL = ["O-R2", "O-view", "O-WB", "O-RGB"]
A3_CLASSES = ["O-R2", "O-view", "O-RGB"]  # the GT-target classes A3 also fitted (import-path check)


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ output guard
def guard(out: Path) -> Path:
    """Only results/enhfit/summary* or a git-ignored results/enhfit/smoke*; never a finished folder (rule 6)."""
    out = refuse_finished(out, "enhancer_fit")
    if out.parent != ENHFIT.resolve() or not (out.name.startswith("summary") or out.name.startswith("smoke")):
        raise SystemExit(f"[enhancer_fit] refusing to write to {out}: use results/enhfit/summary* or smoke*")
    return out


def targets_dir(out: Path) -> Path:
    """E10's targets: results/enhfit/targets/ for a full run (written once), <out>/targets for a smoke."""
    tdir = (out / "targets") if out.name.startswith("smoke") else refuse_finished(TARGETS, "enhancer_fit")
    if not out.name.startswith("smoke") and (tdir.exists() or tdir.with_name(tdir.name + ".partial").exists()):
        raise SystemExit(f"[enhancer_fit] {tdir} (or its .partial) exists: E10's targets are written once")
    return tdir


# ------------------------------------------------------------------ O-WB
class OracleWB(Oracle):
    """O-WB: F(min(1, 2^{s_k + w_c} x_c)). s holds [N exposures | 3 channel offsets]; gauges: mean exposure 0 and
    sum of offsets 0, built into the forward (so oracle_budget.optimise fits both with Adam and L-BFGS)."""

    def __init__(self, knots: torch.Tensor, h0: torch.Tensor, s0, st: dict):
        s_full = torch.cat([torch.as_tensor(s0).double().reshape(-1), torch.zeros(3, dtype=torch.float64)])
        super().__init__("O-WB", knots, h0, s_full, st)

    def n_params(self) -> int:
        return self.theta.numel() + self.st["N"] + 2

    def gain(self) -> torch.Tensor:
        s = self.s[: self.st["N"]]
        return torch.exp(LN2 * (s - s.mean()))

    def wb(self) -> torch.Tensor:
        w = self.s[self.st["N"]:]
        return w - w.mean()

    def level_curves(self) -> torch.Tensor:
        """[3, N, 256]: channel c of view k at every 8-bit level."""
        N = self.st["N"]
        g = self.gain()[None, :, None] * torch.exp(LN2 * self.wb())[:, None, None]  # [3, N, 1]
        y = torch.clamp(g * XL[None, None], max=1.0).reshape(1, -1)
        return interp_rows(y, self.knots, self.heights()).reshape(3, N, 256)

    def mse(self) -> torch.Tensor:
        st, p = self.st, self.level_curves()
        sse = (st["nc"] * p * p - 2.0 * p * st["gc"]).sum()
        return (sse + st["G2"]) / st["total"]

    @torch.no_grad()
    def pseudo(self, k: int, lv: np.ndarray, w_lit=None) -> np.ndarray:
        c = self.level_curves().numpy()
        return np.stack([c[ch, k][lv[..., ch]] for ch in range(3)], -1)


def fit_target(st: dict, knots: torch.Tensor, s0: torch.Tensor, N: int, a, full: bool = True) -> tuple:
    """A3's starts: O-R2 from the identity and s_init; O-view from the identity and O-R2's composed curves (better
    kept); O-WB (w = 0) and O-RGB from O-R2's solution, so both fit at least as well as O-R2."""
    ident = knots[None].clone()
    models, fits = {}, {}
    models["O-R2"], fits["O-R2"] = fit_class("O-R2", {"identity": (ident, s0)}, knots, st, a)
    fits["O-R2"] = polish(models["O-R2"], fits["O-R2"], a)
    if not full:
        return models, fits
    r2 = models["O-R2"]
    h_r2, s_r2 = r2.heights().detach(), r2.s.detach()
    comp = torch.stack([interp_rows(torch.clamp(g * knots, max=1.0)[None], knots, h_r2)[0] for g in r2.gain().detach()])
    models["O-view"], fits["O-view"] = fit_class(
        "O-view", {"identity": (ident.expand(N, -1), None), "O-R2 composed": (comp, None)}, knots, st, a)
    fits["O-view"] = polish(models["O-view"], fits["O-view"], a)
    wb = OracleWB(knots, h_r2, s_r2, st)
    info = polish(wb, optimise(wb, a.adam_steps, a.lbfgs_rounds), a)
    models["O-WB"] = wb
    fits["O-WB"] = {**info, "start": "O-R2", "mse_by_start": {"O-R2": info["mse"]}, "n_params": wb.n_params(),
                    "w": wb.wb().detach().numpy().tolist()}
    models["O-RGB"], fits["O-RGB"] = fit_class("O-RGB", {"O-R2": (h_r2.expand(3, -1), s_r2)}, knots, st, a)
    fits["O-RGB"] = polish(models["O-RGB"], fits["O-RGB"], a)
    return models, fits


# ------------------------------------------------------------------ anchoring
def anchor_lut(a: float) -> np.ndarray:
    """The anchored value of each 8-bit level: min(1, a l / 255)."""
    return np.minimum(1.0, a * np.arange(256) / 255.0)


def solve_gain(counts: np.ndarray, m: float) -> float:
    """a with sum_l counts[l] min(1, a l/255) / sum counts = m (bisection in log a on [0.01, 100]; the mean increases
    in a). T is 8-bit, so the level histogram gives the mean exactly, clipping included."""
    tot = counts.sum()
    mean = lambda a: float((counts * anchor_lut(a)).sum() / tot)  # noqa: E731
    lo, hi = math.log(0.01), math.log(100.0)
    if not mean(math.exp(lo)) <= m <= mean(math.exp(hi)):
        raise SystemExit(f"[enhancer_fit] anchor m = {m:.4f} outside the reachable range")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if mean(math.exp(mid)) < m:
            lo = mid
        else:
            hi = mid
        if abs(mean(math.exp(mid)) - m) < 1e-7 * m:
            break
    return math.exp(0.5 * (lo + hi))


def clip_share(counts: np.ndarray, a: float) -> float:
    """Fraction of channel values that the anchor clips (a l / 255 > 1)."""
    return float(counts[a * np.arange(256) / 255.0 > 1.0].sum() / counts.sum())


def polish(model: Oracle, info: dict, a) -> dict:
    """If a fit has not met the convergence check, more L-BFGS passes from where it stopped (at most 3; Adam is not
    rerun). Converged fits, such as every A3 fit to the GT, are untouched, so the import path still reproduces A3."""
    passes = 0
    while abs(info["conv_rel_change_last10pct"]) >= CONV_TOL and passes < 3:
        more = optimise(model, 0, a.lbfgs_rounds)
        passes += 1
        info = {**info, **{k: more[k] for k in ("mse", "fit_psnr", "conv_rel_change_last10pct", "lbfgs_reverted")},
                "lbfgs_rel_gain": (info["mse"] - more["mse"]) / more["mse"] + info["lbfgs_rel_gain"]}
    return {**info, "extra_lbfgs_passes": passes}


def table_of(model: Oracle) -> np.ndarray:
    """[N, 3, 256] float32: the model's pseudo-target per view, channel and 8-bit input level."""
    c = model.level_curves().detach().numpy()
    c = np.repeat(c[:, None], 3, axis=1) if c.ndim == 2 else c.transpose(1, 0, 2)
    return np.ascontiguousarray(c, dtype=np.float32)


def apply_table(tab: np.ndarray, k: int, lvk: np.ndarray) -> np.ndarray:
    """The lookup E10 uses: pseudo[..., c] = table[k, c, level[..., c]]."""
    return np.stack([tab[k, c][lvk[..., c]] for c in range(3)], -1).astype(np.float64)


# ------------------------------------------------------------------ one scene
def scene_a4(sc: str, a, a3: dict, tdir) -> dict:
    t0 = time.time()
    d = load_set(sc, "lom")
    gt = load_gt(d)
    N, names, idx = len(d["images"]), d["names"], d["idx"]
    lv = [levels(img) for img in d["images"]]
    zeros = [torch.zeros(img.shape[1:3], dtype=torch.float64) for img in d["images"]]  # no O-R3: lit weights unused
    knots = make_knots(K, "quadratic").double()
    a3s = a3["scenes"][sc]
    checks, scores, fits, per_view, extra = {}, {}, {}, [], {}

    def add(source, k, pseudo, seed=None):
        raw, bm = score(pseudo, gt[k])
        per_view.append({"scene": sc, "view": names[k], "source": source, "seed": "" if seed is None else seed,
                         "psnr": raw, "psnr_gtmean": bm})
        return raw, bm

    def put(source, vals):
        v = np.array(vals)
        scores[source] = {"psnr": float(v[:, 0].mean()), "psnr_gtmean": float(v[:, 1].mean())}

    def fitted(prefix, models):
        for c, m in models.items():
            put(f"{prefix}:{c}", [add(f"{prefix}:{c}", k, m.pseudo(k, lv[k])) for k in range(N)])

    # --- the GT as target: the import path must reproduce A3 (O-WB on the GT is reported, new)
    st = level_stats(lv, gt, zeros)
    models_gt, fits["GT"] = fit_target(st, knots, d["s0"], N, a)
    fitted("GT", models_gt)
    checks["gt_import_max_gap_db"] = float(max(abs(scores[f"GT:{c}"][key] - a3s["scores"][c][key])
                                               for c in A3_CLASSES for key in ("psnr", "psnr_gtmean")))
    del st

    # --- rung2id ("actual", seeds 0-2): reproduction, the anchor m, gray-world
    r2id, gaps, means, csv_means, act, gw = {}, [], [], [], [], []
    for s in SEEDS:
        rd = RUNG2 / f"{sc}_rung2id_seed{s}"
        state = json.loads((rd / "diagnostics" / "rung2_state.json").read_text())
        if state["view_names"] != names:
            raise SystemExit(f"[enhancer_fit] {rd.name}: training views differ from the loader's")
        cfg = json.loads((rd / "cfg.json").read_text())
        if cfg.get("rung2_F_init") != "identity" or (cfg.get("rung2_color") or "rgb") != "rgb" or \
                int(cfg.get("rung3_zones") or 1) != 1 or cfg.get("curve_model") != "rung2":
            raise SystemExit(f"[enhancer_fit] {rd.name}: cfg is not rung2id's")
        if abs(float(np.mean(state["s_final"]))) > 1e-5:
            raise SystemExit(f"[enhancer_fit] {rd.name}: mean s {np.mean(state['s_final'])} is not 0")
        o = Oracle("O-R2", knots, torch.tensor([state["heights"]], dtype=torch.float64),
                   torch.tensor(state["s_final"]), {"N": N})
        r2id[s] = o
        ref = {r["view"]: r for r in read_csv(rd / "rescore" / "pseudo_targets.csv")}
        pseudos = [o.pseudo(k, lv[k]) for k in range(N)]
        v = []
        for k in range(N):
            raw, bm = add("actual", k, pseudos[k], s)
            v.append((raw, bm))
            gaps.append(max(abs(raw - float(ref[names[k]]["pseudo_psnr"])),
                            abs(bm - float(ref[names[k]]["pseudo_psnr_gtmean"]))))
        act.append(np.array(v))
        means.append(float(np.mean([p.mean() for p in pseudos])))
        csv_means.append(float(np.mean([float(ref[n]["mean_pseudo"]) for n in names])))
        # gray-world (plan 1.3): per-scene channel gains so each channel's mean over all training pixels is the grey mean
        mu = np.sum([p.reshape(-1, 3).sum(0) for p in pseudos], axis=0) / sum(p.shape[0] * p.shape[1] for p in pseudos)
        gains = mu.mean() / mu
        gw.append(np.array([add("actual+grayworld", k, np.clip(pseudos[k] * gains, 0.0, 1.0), s) for k in range(N)]))
        extra.setdefault("grayworld_gains", []).append(gains.tolist())
    scores["actual"] = {"psnr": float(np.mean([x[:, 0].mean() for x in act])),
                        "psnr_gtmean": float(np.mean([x[:, 1].mean() for x in act])),
                        "psnr_gtmean_by_seed": [float(x[:, 1].mean()) for x in act]}
    scores["actual+grayworld"] = {"psnr": float(np.mean([x[:, 0].mean() for x in gw])),
                                  "psnr_gtmean": float(np.mean([x[:, 1].mean() for x in gw]))}
    m_anchor = float(np.mean(means))
    checks["actual_max_gap_db"] = float(max(gaps))
    checks["actual_vs_a3_db"] = float(max(abs(scores["actual"][key] - a3s["scores"]["actual"][key])
                                          for key in ("psnr", "psnr_gtmean")))
    checks["m_vs_csv"] = float(abs(m_anchor - float(np.mean(csv_means))))

    # --- the enhancers: unanchored (raw, O-R2) and anchored (raw, all four classes)
    gain, clipped, mean_T, shapes_ok, anchor_gap, raw_gap = {}, {}, {}, True, {}, {}
    keep = {}
    for e in ENH:
        T8 = [load_aligned(d["parser"], i, f"Low_light_enhance/{e}") for i in idx]
        shapes_ok &= all(T8[k].shape == lv[k].shape for k in range(N))
        if not all(T8[k].shape == lv[k].shape for k in range(N)):
            raise SystemExit(f"[enhancer_fit] {sc} {e}: an aligned image's shape differs from the input's")
        counts = np.sum([np.bincount(t.ravel(), minlength=256) for t in T8], axis=0).astype(np.float64)
        gain[e] = solve_gain(counts, m_anchor)
        clipped[e] = clip_share(counts, gain[e])
        lut = anchor_lut(gain[e])
        T = [t.astype(np.float64) / 255.0 for t in T8]
        Ta = [lut[t] for t in T8]
        mean_T[e] = float(np.mean([t.mean() for t in T]))
        anchor_gap[e] = float(abs(np.mean([t.mean() for t in Ta]) - m_anchor))
        # unanchored
        put(f"{e}:u:raw", [add(f"{e}:u:raw", k, T[k]) for k in range(N)])
        raw_gap[e] = float(max(abs(scores[f"{e}:u:raw"][key] - a3s["enhancers"][e][key])
                               for key in ("psnr", "psnr_gtmean")))
        st = level_stats(lv, [torch.from_numpy(t)[None] for t in T], zeros)
        mu_, fits[f"{e}:u"] = fit_target(st, knots, d["s0"], N, a, full=False)
        fitted(f"{e}:u", mu_)
        del st
        # anchored
        put(f"{e}:a:raw", [add(f"{e}:a:raw", k, Ta[k]) for k in range(N)])
        st = level_stats(lv, [torch.from_numpy(t)[None] for t in Ta], zeros)
        ma, fits[f"{e}:a"] = fit_target(st, knots, d["s0"], N, a)
        fitted(f"{e}:a", ma)
        del st
        if e == PRIMARY:
            keep = {"T8": T8, "lut": lut, "fit": ma["O-R2"], "fitrgb": ma["O-RGB"]}
        print(f"[enhancer_fit] {sc} {SHORT[e]}: gain {gain[e]:.3f}, clipped {clipped[e]:.4f}; bm raw "
              f"{scores[f'{e}:a:raw']['psnr_gtmean']:.2f}, "
              + ", ".join(f"{c} {scores[f'{e}:a:{c}']['psnr_gtmean']:.2f}" for c in FULL), flush=True)
    checks["shapes_ok"] = bool(shapes_ok)
    checks["anchor_max_gap"] = float(max(anchor_gap.values()))
    checks["raw_vs_a3_max_gap_db"] = float(max(raw_gap.values()))

    # --- fit checks
    tgt_full = ["GT"] + [f"{e}:a" for e in ENH]
    checks["wb_le_r2"] = {t: bool(fits[t]["O-WB"]["mse"] <= fits[t]["O-R2"]["mse"] * (1 + 1e-12)) for t in tgt_full}
    checks["rgb_le_r2"] = {t: bool(fits[t]["O-RGB"]["mse"] <= fits[t]["O-R2"]["mse"] * (1 + 1e-12)) for t in tgt_full}
    checks["converged"] = {f"{t}:{c}": bool(abs(f["conv_rel_change_last10pct"]) < CONV_TOL)
                           for t, fs in fits.items() for c, f in fs.items()}
    drift = {t: fits[t]["O-R2"]["mse"] / fits[t]["O-view"]["mse"] for t in tgt_full}

    # --- E10's targets (anchored Zero-DCE, and the r2idfix control), written and re-read
    trip = {}
    if tdir is not None:
        sdir = tdir / sc
        sdir.mkdir(parents=True, exist_ok=False)
        tables = {"fit": table_of(keep["fit"]), "fitrgb": table_of(keep["fitrgb"]),
                  **{f"r2idfix_seed{s}": table_of(r2id[s]) for s in SEEDS}}
        ref_models = {"fit": keep["fit"], "fitrgb": keep["fitrgb"], **{f"r2idfix_seed{s}": r2id[s] for s in SEEDS}}
        files = {}
        for kind, tab in tables.items():
            np.save(sdir / f"{kind}.npy", tab)
            files[kind] = sdir / f"{kind}.npy"
        lut32 = keep["lut"].astype(np.float32)
        np.savez_compressed(sdir / "raw.npz", lut=lut32, names=np.array(names),
                            **{f"view_{k:03d}": keep["T8"][k] for k in range(N)})
        files["raw"] = sdir / "raw.npz"
        # round trip: re-read from disk, apply the lookup E10 uses, score; compare with the in-memory pseudo-targets
        for kind in tables:
            tab = np.load(files[kind])
            trip[kind] = float(max(max(abs(x - y) for x, y in zip(score(apply_table(tab, k, lv[k]), gt[k]),
                                                                   score(ref_models[kind].pseudo(k, lv[k]), gt[k])))
                                   for k in range(N)))
        z = np.load(files["raw"])
        trip["raw"] = float(max(max(abs(x - y) for x, y in zip(score(z["lut"][z[f"view_{k:03d}"]].astype(np.float64), gt[k]),
                                                               score(keep["lut"][keep["T8"][k]], gt[k])))
                                for k in range(N)))
        assert list(z["names"]) == names
        # the r2idfix tables must also reproduce their run's re-score
        for s in SEEDS:
            ref = {r["view"]: r for r in read_csv(RUNG2 / f"{sc}_rung2id_seed{s}" / "rescore" / "pseudo_targets.csv")}
            tab = np.load(files[f"r2idfix_seed{s}"])
            trip[f"r2idfix_seed{s}_vs_rescore"] = float(max(
                max(abs(sv - float(ref[names[k]][col])) for sv, col in
                    zip(score(apply_table(tab, k, lv[k]), gt[k]), ("pseudo_psnr", "pseudo_psnr_gtmean")))
                for k in range(N)))
        extra["targets"] = {
            "views": names, "shape": list(lv[0].shape), "m": m_anchor, "anchor": "T_a = min(1, gain * T)",
            "gain": gain[PRIMARY], "clipped_share": clipped[PRIMARY],
            "kinds": {kind: {"file": f"{sc}/{p.name}", "sha256": sha256(p),
                             "class": {"fit": "O-R2", "fitrgb": "O-RGB", "raw": "anchored raw"}.get(kind, "rung2id O-R2"),
                             **({"fit_mse_to_Ta": fits[f"{PRIMARY}:a"][{"fit": "O-R2", "fitrgb": "O-RGB"}[kind]]["mse"]}
                                if kind in ("fit", "fitrgb") else {})}
                      for kind, p in files.items()},
            "source_sha256": {n: sha256(p) for n, p in zip(names, [
                next(q for q in (Path(d["parser"].image_paths[i]).parent.parent / "Low_light_enhance" / PRIMARY).iterdir()
                     if q.stem == Path(d["parser"].image_paths[i]).stem) for i in idx])}}
    checks["roundtrip_max_gap_db"] = float(max(trip.values())) if trip else None

    print(f"[enhancer_fit] {sc}: {N} views, {time.time() - t0:.0f} s; m {m_anchor:.4f}; actual "
          f"{scores['actual']['psnr_gtmean']:.2f}; GT O-R2 {scores['GT:O-R2']['psnr_gtmean']:.2f}", flush=True)
    return {"scene": sc, "views": N, "seconds": round(time.time() - t0, 1), "scores": scores, "fits": fits,
            "checks": checks, "m": m_anchor, "m_by_seed": means, "m_csv": csv_means, "gain": gain, "clipped": clipped,
            "mean_T": mean_T,
            "anchor_gap": anchor_gap, "drift": drift, "roundtrip": trip, "extra": extra, "per_view": per_view}


# ------------------------------------------------------------------ readings
def pooled(res: dict, scenes: list, fn) -> dict:
    g = {sc: fn(res[sc]) for sc in scenes}
    out = dict(g)
    out["pooled"] = float(np.mean([g[sc] for sc in scenes]))
    ns = [sc for sc in scenes if sc != "shrub"]
    out["pooled_no_shrub"] = float(np.mean([g[sc] for sc in ns])) if ns else float("nan")
    return out


def word(x: float) -> str:
    return "beats" if x >= D_THRESH else "worse" if x <= -D_THRESH else "level"


def scene_ok(r: dict, e: str = PRIMARY) -> dict:
    """Per-scene check groups (plan section 2). The convergence and nesting groups are those of enhancer e's fits, so
    a check touches only the readings that use it; "all" is every check of the scene (the gate needs it)."""
    c = r["checks"]
    conv = c["converged"]
    cv = lambda key: conv.get(key, True)  # noqa: E731
    t = f"{e}:a"
    return {
        "import": c["gt_import_max_gap_db"] <= TOL_DB and c["raw_vs_a3_max_gap_db"] <= TOL_DB,
        "actual": c["actual_max_gap_db"] <= TOL_DB and c["actual_vs_a3_db"] <= TOL_DB and c["m_vs_csv"] <= M_TOL,
        "anchor": c["shapes_ok"] and c["anchor_max_gap"] <= M_TOL,
        "conv_r2": cv(f"{t}:O-R2") and cv(f"{e}:u:O-R2"),
        "conv_view": cv(f"{t}:O-view"),
        "conv_colour": cv(f"{t}:O-WB") and cv(f"{t}:O-RGB"),
        "nested": c["wb_le_r2"][t] and c["rgb_le_r2"][t],
        "targets": c["roundtrip_max_gap_db"] is None or c["roundtrip_max_gap_db"] <= TOL_DB,
        "all": all(conv.values()) and all(c["wb_le_r2"].values()) and all(c["rgb_le_r2"].values()),
    }


def testable_for(res: dict, scenes: list, e: str, ob_unchanged: bool) -> dict:
    ok = {sc: scene_ok(res[sc], e) for sc in scenes}
    allok = lambda key: all(ok[sc][key] for sc in scenes)  # noqa: E731
    base = allok("import") and allok("actual") and allok("anchor") and allok("conv_r2") and ob_unchanged
    colour = base and allok("conv_colour") and allok("nested")
    return {"Q1": base, "Q2a": base, "Q2b": base and allok("conv_view"), "Q3": colour, "Q4": colour}


def readings(res: dict, scenes: list, ob_unchanged: bool) -> dict:
    B = lambda src: pooled(res, scenes, lambda r: r["scores"][src]["psnr_gtmean"])  # noqa: E731
    testable = testable_for(res, scenes, PRIMARY, ob_unchanged)
    all_checks = ob_unchanged and all(all(scene_ok(res[sc]).values()) for sc in scenes)
    full = all(sc in scenes for sc in DECISION) and "shrub" in scenes
    out = {"checks_ok": all_checks, "testable": testable, "by_enhancer": {}}
    act = B("actual")
    for e in ENH:
        testable = testable_for(res, scenes, e, ob_unchanged)
        p = lambda c: B(f"{e}:a:{c}")  # noqa: E731
        r2, view, wb, rgb, raw = p("O-R2"), p("O-view"), p("O-WB"), p("O-RGB"), B(f"{e}:a:raw")
        gaps = {"Q1": {g: r2[g] - act[g] for g in r2}, "Q2a": {g: r2[g] - raw[g] for g in r2},
                "Q2b": {g: r2[g] - view[g] for g in r2}, "Q3": {g: rgb[g] - r2[g] for g in r2},
                "WB": {g: wb[g] - r2[g] for g in r2}}
        words = {q: word(gaps[q]["pooled"]) for q in ("Q1", "Q2a", "Q2b")}
        words_ns = {q: word(gaps[q]["pooled_no_shrub"]) for q in ("Q1", "Q2a", "Q2b")}
        q3 = ("carries" if gaps["Q3"]["chair"] >= D_THRESH else "does not") if "chair" in scenes else "n/a"
        q4 = {sc: (gaps["WB"][sc] / gaps["Q3"][sc] if gaps["Q3"][sc] >= Q4_MIN else None)
              for sc in ("chair", "buu") if sc in scenes}
        verdict = {}
        for q, w in list(words.items()) + [("Q3", q3)]:
            verdict[q] = (w if testable[q] else "not testable") if full else "n/a (needs all five scenes)"
        out["by_enhancer"][e] = {"gaps": gaps, "words": words, "words_no_shrub": words_ns, "Q3": q3, "Q4": q4,
                                 "verdict": verdict, "testable": testable}
    z = out["by_enhancer"][PRIMARY]["verdict"]
    gate_open = full and all_checks and z["Q1"] == "beats"
    out["gate"] = {"open": gate_open,
                   "arms": (["enhraw", "enhfit", "r2idfix"] + (["enhfitrgb"] if z["Q3"] == "carries" else []))
                   if gate_open else []}
    out["Q5"] = {g: B("actual+grayworld")[g] - act[g] for g in act}
    return out


# ------------------------------------------------------------------ figure
def figure(res: dict, scenes: list, out: Path):
    """Dot plot, one axis (bm PSNR), scenes plus pooled on x; the tables are the table view."""
    figs = out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    groups = list(scenes) + ["pooled"]
    xs = np.arange(len(groups))
    B = lambda src: pooled(res, scenes, lambda r: r["scores"][src]["psnr_gtmean"])  # noqa: E731
    fig, axes = plt.subplots(2, 1, figsize=(9.5, 8.4), sharex=True)
    z = PRIMARY
    top = [("actual (rung2id)", "actual", INK, "o", True), ("raw, anchored", f"{z}:a:raw", SERIES[4], "X", True),
           ("O-R2", f"{z}:a:O-R2", SERIES[0], "o", True), ("O-view", f"{z}:a:O-view", SERIES[1], "s", True),
           ("O-WB", f"{z}:a:O-WB", SERIES[3], "v", True), ("O-RGB", f"{z}:a:O-RGB", SERIES[2], "D", True),
           ("O-R2 fitted to the GT (oracle)", "GT:O-R2", MUTED, "o", False)]
    bot = [("actual (rung2id)", "actual", INK, "o", True)] + \
          [(f"O-R2, {SHORT[e]} anchored", f"{e}:a:O-R2", SERIES[j], m, True)
           for j, (e, m) in enumerate(zip(ENH, ["o", "s", "D"]))] + \
          [("O-R2 fitted to the GT (oracle)", "GT:O-R2", MUTED, "o", False)]
    for ax, series, title in ((axes[0], top, "Zero-DCE (anchored) as the target, by curve-model class"),
                              (axes[1], bot, "One shared curve + exposure (O-R2) fitted to each anchored enhancer")):
        for i, (lab, key, col, mk, filled) in enumerate(series):
            off = (i - (len(series) - 1) / 2) * 0.1
            vals = B(key)
            ax.plot(xs + off, [vals[g] for g in groups], ls="none", marker=mk, ms=8,
                    color=col if filled else SURFACE, markeredgecolor=SURFACE if filled else col,
                    markeredgewidth=1.0 if filled else 1.6, label=lab)
        ax.set_ylabel("pseudo-target bm PSNR (dB)")
        ax.set_title(title, loc="left")
        ax.legend(loc="upper center", ncol=4, bbox_to_anchor=(0.5, -0.06), frameon=False)
    axes[1].set_xticks(xs)
    axes[1].set_xticklabels(groups)
    fig.subplots_adjust(hspace=0.6)
    savefig(fig, "enhfit_bm_psnr", figs)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", nargs="+", default=SCENES, choices=SCENES)
    ap.add_argument("--out", type=Path, default=ENHFIT / "summary")
    ap.add_argument("--adam_steps", type=int, default=3000)
    ap.add_argument("--lbfgs_rounds", type=int, default=150)
    ap.add_argument("--threads", type=int, default=4, help="CPU threads (as A3; a GPU batch may be running)")
    a = ap.parse_args()
    out = guard(a.out)
    if out.exists():
        raise SystemExit(f"[enhancer_fit] {out} exists: write to a new folder")
    tdir = targets_dir(out)
    ob_sha_start = sha256(EXAMPLES / "oracle_budget.py")
    if not ob_sha_start.startswith(OB_SHA16):
        raise SystemExit(f"[enhancer_fit] oracle_budget.py changed since A3 (sha256 {ob_sha_start[:16]})")
    torch.set_num_threads(a.threads)
    t0 = time.time()
    scenes = [s for s in SCENES if s in a.scenes]
    a3 = json.loads(A3_NUMBERS.read_text())
    write_dir = None if tdir is None else (tdir if out.name.startswith("smoke") else tdir.with_name(tdir.name + ".partial"))
    res = {sc: scene_a4(sc, a, a3, write_dir) for sc in scenes}
    ob_unchanged = sha256(EXAMPLES / "oracle_budget.py") == ob_sha_start
    R = readings(res, scenes, ob_unchanged)

    # E10's targets: the manifest, then (full run) the .partial folder becomes targets/
    me_sha = sha256(Path(__file__))
    manifest = {"date": time.strftime("%Y-%m-%d %H:%M"), "enhancer": PRIMARY, "anchored": True,
                "lookup": "pseudo[..., c] = table[k, c, round(255 * x[..., c])] for the .npy tables (k = trainset index);"
                          " raw: T_a = lut[raw view_k] from raw.npz",
                "enhancer_fit.py_sha256": me_sha, "oracle_budget.py_sha256": ob_sha_start,
                "checks_ok": R["checks_ok"], "scenes": {sc: res[sc]["extra"]["targets"] for sc in scenes}}
    (write_dir / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    if not out.name.startswith("smoke"):
        write_dir.rename(tdir)

    # tables (a smoke's out/ already holds its targets/; a fresh out/ was required at the start)
    out.mkdir(parents=True, exist_ok=True)
    groups = list(scenes) + ["pooled", "pooled_no_shrub"]
    f2 = lambda x: f"{x:.2f}"  # noqa: E731
    sg = lambda x: f"{x:+.2f}"  # noqa: E731
    P = lambda src, key="psnr_gtmean": pooled(res, scenes, lambda r: r["scores"][src][key])  # noqa: E731
    act_sd = {sc: np.std(res[sc]["scores"]["actual"]["psnr_gtmean_by_seed"], ddof=1) for sc in scenes}

    def class_table(e, key):
        cols = [("raw T_a", f"{e}:a:raw")] + [(c, f"{e}:a:{c}") for c in FULL] + \
               [("raw T (unanchored)", f"{e}:u:raw"), ("O-R2(T) (unanchored)", f"{e}:u:O-R2"), ("actual", "actual"),
                ("O-R2(GT)", "GT:O-R2")]
        vals = {lab: P(src, key) for lab, src in cols}
        return [{"scene": g, **{lab: f2(vals[lab][g]) for lab, _ in cols}} for g in groups]

    def gap_rows(e):
        gp = R["by_enhancer"][e]["gaps"]
        return [{"scene": g, "Q1 O-R2 − actual": sg(gp["Q1"][g]), "Q2a O-R2 − raw T_a": sg(gp["Q2a"][g]),
                 "Q2b O-R2 − O-view": sg(gp["Q2b"][g]), "Q3 O-RGB − O-R2": sg(gp["Q3"][g]),
                 "O-WB − O-R2": sg(gp["WB"][g]),
                 "anchored − unanchored, O-R2": sg(P(f"{e}:a:O-R2")[g] - P(f"{e}:u:O-R2")[g]),
                 "anchored − unanchored, raw": sg(P(f"{e}:a:raw")[g] - P(f"{e}:u:raw")[g])} for g in groups]

    t_anchor = [{"scene": sc, "m": f"{res[sc]['m']:.4f}", "m by seed": " / ".join(f"{x:.4f}" for x in res[sc]["m_by_seed"]),
                 **{f"mean T, {SHORT[e]}": f"{res[sc]['mean_T'][e]:.3f}" for e in ENH},
                 **{f"gain a, {SHORT[e]}": f"{res[sc]['gain'][e]:.3f}" for e in ENH},
                 **{f"clipped, {SHORT[e]}": f"{res[sc]['clipped'][e]:.4f}" for e in ENH}} for sc in scenes]
    t_drift = [{"scene": sc, "D(GT)": f"{res[sc]['drift']['GT']:.3f}",
                **{f"D({SHORT[e]}, anchored)": f"{res[sc]['drift'][f'{e}:a']:.3f}" for e in ENH}} for sc in scenes]
    t_gw = [{"scene": g, "actual": f2(P("actual")[g]), "actual + gray-world": f2(P("actual+grayworld")[g]),
             "Q5 difference": sg(R["Q5"][g])} for g in groups]
    t_wb = [{"scene": sc, **{f"w ({t})": " / ".join(f"{x:+.3f}" for x in res[sc]["fits"][t]["O-WB"]["w"])
                             for t in ["GT"] + [f"{e}:a" for e in ENH]}} for sc in scenes]
    t_fit = [{"scene": sc, "target": t, "class": c, "params": res[sc]["fits"][t][c]["n_params"],
              "fit MSE": f"{res[sc]['fits'][t][c]['mse']:.6f}", "start (chosen)": res[sc]["fits"][t][c]["start"],
              "MSE by start": "; ".join(f"{n} {v:.6f}" for n, v in res[sc]["fits"][t][c]["mse_by_start"].items()),
              "L-BFGS gain (rel.)": f"{res[sc]['fits'][t][c]['lbfgs_rel_gain']:.1e}"
                                    + (" (reverted)" if res[sc]["fits"][t][c]["lbfgs_reverted"] else ""),
              "last-10% change (rel.)": f"{res[sc]['fits'][t][c]['conv_rel_change_last10pct']:.1e}"}
             for sc in scenes for t in res[sc]["fits"] for c in res[sc]["fits"][t]]
    t_chk = [{"scene": sc,
              "GT fits vs A3, max Δ dB": f"{res[sc]['checks']['gt_import_max_gap_db']:.4f}",
              "raw T vs A3, max Δ dB": f"{res[sc]['checks']['raw_vs_a3_max_gap_db']:.4f}",
              "actual vs its rescore, max Δ dB": f"{res[sc]['checks']['actual_max_gap_db']:.4f}",
              "actual vs A3, Δ dB": f"{res[sc]['checks']['actual_vs_a3_db']:.4f}",
              "m vs CSV mean_pseudo": f"{res[sc]['checks']['m_vs_csv']:.1e}",
              "shapes": str(res[sc]["checks"]["shapes_ok"]),
              "anchor max |mean(T_a) − m|": f"{res[sc]['checks']['anchor_max_gap']:.1e}",
              "O-WB, O-RGB ≤ O-R2 (all targets)": str(all(res[sc]["checks"]["wb_le_r2"].values())
                                                       and all(res[sc]["checks"]["rgb_le_r2"].values())),
              "converged (all fits)": str(all(res[sc]["checks"]["converged"].values())),
              "extra L-BFGS passes": str(sum(f.get("extra_lbfgs_passes", 0) for fs in res[sc]["fits"].values()
                                             for f in fs.values())),
              "targets round trip, max Δ dB": ("n/a" if res[sc]["checks"]["roundtrip_max_gap_db"] is None
                                               else f"{res[sc]['checks']['roundtrip_max_gap_db']:.4f}")}
             for sc in scenes]

    full = all(sc in scenes for sc in DECISION) and "shrub" in scenes
    z = R["by_enhancer"][PRIMARY]
    dec_lines = [f"- **Built-in checks** (plan section 2): {'all pass' if R['checks_ok'] else '**a check FAILS** (see the table)'}"
                 f"; `oracle_budget.py` {'unchanged' if ob_unchanged else '**CHANGED**'}."]
    for q, label in (("Q1", "O-R2(T_a) − actual"), ("Q2a", "O-R2(T_a) − raw T_a"), ("Q2b", "O-R2(T_a) − O-view(T_a)")):
        g = z["gaps"][q]
        dec_lines.append(f"- **{q}** ({label}, pooled; ±{D_THRESH} dB): {sg(g['pooled'])}, without shrub "
                         f"{sg(g['pooled_no_shrub'])}" + ("" if z["words"][q] == z["words_no_shrub"][q]
                                                          else f" (**{z['words_no_shrub'][q]} without shrub**)")
                         + f" -> **{z['verdict'][q]}**.")
    if "chair" in scenes:
        dec_lines.append(f"- **Q3** (O-RGB(T_a) − O-R2(T_a) ≥ +{D_THRESH} dB in chair): chair {sg(z['gaps']['Q3']['chair'])}"
                         f" -> **{z['verdict']['Q3']}**.")
    dec_lines.append("- **Q4** (white-balance share, reported): " + ", ".join(
        f"{sc} {'n/a' if v is None else f'{v:.2f}'}" for sc, v in z["Q4"].items()) + ".")
    dec_lines.append("- **Q5** (gray-world on rung2id, reported): " + ", ".join(f"{sc} {sg(R['Q5'][sc])}" for sc in scenes)
                     + f"; pooled {sg(R['Q5']['pooled'])}.")
    gate = R["gate"]
    dec_lines.append(f"- **Gate for E10** (plan section 3): " + (
        f"**open**: {', '.join(gate['arms'])}." if gate["open"] else
        ("**closed**: no E10 run." if full else "n/a (needs all five scenes).")))
    for e in ENH[1:]:
        w = R["by_enhancer"][e]
        untestable = [q for q, v in w["testable"].items() if not v]
        dec_lines.append(f"- {SHORT[e]} (reported the same way{'; not testable: ' + ', '.join(untestable) if untestable else ''}): "
                         f"Q1 {sg(w['gaps']['Q1']['pooled'])} ({w['words']['Q1']}), "
                         f"Q2a {sg(w['gaps']['Q2a']['pooled'])} ({w['words']['Q2a']}), Q2b {sg(w['gaps']['Q2b']['pooled'])} "
                         f"({w['words']['Q2b']}), Q3 chair {sg(w['gaps']['Q3'].get('chair', float('nan')))} ({w['Q3']}).")
    dec_lines.append("- **Nothing is decided by these** (plan): exploratory evidence for future work; H1–H4 keep their verdicts.")

    meta = {"date": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0), "torch": torch.__version__,
            "args": {k: str(v) for k, v in vars(a).items()}, "scenes": scenes,
            "enhancer_fit.py_sha256_16": me_sha[:16], "oracle_budget.py_sha256_16": ob_sha_start[:16],
            "oracle_budget_unchanged": ob_unchanged, "targets": None if tdir is None else str(tdir)}
    md = ["# A4: 2D-enhancer targets fitted through the shared curve (LOM training views)\n",
          f"Readings and guesses logged 2026-12-06 (\"A4/E10 step 0 and predictions\"), before any A4 code or run; "
          f"threshold {D_THRESH} dB bm PSNR; decision scenes {', '.join(DECISION)}; shrub reported only. Targets: LOM's "
          f"enhancer outputs anchored to rung2id's brightness (T_a = min(1, a T), mean = m; no GT; made linear after the "
          f"buu smoke, log \"A4: anchor made linear\"). Every number is *measured*. "
          f"Fits: exact least squares over all full-resolution training pixels (level statistics), deterministic. "
          f"Generated {meta['date']} in {meta['seconds']} s by `enhancer_fit.py` ({me_sha[:16]}).\n",
          "## Readings\n", "\n".join(dec_lines), ""]
    tables = {f"bm PSNR, {SHORT[e]} as the target (mean over training views; actual = rung2id, seeds 0–2)": class_table(e, "psnr_gtmean")
              for e in ENH}
    tables.update({f"Raw PSNR, {SHORT[e]} as the target": class_table(e, "psnr") for e in ENH})
    tables.update({f"Gaps, {SHORT[e]} (dB bm PSNR)": gap_rows(e) for e in ENH})
    tables.update({
        "GT as the target (A3's import-path check; O-WB on the GT is new), bm PSNR":
            [{"scene": g, **{c: f2(P(f"GT:{c}")[g]) for c in FULL}, "actual": f2(P("actual")[g])
              + (f" ± {act_sd[g]:.3f}" if g in act_sd else "")} for g in groups],
        "Anchor: m (rung2id's pseudo-target mean), the enhancers' means, the gain a and the clipped share": t_anchor,
        "Drift index D = fit MSE of O-R2 / fit MSE of O-view (1 = no per-view variation beyond one curve + exposure)": t_drift,
        "Q5: gray-world on rung2id's pseudo-targets (bm PSNR)": t_gw,
        "O-WB's channel offsets w (R / G / B, stops; sum 0)": t_wb,
        "Fits: parameters, training MSE (to the target), start kept, convergence": t_fit,
        "Built-in checks (plan section 2)": t_chk})
    for title, rows in tables.items():
        md += [f"\n## {title}\n", md_table(rows)]
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    per_view = [r for sc in scenes for r in res[sc]["per_view"]]
    with open(out / "per_view.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_view[0]))
        w.writeheader()
        w.writerows(per_view)
    numbers = {"meta": meta, "decisions": dec_lines, "readings": R,
               "bm": {src: P(src) for src in res[scenes[0]]["scores"]},
               "raw": {src: P(src, "psnr") for src in res[scenes[0]]["scores"]},
               "scenes": {sc: {k: v for k, v in res[sc].items() if k != "per_view"} for sc in scenes}}
    (out / "numbers.json").write_text(json.dumps(numbers, indent=1, default=float), encoding="utf-8")
    figure(res, scenes, out)
    print("\n".join(dec_lines))
    print(f"[enhancer_fit] wrote {out}{'' if tdir is None else f' and {tdir}'} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
