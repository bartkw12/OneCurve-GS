"""M5 paired comparisons (Implementation_guides/M5_plan.md step 3; readings pre-registered in docs/RESEARCH_LOG.md,
2026-11-24, and M5_plan.md 3.1-3.6). CPU only. Reads finished, re-scored runs; writes one summary folder per job.

Modes (pair by seed; noise = sqrt(mean of the arms' seed variances); real above 2x; pooled = mean over the five
scenes per seed, checked against pooled without shrub; shrub never decides):
    h3       E2 (H3, restated): rung2att - rung2 on LOM (results/rung2) and the varying set (results/vexp, shared
             column), help and harm signals of M5 3.3, leak, pooled s_k slope, s drift   -> results/rung2/summary_h3/
    noprior  E4: rung2noprior - rung2 on LOM, every metric plus F at grid levels 1-4    -> results/rung2/summary_noprior/
    h1       the H1 rule (plan 6.5) for A - B on LOM data, official alongside; arms may span roots by seed; checks every
             run's exp_name. E3: rung2id - detach in results/h1b (seeds 3-5); E6: rung2 - detach in results/overexp
             (--exp_name over_exp), with --extra rung2id                                   -> --out
    init     E1 H2b(a): the init x dark-branch 2x2 on the varying set (rung2, rung2exp, rung2id, rung2idexp), noise over
             the four cells (rung05_analyze.effects)                                       -> results/rung2/summary_h2b/
    lum      E5 (E5_luminance_plan.md; readings in the log, 2026-11-25): rung2idlum - rung2id on LOM (results/rung2),
             the varying set (results/vexp) and over_exp (results/overexp, exploratory), detach alongside; the built-in
             F/s/gamma identity check; the clipped share from each run's final F and s and its training photos (CPU)
                                                                                           -> results/rung2/summary_e5/
    rung3    M6 (M6_rung3_plan.md section 4; readings logged 2026-11-26): rung3 - rung2id on LOM (results/rung3 against
             results/rung2), the varying set (results/vexp) and over_exp (results/overexp, exploratory), detach alongside;
             H4's help and harm signals, bike's hue, the 4.3 mechanism check against the preview's predictions (refused
             unless results/rung3/preview/numbers.json has the sha256 logged before the batch), mechanism, zone curves,
             curve losses, figures                                                         -> results/rung3/summary/
    rung3b   M6b (M6b_rung3b_plan.md section 4; readings logged 2026-12-02, "M6b step 1"): the 2x2 {tied, free curves}
             x {zone, anchored targets} = rung2id, rung3, rung3bt, rung3b on LOM (results/rung3b, rung3, rung2) and the
             varying set (results/vexp), over_exp exploratory (rung3b, rung3, rung2id; results/overexp), detach
             alongside. H4b on L_a = rung3b - rung3bt with M6's help and harm signals; H4c on R' = 1 - L_a / L_z and
             the interaction (four-arm noise); bike's hue and the 4.4 check on L_a (refused unless
             results/rung3b/preview/numbers.json has the sha256 logged before the batch); L_z checked against M6's
             summary; curves, beta, split, contrast, curve losses, figures                  -> results/rung3b/summary/
    dose     E9 (E7_E8_V1_plan.md 5.4; readings logged 2026-12-03, "E7/E8/E9/V1 step 1"): detach, rung2 and rung2id on
             LOM (results/rung0, rung2), ±1 (results/vexp) and ±2 stops (results/vexp2). Primary: I = (rung2 −
             detach)@±2 − (rung2 − detach)@±1, pooled bm PSNR, four-arm noise (grows / shrinks / no change); H2's rule
             at ±2; s_k against the ±2 gains, leak, dark fit; rung2id and the three-point curve reported; the ±1
             effects checked against M3's and M5's R4_factorial.csv; figures              -> results/vexp2/summary/

Every run must exist, have an ok row in its root's runs.csv, be re-scored against results/rung0/<scene>_baseline_seed0,
and match its variant's flags, data set, exp_name, seed and step count; otherwise the script stops before any table.
--selftest reads the arm under test from its reference arm's runs (h1: A from B), so every effect must be exactly 0;
it writes to the git-ignored results/rung2/smoke_m5/. The output guard refuses every finished folder (CLAUDE.md rule 6,
listed in protected.py). Since 2026-11-26 that includes M5's and E5's summaries, so every command below that would
rewrite one of them now refuses (their outputs are finished); --selftest still runs.

Run from Luminance-GS/examples:
    python rung2_ablation.py --mode h3
    python rung2_ablation.py --mode noprior
    python rung2_ablation.py --mode init
    python rung2_ablation.py --mode h1 --a rung2id --a_roots ../results/h1b --b detach --b_roots ../results/h1b
        --seeds 3 4 5 --out ../results/h1b/summary                                         (E3, H1b)
    python rung2_ablation.py --mode h1 --a rung2 --a_roots ../results/overexp --b detach --b_roots ../results/overexp
        --official_roots ../results/overexp --exp_name over_exp --extra rung2id --out ../results/overexp/summary   (E6)
    python rung2_ablation.py --mode lum                                                    (E5)
    python rung2_ablation.py --mode h1 --a rung2idlum --a_roots ../results/rung2 --b detach --b_roots ../results/rung0
        --official_roots ../results/rung0 --out ../results/rung2/summary_e5_h1             (E5, exploratory H1 rule)
    python rung2_ablation.py --mode rung3                                                  (M6)
    python rung2_ablation.py --mode h1 --a rung3 --a_roots ../results/rung3 ../results/rung2 --b detach --b_roots
        ../results/rung0 --official_roots ../results/rung0 --extra rung2id --title "M6, exploratory"
        --out ../results/rung3/summary_h1                                                  (M6, exploratory H1 rule)
    python rung2_ablation.py --mode rung3b                                                 (M6b)
    python rung2_ablation.py --mode h1 --a rung3b --a_roots ../results/rung3b ../results/rung2 --b detach --b_roots
        ../results/rung0 --official_roots ../results/rung0 --extra rung2id --title "M6b, exploratory"
        --out ../results/rung3b/summary_h1                                                 (M6b, exploratory H1 rule)
    python rung2_ablation.py --mode h1 --a rung3b --a_roots ../results/overexp --b detach --b_roots ../results/overexp
        --official_roots ../results/overexp --exp_name over_exp --extra rung2id --title "M6b, exploratory"
        --out ../results/overexp/summary_m6b                                               (M6b, over_exp)
    python rung2_ablation.py --mode <mode> --selftest [...]
    (--mode rung3b --selftest reads rung3b and rung3bt from rung2id's runs: L_a, A, rung3b - rung2id = 0, R' = 1)
    python rung2_ablation.py --mode dose                                                   (E9)
    (--mode dose --selftest reads the ±2 arms from the ±1 runs, with the ±1 gains: I and every ±2 - ±1 value = 0)
"""

import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from build_vexp import slope_r  # noqa: E402,F401
from rung0_analyze import SCENES, TIMING_EXCLUDE, md_table, run_name  # noqa: E402
from protected import refuse_finished  # noqa: E402
from paths import sha256_matches  # noqa: E402  (M7 7b)
from rung2_analyze import (CFG_DEFAULTS, DATASET, EXPECTED, H1_SCENES, LOM_DATA, ND, NAME, REAL,  # noqa: E402
                           REF_SEED, REF_VARIANT, RESULTS, RUNG0, RUNG2, RUNG2_FLAGS, VAL, VEXP, VEXP_DATA,
                           dark_fit, fnum, leak_stats, load_run, stat)
from vexp_analyze import as_path, fx, last_ok_minutes, paired, recovery_stats, rmse_c  # noqa: E402

H1B, OVEREXP, RUNG3, RUNG3B = RESULTS / "h1b", RESULTS / "overexp", RESULTS / "rung3", RESULTS / "rung3b"
SMOKE = RUNG2 / "smoke_m5"
STEPS = 10_000
# M6b: rung3 must have M6's zone targets and free curves (cfg.json files before M6b have no keys: zone, free)
_RUNG3 = {**EXPECTED["rung2id"], "rung2_color": "rgb", "rung3_zones": 2, "rung3_blur": 16, "rung3_target": "zone",
          "rung3_curves": "free"}
EXPECTED_ALL = {**EXPECTED,
                "rung2att": {"detach_pseudo_target": False, "dark_branch": "shared", **RUNG2_FLAGS, "rung2_attach": "s"},
                "rung2noprior": {"detach_pseudo_target": False, "dark_branch": "shared", **RUNG2_FLAGS,
                                 "rung2_prior": "none"},
                # E5: the colour mode is checked for the identity pair (cfg.json files before E5 have no key: rgb)
                # M6: rung2id must have one zone, so a Rung 3 run cannot pass as the base (cfg.json files before M6 have
                # no key: 1)
                "rung2id": {**EXPECTED["rung2id"], "rung2_color": "rgb", "rung3_zones": 1},
                "rung2idlum": {**EXPECTED["rung2id"], "rung2_color": "luminance"},
                "rung3": _RUNG3,
                # M6b (M6b_rung3b_plan.md 2.6): anchored targets, free curves; and its tied control
                "rung3b": {**_RUNG3, "rung3_target": "anchored"},
                "rung3bt": {**_RUNG3, "rung3_target": "anchored", "rung3_curves": "tied"},
                # E7 (E7_E8_V1_plan.md section 4): the fixed half-blend of the two colour modes
                "rung2idmix": {**EXPECTED["rung2id"], "rung2_color": "mix", "rung3_zones": 1}}
CFG_DEFAULTS_ALL = {**CFG_DEFAULTS, "rung2_color": "rgb", "rung3_zones": 1, "rung3_blur": 16, "rung3_target": "zone",
                    "rung3_curves": "free"}
NAME = {**NAME, "clip_share": "clipped share", "rel_l1_pseudo": "pseudo inconsistency (rel. L1)"}
ND = {**ND, "clip_share": 4, "rel_l1_pseudo": 4}
M5_TIMING_EXCLUDE = {("vexp", "chair_rung2id_seed2")}  # the PC slept during it (log, 2026-11-25)
EXTRA = ["hue_err_sat_deg", "ang_err_deg", "sat_ratio", "pseudo_bm", "dark_fit", "num_GS", "params", "minutes"]
WORSE = {"psnr_gtmean": -1, "ssim": -1, "lpips": +1}  # the H1 rule's worse side per metric (plan 6.5)
LEAK_MAX, SLOPE_RANGE = 0.1, (-1.1, -0.9)  # M5 3.3 harm signals (varying set, pooled)
FS_TOL = 1e-5  # E5 built-in check: F, s and gamma of rung2idlum equal rung2id's at the same seed (M3's tolerance)
DEFAULT_OUT = {"h3": RUNG2 / "summary_h3", "noprior": RUNG2 / "summary_noprior", "init": RUNG2 / "summary_h2b",
               "lum": RUNG2 / "summary_e5", "rung3": RUNG3 / "summary", "rung3b": RUNG3B / "summary"}
# M6 (M6_rung3_plan.md section 4; readings in the log, 2026-11-26 "M6 step 1"; predictions 2026-11-27 "M6 step 3, test 5")
PREVIEW_M6 = RUNG3 / "preview" / "numbers.json"
PREVIEW_M6_SHA256 = "991f45a9d21bf631d0a7a77a2736b167a8cc07e3ce2d0c0c0a3d77731b93974f"  # as logged before the batch
CONS_HARM = 0.20       # harm 3 (D5): mean per-scene relative change of rel_l1_pseudo over the decision scenes, LOM
Z_LEVELS = [1, 2, 4, 8, 16, 32, 64]  # grid indices b (x = b / 254) at which the zone curves are reported
BIKE_VIEW = "29"       # diagnostics.RESCORE_EXAMPLES
# M6b (M6b_rung3b_plan.md section 4; readings in the log, 2026-12-02 "M6b step 1"; predictions 2026-12-02 "M6b step 3")
PREVIEW_M6B = RUNG3B / "preview" / "numbers.json"
PREVIEW_M6B_SHA256 = "80a23e912a4169184998abba6ebf5ae26c622073555f604599d5ea5306af0787"  # as logged before the batch
M6_SUMMARY = RUNG3 / "summary" / "numbers.json"  # protected; read only, for the L_z reproduction check
R_PRIME_MIN = 0.75     # H4c (D3): "explained" needs R' >= 0.75 on both sets
LZ_TOL = 1e-9          # built-in check: L_z here equals M6's summary (same runs, same pairing)
# the GT lit/shadow ratios, M6_results.md section 2 (post hoc, 2 decimals; no normal-light image is read here)
GT_RATIO_M6 = {"buu": 1.56, "chair": 1.70, "sofa": 1.59, "bike": 1.33, "shrub": 1.56}
M6B_ARMS = ("rung3b", "rung3bt", "rung3", "rung2id")
# E8 (E7_E8_V1_plan.md 3.4; readings in the log, 2026-12-03 "E7/E8/E9/V1 step 1")
LONG50K = RESULTS / "long50k"
LONG_STEPS = 50_000
LONG_ARMS = {"rung2id": [RUNG2], "rung2": [RUNG2], "detach": [RUNG0]}  # variant -> its 10k partners' root
DELTA10 = 0.540        # R1's reference: rung2id - rung2 at 10k, pooled bm PSNR without shrub (summary_headstart_seeds012)
DELTA10_TOL = 5e-4     # built-in check: the 10k partners loaded here reproduce it (it is logged to 3 decimals)
H1_10K = {"rung2": 11, "rung2id": 12}  # R2's 10k counts (Rung2_results.md; h1b/summary_headstart): checked here too
C0_DETACH_TOL = 1e-4   # C0: detach's curve_adj at step 1 (cuDNN backward in the official networks need not be exact)
C1_TOL = 0.005         # C1: |gap - A1's replay gap| at 10k, seed 0, decision scenes
A1_GAPS = RUNG2 / "replay_long" / "gap_by_step.csv"  # protected; read only
LONG_EVAL = [10_000, 25_000, 50_000]  # the in-run evals, checkpoints and curve snapshots (--extra_eval_steps 10000 25000)
# E7 (E7_E8_V1_plan.md 4.4; readings in the log, 2026-12-03 "E7/E8/E9/V1 step 1"; preview predictions logged 2026-12-03)
PREVIEW_E7 = RUNG2 / "preview_e7" / "numbers.json"
PREVIEW_E7_SHA256 = "5e8777c96af81f19979d5b9368a451e6599fa5012a8ac4be825477c2af41ecc4"  # as logged before the batch
# E9 (E7_E8_V1_plan.md 5.4; readings in the log, 2026-12-03 "E7/E8/E9/V1 step 1")
VEXP2 = RESULTS / "vexp2"
VEXP2_DATA = EXAMPLES.parent / "data" / "LOM_vexp2"
SET_DATA = {"lom": LOM_DATA, "vexp": VEXP_DATA, "vexp2": VEXP2_DATA}
DOSE_ARMS = ("detach", "rung2", "rung2id")
DOSE_LOM_ROOT = {"detach": RUNG0, "rung2": RUNG2, "rung2id": RUNG2}
DOSE_SETS = (("LOM", "lom", 0), ("±1", "vexp", 1), ("±2", "vexp2", 2))  # label, set, spread in stops
# built-in check: the ±1 runs loaded here reproduce the shared-column effects of M3 and M5 (protected; read only)
DOSE_REF = {"rung2": (RUNG2 / "summary" / "R4_factorial.csv", "rung2 − detach (shared column)"),
            "rung2id": (RUNG2 / "summary_rung2id" / "R4_factorial.csv", "rung2id − detach (shared column)")}
DOSE_REF_TOL = 1e-9


# ------------------------------------------------------------------ output guard
def guard_out(out: Path) -> Path:
    """Never a finished folder (rule 6, protected.py); otherwise only
    results/{rung2,h1b,overexp,rung3,rung3b,long50k,vexp2}/summary*/ or a git-ignored results/**/smoke*/ folder."""
    out = refuse_finished(out, "rung2_ablation")
    in_smoke = any(p.name.startswith("smoke") and RESULTS.resolve() in p.parents for p in out.parents)
    roots = {RUNG2.resolve(), H1B.resolve(), OVEREXP.resolve(), RUNG3.resolve(), RUNG3B.resolve(), LONG50K.resolve(),
             VEXP2.resolve()}
    if not (in_smoke or (out.parent in roots and out.name.startswith("summary"))):
        raise SystemExit(f"[rung2_ablation] refusing to write to {out}")
    return out


# ------------------------------------------------------------------ arms and loading
def arm(name, variant, roots, set_="lom", exp_name="low", ref=None, steps=STEPS):
    """One arm: its label, run-folder variant, roots (searched in order; a run in two roots is an error), data set,
    exp_name and step count (E8: 50k arms). `ref` = the reference arm's variant and roots, used by --selftest (the
    reference runs are 10k runs)."""
    return {"name": name, "variant": variant, "expect": variant, "roots": [Path(r).resolve() for r in roots],
            "set": set_, "exp_name": exp_name, "ref": ref, "steps": steps}


def as_selftest(a):
    """--selftest: read this arm from its reference arm's runs (same label, so every effect against the reference is 0).
    `ref` = (variant, roots) or, E9, (variant, roots, set): the ±2 arms read the ±1 runs, which use the ±1 data."""
    if a["ref"] is None:
        return a
    v, roots, *set_ = a["ref"]
    return {**a, "variant": v, "expect": v, "roots": [Path(r).resolve() for r in roots], "steps": STEPS,
            **({"set": set_[0]} if set_ else {})}


_OK = {}


def ok_rows(root):
    if root not in _OK:
        _OK[root] = last_ok_minutes(root / "runs.csv") if (root / "runs.csv").exists() else {}
    return _OK[root]


def load_arm(a, scenes, seeds, problems):
    out = {}
    for sc in scenes:
        for s in seeds:
            name = run_name(sc, a["variant"], s)
            found = [rt for rt in a["roots"] if (rt / name / "rescore" / "val_summary.json").exists()
                     and name in ok_rows(rt)]
            if not found:
                problems.append(f"{a['name']}: {name} missing, not re-scored or no ok row in "
                                f"{' / '.join(rt.name + '/runs.csv' for rt in a['roots'])}")
                continue
            if len(found) > 1:
                problems.append(f"{a['name']}: {name} found in several roots {[rt.name for rt in found]}")
                continue
            r = load_run(found[0], sc, a["variant"], s, ok_rows(found[0]))
            r.update(set=a["set"], variant=a["variant"], source_variant=a["variant"])
            check_run(r, a, sc, s, problems)
            out[(sc, s)] = r
    return out


def check_run(r, a, sc, s, problems):
    """M2 plan 6.1 plus M5 3.6: data set, flags, exp_name, seed, steps, reference depth, rescore = training eval."""
    c, tag = r["cfg"], f"{r['dir'].parent.name}/{r['dir'].name}"
    want = (SET_DATA[a["set"]] / sc).resolve()
    if as_path(c["data_dir"]) != want:
        problems.append(f"{tag}: data_dir {c['data_dir']} is not {want}")
    if c.get("exp_name", "low") != a["exp_name"]:
        problems.append(f"{tag}: exp_name {c.get('exp_name')!r}, expected {a['exp_name']!r}")
    for k, x in {"freeze_color_basis": False, "detach_curve_in_target": False, **EXPECTED_ALL[a["expect"]]}.items():
        got = c.get(k, CFG_DEFAULTS_ALL.get(k))
        if (abs(got - x) > 1e-12) if isinstance(x, float) else got != x:
            problems.append(f"{tag}: {k} = {got!r}, expected {x!r} for {a['expect']}")
    if int(c["max_steps"]) != a.get("steps", STEPS):
        problems.append(f"{tag}: max_steps {c['max_steps']}, expected {a.get('steps', STEPS)}")
    if int(c["seed"]) != s:
        problems.append(f"{tag}: seed {c['seed']}, expected {s}")
    ref = (RUNG0 / run_name(sc, REF_VARIANT, REF_SEED)).resolve()
    if as_path(r["val"]["ref_depth_run"]) != ref:
        problems.append(f"{tag}: reference depth {r['val']['ref_depth_run']}, not {ref}")
    d = abs(fnum(r["val"]["psnr"]) - fnum(r["stats"]["psnr"]))
    if d > 1e-3:
        problems.append(f"{tag}: |rescore - training eval| psnr {d:.2e}")


def load_all(arms, scenes, seeds):
    problems = []
    runs = {a["name"]: load_arm(a, scenes, seeds, problems) for a in arms}
    if problems:
        raise SystemExit("[rung2_ablation] stopped before any table:\n  " + "\n  ".join(problems))
    return runs


# ------------------------------------------------------------------ per-run values and effects
def value(r, key):
    if r.get("posthoc_excluded"):  # E8 R2-PH only: a diverged run, set on copies; its seed pairs drop out of effect()
        return float("nan")
    if key in ("psnr_gtmean", "psnr", "ssim", "lpips", "sat_ratio", "ang_err_deg", "hue_err_sat_deg"):
        return fnum(r["val"][key])
    if key == "pseudo_bm":
        return float(np.nanmean([fnum(x["pseudo_psnr_gtmean"]) for x in r["pseudo"].values()]))
    if key == "dark_fit":
        return float(np.nanmean([dark_fit(x) for x in r["pseudo"].values()]))
    if key == "num_GS":
        return float(r["stats"]["num_GS"])
    if key == "params":
        return float(r["state"]["n_params"]) if r["state"] is not None else float("nan")
    if key == "clip_share":
        return float(r.get("clip_share", float("nan")))
    if key == "rel_l1_pseudo":  # M6 harm 3: mean over the run's rescore/consistency.csv (shared reference depth)
        return float(np.mean([fnum(c["rel_l1_pseudo"]) for c in r["cons"]]))
    if key == "minutes":
        root, name = r["dir"].parent, r["dir"].name
        if (root.name, name) in M5_TIMING_EXCLUDE or (root == RUNG0 and name in TIMING_EXCLUDE):
            return float("nan")
        return float(r["minutes"])
    raise KeyError(key)


def effect(a, b):
    """paired(a, b), dropping seed pairs with a missing value (a wall time left out); needs two pairs."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    keep = np.isfinite(a) & np.isfinite(b)
    if keep.sum() < 2:
        return {"diff": float("nan"), "diff_sd": float("nan"), "noise": float("nan"), "x_noise": float("nan"),
                "real": False, "n": int(keep.sum())}
    return {**paired(a[keep], b[keep]), "n": int(keep.sum())}


def groups(scenes):
    g = {sc: [sc] for sc in scenes}
    g["pooled"] = list(scenes)
    g["pooled_no_shrub"] = [s for s in scenes if s != "shrub"]
    return g


class Book:
    """Collects tables, CSV rows and numbers for one job."""

    def __init__(self, runs, scenes, seeds):
        self.runs, self.scenes, self.seeds, self.G = runs, scenes, seeds, groups(scenes)
        self.tables, self.cells, self.effects, self.numbers = {}, [], [], {}

    def per_seed(self, arm_name, fn, g):
        return np.array([np.mean([fn(self.runs[arm_name][(sc, s)]) for sc in self.G[g]]) for s in self.seeds])

    def vals(self, arm_name, key, g):
        return self.per_seed(arm_name, lambda r: value(r, key), g)

    def cell_rows(self, title, arm_names, keys):
        rows = []
        for g in self.G:
            for an in arm_names:
                row = {"scene": g, "arm": an}
                for k in keys:
                    x = self.vals(an, k, g)
                    row[NAME[k]] = stat(x, ND[k])
                    self.cells.append({"scene": g, "arm": an, "metric": k,
                                       **{f"seed{s}": float(y) for s, y in zip(self.seeds, x)}})
                rows.append(row)
        self.tables[title] = rows

    def diff_rows(self, title, pairs, keys):
        """pairs = [(label, arm a, arm b)] -> a - b per metric, paired by seed."""
        rows = []
        for g in self.G:
            for label, an, bn in pairs:
                row = {"scene": g, "comparison": label}
                for k in keys:
                    e = effect(self.vals(an, k, g), self.vals(bn, k, g))
                    row[NAME[k]] = fx(e, ND[k]) if np.isfinite(e["diff"]) else "n/a"
                    self.effects.append({"scene": g, "comparison": label, "metric": k, **e})
                    self.numbers.setdefault("effects", {}).setdefault(label, {}).setdefault(g, {})[k] = e
                rows.append(row)
        self.tables[title] = rows

    def eff(self, label, g, k):
        return self.numbers["effects"][label][g][k]


def h1_rule(book, label, scenes=H1_SCENES):
    """Plan 6.5: bm PSNR not below -2x noise, SSIM and LPIPS not worse beyond 2x noise, in each decision scene."""
    rows, n_pass, per_scene = [], 0, {}
    for sc in scenes:
        fails = []
        for k, sign in WORSE.items():
            e = book.eff(label, sc, k)
            ok = not (sign * e["x_noise"] > REAL)
            n_pass += ok
            if not ok:
                fails.append(NAME[k])
            rows.append({"scene": sc, "metric": NAME[k], label: fx(e, ND[k]),
                         "bar (2× noise, worse side)": f"{sign * REAL * e['noise']:+.{ND[k]}f}",
                         "check": "meets" if ok else "fails"})
        per_scene[sc] = "meets" if not fails else "fails: " + ", ".join(fails)
    return rows, n_pass, per_scene


# ------------------------------------------------------------------ modes
def mode_h1(a, book_args):
    A = arm(a.a, a.a, a.a_roots, exp_name=a.exp_name, ref=(a.b, a.b_roots))
    B = arm(a.b, a.b, a.b_roots, exp_name=a.exp_name)
    arms = [A, B]
    if a.official_roots:
        arms.append(arm("official", "baseline", a.official_roots, exp_name=a.exp_name))
    for v in a.extra or []:
        arms.append(arm(v, v, a.a_roots, exp_name=a.exp_name, ref=(a.b, a.b_roots)))
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms, *book_args)
    book = Book(runs, *book_args)
    names = [x["name"] for x in arms]
    lab = f"{A['name']} − {B['name']}"
    book.cell_rows("Validation per arm (mean ± sd over seeds; pooled = mean over scenes per seed)", names, VAL)
    pairs = [(lab, A["name"], B["name"])]
    if "official" in names:
        pairs += [(f"{B['name']} − official", B["name"], "official"), (f"{A['name']} − official", A["name"], "official")]
    for v in a.extra or []:
        pairs += [(f"{v} − {B['name']} (exploratory)", v, B["name"]), (f"{v} − {A['name']} (exploratory)", v, A["name"])]
    book.diff_rows("Paired by seed (×noise, * = real above 2×)", pairs, VAL)
    book.diff_rows("Extras, paired by seed (reported only)", pairs, EXTRA)
    rows, n_pass, per_scene = h1_rule(book, lab)
    verdict = "supported" if n_pass == 3 * len(H1_SCENES) else "not supported"
    dec = [f"- **H1 rule for {lab}** ({a.exp_name}; seeds {', '.join(map(str, book.seeds))}): "
           f"{'; '.join(f'{k}: {v}' for k, v in per_scene.items())} -> {n_pass} of {3 * len(H1_SCENES)} checks meet "
           f"-> **{verdict}**."]
    if "official" in names:
        e = book.eff(f"{B['name']} − official", "pooled", "psnr_gtmean")
        dec.append(f"- {B['name']} − official, pooled bm PSNR {fx(e, 2)}"
                   + ("" if e["real"] and e["diff"] > 0 else
                      f" -> {B['name']} does not beat the official code here beyond 2× noise, so matching "
                      f"{B['name']} is a weaker bar (M5 3.6)."))
    book.tables[f"H1 rule (plan 6.5) for {lab}: 12 checks on buu, chair, sofa and bike; shrub reported only"] = rows
    book.numbers["h1"] = {"label": lab, "n_pass": n_pass, "per_scene": per_scene, "verdict": verdict}
    return book, dec


def mode_noprior(a, book_args):
    R = arm("rung2", "rung2", [RUNG2])
    N = arm("rung2noprior", "rung2noprior", [RUNG2], ref=("rung2", [RUNG2]))
    arms = [as_selftest(x) for x in (N, R)] if a.selftest else [N, R]
    runs = load_all(arms, *book_args)
    book = Book(runs, *book_args)
    lab = "rung2noprior − rung2"
    book.cell_rows("Validation and extras per arm (LOM)", ["rung2noprior", "rung2"], VAL + EXTRA)
    book.diff_rows("rung2noprior − rung2 on LOM, paired by seed (×noise, * = real above 2×); no decision depends on it "
                   "(M5 3.4)", [(lab, "rung2noprior", "rung2")], VAL + EXTRA)
    rows = []
    for sc in book.scenes:
        row = {"scene": sc}
        for an in ("rung2noprior", "rung2"):
            F = np.array([np.asarray(runs[an][(sc, s)]["state"]["F_grid"])[1:5] * 255 for s in book.seeds])
            row[f"{an}: F at levels 1–4 (×255)"] = "[" + ", ".join(f"{m:.2f}" for m in F.mean(0)) + "]"
            g = [fnum(runs[an][(sc, s)]["state"]["gamma"]) for s in book.seeds]
            row[f"{an}: γ"] = stat(g, 3)
            book.numbers.setdefault("dark_end", {}).setdefault(sc, {})[an] = {
                "F_levels_1_4_x255_by_seed": F.tolist(), "gamma_by_seed": g,
                "n_params": int(runs[an][(sc, book.seeds[0])]["state"]["n_params"])}
        rows.append(row)
    book.tables["Dark end: F on the 255-bin grid at b = 1–4 (x = b/254), ×255, mean over seeds (2026-11-16 "
                "correction); γ (NaN without the prior)"] = rows
    return book, ["- E4 is reported only: no decision depends on it (M5 3.4)."]


def mode_init(a, book_args):
    cells = [arm("rung2", "rung2", [VEXP], "vexp"), arm("rung2exp", "rung2exp", [VEXP], "vexp"),
             arm("rung2id", "rung2id", [VEXP], "vexp", ref=("rung2", [VEXP])),
             arm("rung2idexp", "rung2idexp", [VEXP], "vexp", ref=("rung2exp", [VEXP]))]
    if a.selftest:
        cells = [as_selftest(x) for x in cells]
    runs = load_all(cells, *book_args)
    book = Book(runs, *book_args)
    book.cell_rows("The init × dark-branch 2×2 on the varying set: validation per cell", [c["name"] for c in cells], VAL)
    main_rows, csv_rows = [], []
    names = {"init (H2b(a)): ½[(rung2id − rung2) + (rung2idexp − rung2exp)]": lambda R, RX, I, IX: 0.5 * ((I - R) + (IX - RX)),
             "dark branch: ½[(rung2exp − rung2) + (rung2idexp − rung2id)]": lambda R, RX, I, IX: 0.5 * ((RX - R) + (IX - I)),
             "interaction: (rung2idexp − rung2id) − (rung2exp − rung2)": lambda R, RX, I, IX: (IX - I) - (RX - R)}
    for g in book.G:
        wide = {}
        for k in VAL:
            R, RX, I, IX = (book.vals(c, k, g) for c in ("rung2", "rung2exp", "rung2id", "rung2idexp"))
            noise = float(np.sqrt(np.mean([np.var(x, ddof=1) for x in (R, RX, I, IX)])))
            for name, fn in names.items():
                mu = float(np.mean(fn(R, RX, I, IX)))
                xn = mu / noise if noise > 0 else float("nan")
                real = bool(noise > 0 and abs(mu) > REAL * noise)
                e = {"diff": mu, "noise": noise, "x_noise": xn, "real": real}
                wide.setdefault(name, {"scene": g, "effect": name})[NAME[k]] = fx(e, ND[k])
                csv_rows.append({"scene": g, "comparison": name, "metric": k, **e})
                book.numbers.setdefault("effects", {}).setdefault(name.split(":")[0], {}).setdefault(g, {})[k] = e
        main_rows.extend(wide.values())
    book.effects.extend(csv_rows)
    book.tables["Main effects and interaction, noise over the four cells (rung05_analyze.effects)"] = main_rows
    book.diff_rows("Simple effects, paired by seed (their two arms' noise)",
                   [("rung2id − rung2 (shared column)", "rung2id", "rung2"),
                    ("rung2idexp − rung2exp (exp column)", "rung2idexp", "rung2exp")], VAL)
    dec = []
    lab = "init (H2b(a))"
    for g in ("pooled", "pooled_no_shrub", "bike"):
        bm, lp = book.eff(lab, g, "psnr_gtmean"), book.eff(lab, g, "lpips")
        if bm["real"] and bm["diff"] > 0:
            verdict = "mixed" if lp["x_noise"] > REAL else "confirmed"
        elif bm["real"] and bm["diff"] < 0:
            verdict = "reversed"
        else:
            verdict = "not confirmed"
        book.numbers.setdefault("verdicts", {})[g] = verdict
        dec.append(f"- **H2b(a), {g}:** init main effect on bm PSNR {fx(bm, 2)}; LPIPS {fx(lp, 4)} -> **{verdict}** "
                   f"(confirmed: bm real and positive, LPIPS not worse beyond 2×; mixed: LPIPS worse beyond 2×; "
                   f"reversed: bm real and negative; else not confirmed).")
    return book, dec


def mode_h3(a, book_args):
    scenes, seeds = book_args
    gains = json.loads((DATASET / "gains.json").read_text())["rows"]
    u_by = {sc: {r["view"]: r["u"] for r in gains if r["scene"] == sc} for sc in SCENES}
    ueff_by = {sc: {r["view"]: r["log2_ratio"] for r in gains if r["scene"] == sc} for sc in SCENES}
    arms = [arm("lom rung2att", "rung2att", [RUNG2], "lom", ref=("rung2", [RUNG2])),
            arm("lom rung2", "rung2", [RUNG2], "lom"),
            arm("vexp rung2att", "rung2att", [VEXP], "vexp", ref=("rung2", [VEXP])),
            arm("vexp rung2", "rung2", [VEXP], "vexp")]
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms, *book_args)
    book = Book(runs, *book_args)
    keys = VAL + ["hue_err_sat_deg", "ang_err_deg", "sat_ratio", "pseudo_bm", "dark_fit", "num_GS", "minutes"]
    book.cell_rows("Validation and extras per arm", [x["name"] for x in arms], keys)
    book.diff_rows("rung2att − rung2, paired by seed (×noise, * = real above 2×)",
                   [("LOM: rung2att − rung2", "lom rung2att", "lom rung2"),
                    ("varying: rung2att − rung2", "vexp rung2att", "vexp rung2")], keys)

    # mechanism per run: leak (varying run against the same arm's LOM run), s_k recovery, s drift
    mech = {}
    for v in ("rung2att", "rung2"):
        for sc in scenes:
            for s in seeds:
                rv, rl = runs[f"vexp {v}"][(sc, s)], runs[f"lom {v}"][(sc, s)]
                sv, sl = rv["state"], rl["state"]
                names = sv["view_names"]
                assert names == sl["view_names"], f"{sc} seed {s}: view order differs between the sets"
                u = np.array([u_by[sc][n] for n in names])
                ue = np.array([ueff_by[sc][n] for n in names])
                s_v, s_l = np.array(sv["s_final"]), np.array(sl["s_final"])
                rec = recovery_stats(s_v, s_l, u, ue)
                mech[(v, sc, s)] = {"pseudo_leak_paired": leak_stats(rv, rl, u_by[sc])["pseudo_leak_paired"],
                                    "slope": rec["slope"], "rmse_paired": rec["rmse_paired"],
                                    "drift_vexp": rmse_c(s_v - np.array(sv["s_init"])),
                                    "drift_lom": rmse_c(s_l - np.array(sl["s_init"]))}
    mkeys = {"pseudo_leak_paired": 3, "slope": 3, "rmse_paired": 3, "drift_vexp": 4, "drift_lom": 4}
    mrows = []
    for g in book.G:
        for v in ("rung2att", "rung2"):
            row = {"scene": g, "arm": v}
            for k, nd in mkeys.items():
                x = np.array([np.mean([mech[(v, sc, s)][k] for sc in book.G[g]]) for s in seeds])
                row[k] = stat(x, nd)
                book.cells.append({"scene": g, "arm": v, "metric": k, **{f"seed{s}": float(y) for s, y in zip(seeds, x)}})
                book.numbers.setdefault("mechanism", {}).setdefault(g, {}).setdefault(v, {})[k] = x.tolist()
            mrows.append(row)
        row = {"scene": g, "arm": "rung2att − rung2"}
        for k, nd in mkeys.items():
            xa = np.array([np.mean([mech[("rung2att", sc, s)][k] for sc in book.G[g]]) for s in seeds])
            xb = np.array([np.mean([mech[("rung2", sc, s)][k] for sc in book.G[g]]) for s in seeds])
            e = effect(xa, xb)
            row[k] = fx(e, nd)
            book.numbers.setdefault("effects", {}).setdefault("mechanism: rung2att − rung2", {}).setdefault(g, {})[k] = e
        mrows.append(row)
    book.tables["Mechanism (varying set unless named): paired pseudo-target leak (slope of log2 varying/LOM mean pseudo-"
                "target on u_k, same arm), s_k slope on u_k (ideal −1), paired s RMSE against the gains, s drift = "
                "rmse_c(s_final − s_init) on each set"] = mrows

    # readings (M5 3.3)
    lom, var = "LOM: rung2att − rung2", "varying: rung2att − rung2"
    help_, harm = [], []
    for lab, setname in ((lom, "LOM"), (var, "varying")):
        for g in ("pooled", "pooled_no_shrub"):
            bm, lp = book.eff(lab, g, "psnr_gtmean"), book.eff(lab, g, "lpips")
            if bm["real"] and bm["diff"] > 0:
                help_.append((g, f"{setname} {g} bm PSNR {fx(bm, 2)}"))
            if lp["real"] and lp["diff"] < 0:
                help_.append((g, f"{setname} {g} LPIPS {fx(lp, 4)}"))
    for sc in H1_SCENES:
        e = book.eff(lom, sc, "psnr_gtmean")
        if e["x_noise"] < -REAL:
            harm.append(f"LOM {sc} bm PSNR {fx(e, 2)} below −2× noise")
    for lab, setname in ((lom, "LOM"), (var, "varying")):
        e = book.eff(lab, "bike", "hue_err_sat_deg")
        if e["real"] and e["diff"] > 0:
            harm.append(f"bike hue error worse on {setname}: {fx(e, 2)}")
    leak = float(np.mean(book.numbers["mechanism"]["pooled"]["rung2att"]["pseudo_leak_paired"]))
    if leak > LEAK_MAX:
        harm.append(f"varying pooled leak {leak:.3f} > {LEAK_MAX}")
    slope = float(np.mean(book.numbers["mechanism"]["pooled"]["rung2att"]["slope"]))
    if not (SLOPE_RANGE[0] <= slope <= SLOPE_RANGE[1]):
        harm.append(f"varying pooled s_k slope {slope:.3f} outside {SLOPE_RANGE[0]} to {SLOPE_RANGE[1]}")
    helps = [t for g, t in help_ if g == "pooled"]
    helps_ns = [t for g, t in help_ if g == "pooled_no_shrub"]
    verdict = ("mixed" if helps and harm else "helps" if helps else "hurts" if harm else "no effect")
    book.numbers["h3"] = {"help": helps, "help_pooled_no_shrub": helps_ns, "harm": harm, "pooled_leak": leak,
                          "pooled_slope": slope, "verdict": verdict}
    dec = [f"- **Help signals (pooled):** {'; '.join(helps) or 'none'}. Pooled without shrub: "
           f"{'; '.join(helps_ns) or 'none'}{'' if bool(helps) == bool(helps_ns) else ' -> **differs from pooled**'}.",
           f"- **Harm signals:** {'; '.join(harm) or 'none'} (pooled leak {leak:.3f}, limit {LEAK_MAX}; pooled s_k slope "
           f"{slope:.3f}, range {SLOPE_RANGE[0]} to {SLOPE_RANGE[1]}).",
           f"- **H3 (restated):** **{verdict}**."]
    return book, dec


def add_clip_shares(runs, arms, scenes, seeds):
    """E5: each Rung 2 run's clipped share (rung2.ExposureCurve.clipped_share), the mean over its training views of the
    share of channel values its pseudo-target clips, from the run's final F and s and the training photos loaded as
    the trainer loads them (rung2_preview.load_set, factor 1 as the runs). The colour mode is the run's own cfg value,
    so --selftest stays exact. CPU."""
    import torch
    from rung2 import ExposureCurve
    from rung2_preview import load_set
    photos = {}
    for a in arms:
        for sc in scenes:
            for s in seeds:
                r = runs[a["name"]][(sc, s)]
                if r["state"] is None:
                    continue
                key = (a["set"], a["exp_name"], sc)
                if key not in photos:
                    d = load_set(sc, a["set"], a["exp_name"])
                    photos[key] = (d["names"], d["images"])
                names, images = photos[key]
                st = r["state"]
                assert names == st["view_names"], f"{r['dir'].name}: training views differ from rung2_state.json"
                m = ExposureCurve(torch.tensor(st["knots"]), torch.tensor(st["heights"]), torch.tensor(st["s_final"]))
                color = r["cfg"].get("rung2_color", "rgb")
                r["clip_share"] = float(np.mean([m.clipped_share(img, k, color) for k, img in enumerate(images)]))


def mode_lum(a, book_args):
    scenes, seeds = book_args
    sets = [("LOM", "lom", "low", RUNG2), ("varying", "vexp", "low", VEXP), ("over_exp", "lom", "over_exp", OVEREXP)]
    arms, ctx = [], []
    for tag, set_, exp, root in sets:
        arms += [arm(f"{tag} rung2idlum", "rung2idlum", [root], set_, exp, ref=("rung2id", [root])),
                 arm(f"{tag} rung2id", "rung2id", [root], set_, exp)]
        ctx.append(arm(f"{tag} detach", "detach", [RUNG0 if tag == "LOM" else root], set_, exp))
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms + ctx, *book_args)
    add_clip_shares(runs, arms, scenes, seeds)
    book = Book(runs, *book_args)
    keys = VAL + EXTRA + ["clip_share"]
    book.cell_rows("Validation and extras per arm (detach: context only)", [x["name"] for x in arms + ctx], keys)
    lab = {tag: f"{tag}: rung2idlum − rung2id" + (" (exploratory)" if tag == "over_exp" else "") for tag, *_ in sets}
    book.diff_rows("rung2idlum − rung2id, paired by seed (×noise, * = real above 2×)",
                   [(lab[tag], f"{tag} rung2idlum", f"{tag} rung2id") for tag, *_ in sets], keys)
    book.diff_rows("Against detach, paired by seed (context, reported only)",
                   [(f"{tag}: {v} − detach", f"{tag} {v}", f"{tag} detach") for tag, *_ in sets
                    for v in ("rung2idlum", "rung2id")], keys)

    # built-in check: the curve loss never sees the pseudo-target, so F, s and gamma must equal rung2id's (plan 2)
    fs_rows, worst = [], 0.0
    for tag, *_ in sets:
        for sc in scenes:
            d = {"F": [], "s": [], "gamma": []}
            for s in seeds:
                sl, si = runs[f"{tag} rung2idlum"][(sc, s)]["state"], runs[f"{tag} rung2id"][(sc, s)]["state"]
                assert sl["view_names"] == si["view_names"], f"{tag} {sc} seed {s}: view order differs"
                d["F"].append(float(np.max(np.abs(np.subtract(sl["F_grid"], si["F_grid"])))))
                d["s"].append(float(np.max(np.abs(np.subtract(sl["s_final"], si["s_final"])))))
                d["gamma"].append(abs(fnum(sl["gamma"]) - fnum(si["gamma"])))
            row = {"set": tag, "scene": sc, **{f"max |Δ{k}| over seeds": f"{max(v):.1e}" for k, v in d.items()}}
            worst = max(worst, *(max(v) for v in d.values()))
            fs_rows.append(row)
            book.numbers.setdefault("fs_check", {}).setdefault(tag, {})[sc] = d
    fs_ok = worst <= FS_TOL
    book.numbers["fs_check_max"], book.numbers["fs_check_ok"] = worst, fs_ok
    book.tables[f"Built-in check: F on the 255-bin grid, s_final and γ of rung2idlum against rung2id, same seed "
                f"(tolerance {FS_TOL:g})"] = fs_rows

    # readings (log 2026-11-25, "E5 plan approved"; E5_luminance_plan.md section 4)
    lom, var, over = lab["LOM"], lab["varying"], lab["over_exp"]
    hue = book.eff(var, "bike", "hue_err_sat_deg")
    hue_fix = bool(hue["real"] and hue["diff"] < 0)
    costs = []
    for lb, setname in ((lom, "LOM"), (var, "varying")):
        for sc in H1_SCENES:
            e = book.eff(lb, sc, "psnr_gtmean")
            if e["x_noise"] < -REAL:
                costs.append(f"{setname} {sc} bm PSNR {fx(e, 2)}")
    verdict = "fixes" if hue_fix and not costs else "fixes at a cost" if hue_fix else "no fix"
    worse = {g: [] for g in ("pooled", "pooled_no_shrub")}
    for lb, setname in ((lom, "LOM"), (var, "varying")):
        for g in worse:
            ss, lp = book.eff(lb, g, "ssim"), book.eff(lb, g, "lpips")
            if ss["x_noise"] < -REAL:
                worse[g].append(f"{setname} SSIM {fx(ss, 4)}")
            if lp["x_noise"] > REAL:
                worse[g].append(f"{setname} LPIPS {fx(lp, 4)}")
    adopt = verdict == "fixes" and not worse["pooled"]
    ob, obn = book.eff(over, "pooled", "psnr_gtmean"), book.eff(over, "pooled_no_shrub", "psnr_gtmean")
    gap = book.eff("over_exp: rung2id − detach", "pooled", "psnr_gtmean")
    part = bool(ob["real"] and ob["diff"] > 0)
    frac = ob["diff"] / -gap["diff"] if gap["diff"] < 0 else float("nan")
    sat = {v: stat(book.vals(f"over_exp {v}", "sat_ratio", "pooled"), 3) for v in ("rung2idlum", "rung2id", "detach")}
    book.numbers["e5"] = {"verdict": verdict, "bike_hue_varying": hue, "costs": costs, "adopt": adopt,
                          "adoption_worse": worse, "fs_check_ok": fs_ok, "overexp_part": part,
                          "overexp_gap_closed_fraction": frac}
    dec = [f"- **Built-in check** (F, s, γ identical to rung2id): max |Δ| {worst:.1e} -> "
           f"**{'passes' if fs_ok else 'FAILS: the colour mode changed the curve training; stop and investigate'}**.",
           f"- **Bike hue error on the varying set** (rung2idlum − rung2id): {fx(hue, 2)} -> "
           f"{'falls beyond 2× noise' if hue_fix else 'no fall beyond 2× noise'}.",
           f"- **bm PSNR cost in a decision scene** (below −2× noise, LOM or varying): {'; '.join(costs) or 'none'}.",
           f"- **Primary reading:** **{verdict}** (fixes: hue falls beyond 2× and no cost; fixes at a cost: hue falls, "
           f"some cost; no fix: otherwise).",
           f"- **Adoption into M6's base:** pooled SSIM/LPIPS worse beyond 2×: {'; '.join(worse['pooled']) or 'none'} "
           f"(without shrub: {'; '.join(worse['pooled_no_shrub']) or 'none'}) -> "
           f"**{'rung2idlum becomes the base' if adopt else 'M6 builds on rung2id; E5 is reported as an ablation'}**.",
           f"- **Overexposure (exploratory):** pooled bm PSNR {fx(ob, 2)} (without shrub {fx(obn, 2)}) -> "
           f"{'**colour accounts for part of the overexposure gap**' if part else 'no rise beyond 2× noise'}; "
           f"rung2id − detach there {fx(gap, 2)}, fraction of that gap closed {frac:+.2f}; pooled saturation ratio "
           f"rung2idlum {sat['rung2idlum']}, rung2id {sat['rung2id']}, detach {sat['detach']}. It cannot change H1-over."]
    return book, dec


def mode_mix(a, book_args):
    """E7 (E7_E8_V1_plan.md 4.4): rung2idmix - rung2id on LOM (results/rung2) and the varying set (results/vexp);
    rung2idlum and detach as context."""
    scenes, seeds = book_args
    pred = load_preview_predictions(PREVIEW_E7, PREVIEW_E7_SHA256, "E7 plan 4.3")
    sets = [("LOM", "lom", RUNG2), ("varying", "vexp", VEXP)]
    arms, ctx = [], []
    for tag, set_, root in sets:
        arms += [arm(f"{tag} rung2idmix", "rung2idmix", [root], set_, ref=("rung2id", [root])),
                 arm(f"{tag} rung2id", "rung2id", [root], set_)]
        ctx += [arm(f"{tag} rung2idlum", "rung2idlum", [root], set_),
                arm(f"{tag} detach", "detach", [RUNG0 if tag == "LOM" else root], set_)]
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms + ctx, *book_args)
    add_clip_shares(runs, arms + [c for c in ctx if c["variant"] == "rung2idlum"], scenes, seeds)
    book = Book(runs, *book_args)
    keys = VAL + EXTRA + ["clip_share"]
    book.cell_rows("Validation and extras per arm (rung2idlum and detach: context only)",
                   [x["name"] for x in arms + ctx], keys)
    lab = {tag: f"{tag}: rung2idmix − rung2id" for tag, *_ in sets}
    book.diff_rows("rung2idmix − rung2id, paired by seed (×noise, * = real above 2×)",
                   [(lab[tag], f"{tag} rung2idmix", f"{tag} rung2id") for tag, *_ in sets], keys)
    book.diff_rows("Context, paired by seed (reported only)",
                   [(f"{tag}: {v} − {w}", f"{tag} {v}", f"{tag} {w}") for tag, *_ in sets
                    for v, w in (("rung2idmix", "rung2idlum"), ("rung2idlum", "rung2id"), ("rung2idmix", "detach"))], keys)

    # built-in check: F, s and gamma equal rung2id's at the same seed (the colour mode never reaches the curve loss)
    fs_rows, worst = [], 0.0
    for tag, *_ in sets:
        for sc in scenes:
            d = {"F": [], "s": [], "gamma": []}
            for s in seeds:
                sm, si = runs[f"{tag} rung2idmix"][(sc, s)]["state"], runs[f"{tag} rung2id"][(sc, s)]["state"]
                assert sm["view_names"] == si["view_names"], f"{tag} {sc} seed {s}: view order differs"
                d["F"].append(float(np.max(np.abs(np.subtract(sm["F_grid"], si["F_grid"])))))
                d["s"].append(float(np.max(np.abs(np.subtract(sm["s_final"], si["s_final"])))))
                d["gamma"].append(abs(fnum(sm["gamma"]) - fnum(si["gamma"])))
            worst = max(worst, *(max(v) for v in d.values()))
            fs_rows.append({"set": tag, "scene": sc, **{f"max |Δ{k}| over seeds": f"{max(v):.1e}" for k, v in d.items()}})
    fs_ok = worst <= FS_TOL
    book.numbers.update(fs_check_max=worst, fs_check_ok=fs_ok)
    book.tables[f"Built-in check: F, s_final and γ of rung2idmix against rung2id, same seed (tolerance {FS_TOL:g})"] = fs_rows

    # verdict (the form of H4): help, harm 1 (a decision scene's bm PSNR), harm 2 (pooled bm, SSIM, LPIPS)
    help_, harm1, harm2 = [], [], []
    for tag, *_ in sets:
        lb = lab[tag]
        for g in ("pooled", "pooled_no_shrub"):
            bm, lp, ss = (book.eff(lb, g, k) for k in ("psnr_gtmean", "lpips", "ssim"))
            if bm["x_noise"] > REAL:
                help_.append(f"{tag} {g} bm PSNR {fx(bm, 2)}")
            if lp["x_noise"] < -REAL:
                help_.append(f"{tag} {g} LPIPS {fx(lp, 4)}")
            if bm["x_noise"] < -REAL:
                harm2.append(f"{tag} {g} bm PSNR {fx(bm, 2)}")
            if ss["x_noise"] < -REAL:
                harm2.append(f"{tag} {g} SSIM {fx(ss, 4)}")
            if lp["x_noise"] > REAL:
                harm2.append(f"{tag} {g} LPIPS {fx(lp, 4)}")
        for sc in [s for s in H1_SCENES if s in scenes]:
            e = book.eff(lb, sc, "psnr_gtmean")
            if e["x_noise"] < -REAL:
                harm1.append(f"{tag} {sc} bm PSNR {fx(e, 2)}")
    # pooled (five scenes) decides; the without-shrub check is reported next to it
    help5 = [h for h in help_ if "pooled_no_shrub" not in h]
    harm5 = harm1 + [h for h in harm2 if "pooled_no_shrub" not in h]
    verdict = ("improves" if help5 and not harm5 else "mixed" if help5 and harm5 else "hurts" if harm5 else "no effect")

    # bike's hue (LOM decides)
    hl, hv = book.eff(lab["LOM"], "bike", "hue_err_sat_deg"), book.eff(lab["varying"], "bike", "hue_err_sat_deg")
    bike_cost = [tag for tag, *_ in sets if book.eff(lab[tag], "bike", "psnr_gtmean")["x_noise"] < -REAL]
    falls = hl["x_noise"] < -REAL
    hue = ("no fix" if not falls else "fixes at a cost" if bike_cost else
           "no fix" if hv["x_noise"] > REAL else "fixes")

    # mechanism check (LOM): validation saturation ratio of rung2idmix strictly between rung2id's and rung2idlum's
    mech_rows, n_between = [], 0
    for sc in [s for s in H1_SCENES if s in scenes]:
        m = {v: float(np.mean(book.vals(f"LOM {v}", "sat_ratio", sc))) for v in ("rung2id", "rung2idmix", "rung2idlum")}
        between = min(m["rung2id"], m["rung2idlum"]) < m["rung2idmix"] < max(m["rung2id"], m["rung2idlum"])
        n_between += between
        mech_rows.append({"scene": sc, **{f"sat ratio {v}": f"{x:.3f}" for v, x in m.items()},
                          "mix strictly between": "yes" if between else "no"})
    mech = "as predicted" if n_between == 4 else "partly" if n_between >= 2 else "not as predicted"
    book.tables["Mechanism check (LOM): validation saturation ratio, mean over seeds"] = mech_rows

    # the preview's predictions against validation (decide nothing)
    pv_rows, agree = [], 0
    for tag, set_, _ in sets:
        for sc in [s for s in H1_SCENES if s in scenes]:
            p = pred["predictions"][f"{set_}/{sc}"]
            e = book.eff(lab[tag], sc, "psnr_gtmean")
            ok = (e["diff"] > 0) == (p["sign"] == "+")
            agree += ok
            pv_rows.append({"set / scene": f"{tag} / {sc}", "preview: mix − rgb, pseudo bm": f"{p['mix_minus_rgb_pseudo_bm_db']:+.3f}",
                            "validation: rung2idmix − rung2id, bm": fx(e, 2), "signs": "agree" if ok else "disagree"})
    book.tables[f"Preview predictions (sha256 {pred['sha256'][:16]}…) against validation, bm PSNR"] = pv_rows

    book.numbers["e7"] = {"verdict": verdict, "help": help_, "harm1": harm1, "harm2": harm2, "bike_hue": hue,
                          "bike_hue_lom": hl, "bike_hue_varying": hv, "bike_bm_cost": bike_cost, "mechanism": mech,
                          "mechanism_n_between": n_between, "preview_agree": agree, "preview_n": len(pv_rows),
                          "fs_check_ok": fs_ok, "preview_sha256": pred["sha256"]}
    dec = [f"- **Built-in check** (F, s, γ identical to rung2id): max |Δ| {worst:.1e} -> "
           f"**{'passes' if fs_ok else 'FAILS: the colour mode changed the curve training; stop and investigate'}**.",
           f"- **Help** (pooled bm PSNR up or LPIPS down beyond 2×, either set): {'; '.join(help_) or 'none'}.",
           f"- **Harm 1** (a decision scene's bm PSNR below −2× noise): {'; '.join(harm1) or 'none'}.",
           f"- **Harm 2** (pooled bm PSNR, SSIM or LPIPS worse beyond 2×): {'; '.join(harm2) or 'none'}.",
           f"- **Verdict** (pooled = five scenes; without shrub reported above): **{verdict}**.",
           f"- **Bike's hue** (LOM decides): LOM {fx(hl, 2)}, varying {fx(hv, 2)}; bike bm PSNR cost on "
           f"{', '.join(bike_cost) or 'no set'} -> **{hue}**.",
           f"- **Mechanism check** (LOM sat ratio of rung2idmix strictly between rung2id and rung2idlum): "
           f"{n_between} of 4 -> **{mech}**.",
           f"- **Preview predictions** (sign of mix − rgb, pseudo-target -> validation bm): {agree} of {len(pv_rows)} agree "
           f"(decide nothing)."]
    return book, dec


# ------------------------------------------------------------------ M6: Rung 3
def load_preview_predictions(path=PREVIEW_M6, sha256=PREVIEW_M6_SHA256, plan="plan 4.3") -> dict:
    """A preview's numbers.json (the predicted directions), only if its sha256 is the one logged before the batch
    (M6: 2026-11-27, "M6 step 3, test 5"; M6b: 2026-12-02, "M6b step 3"); otherwise stop."""
    if not path.exists():
        raise SystemExit(f"[rung2_ablation] {path} is missing: the pre-registered predictions ({plan}) are needed")
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if not sha256_matches(path, sha256):  # M7 7b: the logged CRLF bytes, also when a clone checked them out as LF
        raise SystemExit(f"[rung2_ablation] {path} has sha256 {sha}, not the logged {sha256}: the "
                         f"pre-registered predictions changed; stop and investigate")
    return {**json.loads(path.read_text()), "sha256": sha256}


def mechanism_rows(book, runs, scenes, seeds, arms, ds=("rung3",)):
    """Plan 4.1 harm 4 and 4.4 (as mode_h3): per arm (variant), the varying-set leak (the varying run against the same
    variant's LOM run, same seed), the s_k slope on u_k, the paired s RMSE, the s drift on each set; and per seed
    max |s_v - s_rung2id| on each set for every variant v in `ds`."""
    gains = json.loads((DATASET / "gains.json").read_text())["rows"]
    u_by = {sc: {r["view"]: r["u"] for r in gains if r["scene"] == sc} for sc in SCENES}
    ueff_by = {sc: {r["view"]: r["log2_ratio"] for r in gains if r["scene"] == sc} for sc in SCENES}
    mech = {}
    for v in arms:
        for sc in scenes:
            for s in seeds:
                rv, rl = runs[f"varying {v}"][(sc, s)], runs[f"LOM {v}"][(sc, s)]
                sv, sl = rv["state"], rl["state"]
                names = sv["view_names"]
                assert names == sl["view_names"], f"{sc} seed {s}: view order differs between the sets"
                u = np.array([u_by[sc][n] for n in names])
                ue = np.array([ueff_by[sc][n] for n in names])
                s_v, s_l = np.array(sv["s_final"]), np.array(sl["s_final"])
                rec = recovery_stats(s_v, s_l, u, ue)
                mech[(v, sc, s)] = {"pseudo_leak_paired": leak_stats(rv, rl, u_by[sc])["pseudo_leak_paired"],
                                    "slope": rec["slope"], "rmse_paired": rec["rmse_paired"],
                                    "drift_vexp": rmse_c(s_v - np.array(sv["s_init"])),
                                    "drift_lom": rmse_c(s_l - np.array(sl["s_init"]))}
    for v in ds:
        for sc in scenes:
            for s in seeds:
                for tag in ("LOM", "varying"):
                    a = np.array(runs[f"{tag} {v}"][(sc, s)]["state"]["s_final"])
                    b = np.array(runs[f"{tag} rung2id"][(sc, s)]["state"]["s_final"])
                    mech[(v, sc, s)][f"max_ds_vs_rung2id_{tag.lower()}"] = float(np.abs(a - b).max())
    mkeys = {"pseudo_leak_paired": 3, "slope": 3, "rmse_paired": 3, "drift_vexp": 4, "drift_lom": 4}
    extra = {"max_ds_vs_rung2id_lom": 4, "max_ds_vs_rung2id_varying": 4}  # the variants in ds only
    rows = []
    for g in book.G:
        for v in arms:
            keys = dict(mkeys, **(extra if v in ds else {}))
            row = {"scene": g, "arm": v, **({} if v in ds else {k: "–" for k in extra})}
            for k, nd in keys.items():
                x = np.array([np.mean([mech[(v, sc, s)][k] for sc in book.G[g]]) for s in seeds])
                row[k] = stat(x, nd)
                book.cells.append({"scene": g, "arm": v, "metric": k, **{f"seed{s}": float(y) for s, y in zip(seeds, x)}})
                book.numbers.setdefault("mechanism", {}).setdefault(g, {}).setdefault(v, {})[k] = x.tolist()
            rows.append(row)
    return rows


def consistency(runs, scenes, seeds, va, vb, decides=True):
    """Harm 3 (M6 D5): on LOM, the per-scene relative change of rel_l1_pseudo (va against vb; means over seeds) and its
    mean over the decision scenes; the five-scene pooled value is reported. Returns (table rows, numbers)."""
    rows, rel = [], {}
    for sc in scenes:
        ca, cb = (np.array([value(runs[f"LOM {v}"][(sc, s)], "rel_l1_pseudo") for s in seeds]) for v in (va, vb))
        rel[sc] = float(ca.mean() / cb.mean() - 1)
        rows.append({"scene": sc, va: stat(ca, 4), vb: stat(cb, 4), "relative change": f"{rel[sc]:+.1%}",
                     "decides": ("yes" if sc in H1_SCENES else "no (reported)") if decides else "no (context)"})
    dec_sc = [sc for sc in H1_SCENES if sc in rel]
    mean = float(np.mean([rel[sc] for sc in dec_sc]))
    pa, pb = (np.mean([np.mean([value(runs[f"LOM {v}"][(sc, s)], "rel_l1_pseudo") for s in seeds]) for sc in scenes])
              for v in (va, vb))
    rows.append({"scene": "decision-scene mean (decides)" if decides else "decision-scene mean", va: "", vb: "",
                 "relative change": f"{mean:+.1%}", "decides": f"harm if > +{CONS_HARM:.0%}"})
    rows.append({"scene": "five-scene pooled value (reported)", va: f"{pa:.4f}", vb: f"{pb:.4f}",
                 "relative change": f"{pa / pb - 1:+.1%}", "decides": "no"})
    return rows, {"relative_change": rel, "decision_mean": mean, "pooled_relative": float(pa / pb - 1)}


def signals(book, labs, cons_mean, leak, slope):
    """M6 4.1's help and harm signals for one contrast. labs = [(effect label, set name)] for LOM and the varying set;
    harm 3 from cons_mean; harm 4 from the tested arm's pooled leak and s_k slope. Returns (helps pooled, helps pooled
    without shrub, harms, verdict)."""
    help_, harm = [], []
    for lb, setname in labs:
        for g in ("pooled", "pooled_no_shrub"):
            bm, lp = book.eff(lb, g, "psnr_gtmean"), book.eff(lb, g, "lpips")
            if bm["real"] and bm["diff"] > 0:
                help_.append((g, f"{setname} {g} bm PSNR {fx(bm, 2)}"))
            if lp["real"] and lp["diff"] < 0:
                help_.append((g, f"{setname} {g} LPIPS {fx(lp, 4)}"))
        for sc in H1_SCENES:
            e = book.eff(lb, sc, "psnr_gtmean")
            if e["x_noise"] < -REAL:
                harm.append(f"1: {setname} {sc} bm PSNR {fx(e, 2)} below −2× noise")
        bm, lp = book.eff(lb, "pooled", "psnr_gtmean"), book.eff(lb, "pooled", "lpips")
        if bm["real"] and bm["diff"] < 0:
            harm.append(f"2: {setname} pooled bm PSNR {fx(bm, 2)}")
        if lp["real"] and lp["diff"] > 0:
            harm.append(f"2: {setname} pooled LPIPS {fx(lp, 4)}")
    if cons_mean > CONS_HARM:
        harm.append(f"3: LOM decision-scene mean consistency change {cons_mean:+.1%} > +{CONS_HARM:.0%}")
    if leak > LEAK_MAX:
        harm.append(f"4: varying pooled leak {leak:.3f} > {LEAK_MAX}")
    if not (SLOPE_RANGE[0] <= slope <= SLOPE_RANGE[1]):
        harm.append(f"4: varying pooled s_k slope {slope:.3f} outside {SLOPE_RANGE[0]} to {SLOPE_RANGE[1]}")
    helps = [t for g, t in help_ if g == "pooled"]
    helps_ns = [t for g, t in help_ if g == "pooled_no_shrub"]
    verdict = "mixed" if helps and harm else "helps" if helps else "hurts" if harm else "no effect"
    return helps, helps_ns, harm, verdict


def hue_reading(book, lom, var):
    """Bike's hue (M6 4.2, M6b 4.3) on one contrast: fixes, fixes at a cost or no fix."""
    hue_lom, hue_var = book.eff(lom, "bike", "hue_err_sat_deg"), book.eff(var, "bike", "hue_err_sat_deg")
    hue_ok = bool(hue_lom["real"] and hue_lom["diff"] < 0) and not bool(hue_var["real"] and hue_var["diff"] > 0)
    bike_cost = [f"{setname} bike bm PSNR {fx(book.eff(lb, 'bike', 'psnr_gtmean'), 2)}" for lb, setname in
                 ((lom, "LOM"), (var, "varying")) if book.eff(lb, "bike", "psnr_gtmean")["x_noise"] < -REAL]
    verdict = "fixes at a cost" if hue_ok and bike_cost else "fixes" if hue_ok else "no fix"
    return hue_lom, hue_var, bike_cost, verdict


def mechanism_check(book, pred, lom, col):
    """The photo-only predictions (M6 4.3, M6b 4.4) against LOM validation on one contrast. Returns (rows, reading)."""
    checks = []
    for sc, p in pred["predictions"]["saturation"].items():
        if p["prediction"] is None:
            continue
        e = book.eff(lom, sc, "sat_ratio")
        sign = 1 if p["prediction"] == "+" else -1
        state = ("holds" if e["real"] and sign * e["diff"] > 0 else "reversed" if e["real"] and sign * e["diff"] < 0
                 else "not detectable")
        checks.append({"check": f"{sc} saturation", "preview Δ": f"{p['delta']:+.4f}", "predicted": p["prediction"],
                       col: fx(e, 3), "result": state})
    for sc, p in pred["predictions"]["hue"].items():
        if p["prediction"] is None:
            continue
        e = book.eff(lom, sc, "hue_err_sat_deg")
        sign = -1 if p["prediction"] == "lower" else 1
        state = ("holds" if e["real"] and sign * e["diff"] > 0 else "reversed" if e["real"] and sign * e["diff"] < 0
                 else "not detectable")
        checks.append({"check": f"{sc} hue", "preview Δ": f"{p['delta_deg']:+.2f}°", "predicted": p["prediction"],
                       col: f"hue err {fx(e, 2)}", "result": state})
    states = [c["result"] for c in checks]
    reading = ("no prediction" if not checks else "not as predicted" if "reversed" in states
               else "as predicted" if all(s == "holds" for s in states) else "partly" if "holds" in states
               else "not as predicted")
    return checks, reading


def mode_rung3(a, book_args):
    """M6 (M6_rung3_plan.md section 4): rung3 - rung2id on LOM (results/rung3 vs results/rung2), the varying set (both in
    results/vexp) and over_exp (results/overexp, exploratory), detach alongside as context; the readings of 4.1-4.3 as
    pre-registered; mechanism, zone curves and curve losses reported (4.4); figures."""
    from rung2_headstart import curve_loss as headstart_curve_loss
    scenes, seeds = book_args
    pred = load_preview_predictions()
    sets = [("LOM", "lom", "low", RUNG3, RUNG2, RUNG0), ("varying", "vexp", "low", VEXP, VEXP, VEXP),
            ("over_exp", "lom", "over_exp", OVEREXP, OVEREXP, OVEREXP)]
    arms, ctx = [], []
    for tag, set_, exp, r3, r2, r0 in sets:
        arms += [arm(f"{tag} rung3", "rung3", [r3], set_, exp, ref=("rung2id", [r2])),
                 arm(f"{tag} rung2id", "rung2id", [r2], set_, exp)]
        ctx.append(arm(f"{tag} detach", "detach", [r0], set_, exp))
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms + ctx, *book_args)
    book = Book(runs, *book_args)
    keys = VAL + EXTRA + ["rel_l1_pseudo"]
    book.cell_rows("Validation and extras per arm (detach: context only)", [x["name"] for x in arms + ctx], keys)
    lab = {tag: f"{tag}: rung3 − rung2id" + (" (exploratory)" if tag == "over_exp" else "") for tag, *_ in sets}
    book.diff_rows("rung3 − rung2id, paired by seed (×noise, * = real above 2×)",
                   [(lab[tag], f"{tag} rung3", f"{tag} rung2id") for tag, *_ in sets], keys)
    book.diff_rows("Against detach, paired by seed (context, reported only)",
                   [(f"{tag}: {v} − detach", f"{tag} {v}", f"{tag} detach") for tag, *_ in sets
                    for v in ("rung3", "rung2id")], keys)
    lom, var, over = lab["LOM"], lab["varying"], lab["over_exp"]

    # harm 3 (D5): consistency on LOM, per-scene relative change of rel_l1_pseudo, mean over the decision scenes
    cons_rows, book.numbers["consistency"] = consistency(runs, scenes, seeds, "rung3", "rung2id")
    cons_mean = book.numbers["consistency"]["decision_mean"]
    book.tables["Harm signal 3 (D5): cross-view pseudo-target inconsistency on LOM (rel_l1_pseudo, mean over "
                "rescore/consistency.csv, shared reference depth; mean ± sd over seeds)"] = cons_rows

    # mechanism (harm 4 and 4.4)
    book.tables["Mechanism (plan 4.1 harm 4, 4.4): paired pseudo-target leak and s_k slope on u_k (varying set; leak "
                "pairs each varying run with the same arm's LOM run), paired s RMSE, s drift = rmse_c(s_final − s_init) "
                "on each set, and max |s_rung3 − s_rung2id| at the same seed"] = \
        mechanism_rows(book, runs, scenes, seeds, ("rung3", "rung2id"))

    # readings: H4 (4.1)
    leak = float(np.mean(book.numbers["mechanism"]["pooled"]["rung3"]["pseudo_leak_paired"]))
    slope = float(np.mean(book.numbers["mechanism"]["pooled"]["rung3"]["slope"]))
    helps, helps_ns, harm, h4 = signals(book, ((lom, "LOM"), (var, "varying")), cons_mean, leak, slope)

    # readings: bike's hue (4.2)
    hue_lom, hue_var, bike_cost, hue_verdict = hue_reading(book, lom, var)

    # readings: the mechanism check (4.3), against the logged predictions
    checks, mech43 = mechanism_check(book, pred, lom, "LOM val sat ratio, rung3 − rung2id")
    book.tables["Mechanism check (plan 4.3): the logged photo-only predictions against LOM validation"] = checks

    # reported only (4.4): zone curves, gamma, shares, curve losses; skipped in --selftest (rung2id has no zones)
    prev = {r["scene"]: r for r in pred["lom"]}
    if not a.selftest:
        zrows = []
        for sc in scenes:
            st3 = [runs["LOM rung3"][(sc, s)]["state"] for s in seeds]
            st2 = [runs["LOM rung2id"][(sc, s)]["state"] for s in seeds]
            Fz = np.mean([np.asarray(x["F_grid_zones"]) for x in st3], axis=0)
            F2 = np.mean([np.asarray(x["F_grid"]) for x in st2], axis=0)
            zrows.append({"scene": sc,
                          "rung3 F_sh (×255)": json.dumps([round(255 * float(Fz[0, b]), 1) for b in Z_LEVELS]),
                          "rung3 F_lit (×255)": json.dumps([round(255 * float(Fz[1, b]), 1) for b in Z_LEVELS]),
                          "rung2id F (×255)": json.dumps([round(255 * float(F2[b]), 1) for b in Z_LEVELS]),
                          "max |F_sh − F_lit|": f"{float(np.abs(Fz[0] - Fz[1]).max()):.3f}",
                          "γ rung3": stat([fnum(x["gamma"]) for x in st3], 4),
                          "γ rung2id": stat([fnum(x["gamma"]) for x in st2], 4),
                          "zone shares (shadow, lit)": json.dumps(np.round(np.mean(st3[0]["zone_shares"], 0), 3).tolist()),
                          "chromatic lit share hard / soft (preview)":
                              f"{prev[sc]['chroma_lit_hard']:.2f} / {prev[sc]['chroma_lit_soft']:.2f}"})
            book.numbers.setdefault("zone_curves", {})[sc] = {"F_zones_mean": Fz.tolist(), "F_rung2id_mean": F2.tolist()}
        book.tables["Zone curves on LOM at grid levels b = 1, 2, 4, 8, 16, 32, 64 (mean over seeds; reported only)"] = zrows
    lrows = []
    for sc in scenes:
        l3 = [headstart_curve_loss(runs["LOM rung3"][(sc, s)]["dir"]) for s in seeds]
        l2 = [headstart_curve_loss(runs["LOM rung2id"][(sc, s)]["dir"]) for s in seeds]
        lrows.append({"scene": sc, "rung3, last 10 logged hist_loss": stat(l3, 5), "rung2id, same": stat(l2, 5),
                      "preview all-view objective rung3": f"{prev[sc]['objective_rung3']:.5f}",
                      "preview all-view objective rung2id": f"{prev[sc]['objective_rung2id']:.5f}"})
    book.tables["Curve loss at 10k (plan 4.4; different objectives, reported side by side)"] = lrows

    figures_rung3(a, book, runs, pred, scenes, seeds, lom)

    book.numbers["m6"] = {"h4": h4, "help": helps, "help_pooled_no_shrub": helps_ns, "harm": harm, "pooled_leak": leak,
                          "pooled_slope": slope, "consistency_decision_mean": cons_mean, "bike_hue": hue_verdict,
                          "bike_hue_lom": hue_lom, "bike_hue_varying": hue_var, "bike_cost": bike_cost,
                          "mechanism_4_3": mech43, "checks_4_3": checks, "preview_sha256": pred["sha256"]}
    ob, obn = book.eff(over, "pooled", "psnr_gtmean"), book.eff(over, "pooled_no_shrub", "psnr_gtmean")
    dec = [f"- **Pre-registered predictions** (`{PREVIEW_M6.relative_to(RESULTS.parent)}`): sha256 {pred['sha256']} = the "
           f"value logged before the batch.",
           f"- **Help signals (pooled):** {'; '.join(helps) or 'none'}. Pooled without shrub: {'; '.join(helps_ns) or 'none'}"
           f"{'' if bool(helps) == bool(helps_ns) else ' -> **differs from pooled**'}.",
           f"- **Harm signals:** {'; '.join(harm) or 'none'} (consistency: decision-scene mean {cons_mean:+.1%}, limit "
           f"+{CONS_HARM:.0%}; varying pooled leak {leak:.3f}, limit {LEAK_MAX}; pooled s_k slope {slope:.3f}, range "
           f"{SLOPE_RANGE[0]} to {SLOPE_RANGE[1]}).",
           f"- **H4 (plan 4.1):** **{h4}**.",
           f"- **Bike's hue (plan 4.2):** LOM {fx(hue_lom, 2)}, varying {fx(hue_var, 2)}; bike bm PSNR cost: "
           f"{'; '.join(bike_cost) or 'none'} -> **{hue_verdict}**.",
           f"- **Mechanism check (plan 4.3):** " + ("; ".join(f"{c['check']}: {c['result']}" for c in checks) or "no check")
           + f" -> **{mech43}**.",
           f"- **Overexposure (exploratory; cannot change H1-over):** pooled bm PSNR {fx(ob, 2)} (without shrub "
           f"{fx(obn, 2)})."]
    return book, dec


def figures_rung3(a, book, runs, pred, scenes, seeds, lom):
    """The plan section 7 figures: zone curves per scene, bike's view 29, validation saturation change against the
    preview's predicted change. The first two need Rung 3 runs, so --selftest skips them."""
    import imageio.v2 as imageio
    import matplotlib.pyplot as plt
    from rung0_analyze import INK, MUTED, SERIES, savefig
    figs = a.out_dir / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    if not a.selftest:
        fig, axes = plt.subplots(2, len(scenes), figsize=(3.4 * len(scenes), 6.6), squeeze=False)
        x = np.linspace(0, 1, 255)
        for j, sc in enumerate(scenes):
            zc = book.numbers["zone_curves"][sc]
            Fz, F2 = np.asarray(zc["F_zones_mean"]), np.asarray(zc["F_rung2id_mean"])
            for i, xmax in enumerate((1.0, 64 / 254)):
                ax, k = axes[i, j], x <= xmax + 1e-9
                ax.plot(x[k], x[k], color=MUTED, lw=1.0, ls="--", label="identity")
                ax.plot(x[k], F2[k], color=INK, lw=2.0, label="rung2id F")
                ax.plot(x[k], Fz[0][k], color=SERIES[0], lw=1.6, label="rung3 F_sh (shadow)")
                ax.plot(x[k], Fz[1][k], color=SERIES[1], lw=1.6, label="rung3 F_lit (lit)")
                ax.set_title(sc + ("" if i == 0 else " (dark end)"))
                ax.set_xlabel("input x")
        h, lab = axes[0, 0].get_legend_handles_labels()
        fig.legend(h, lab, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.0))
        savefig(fig, "zone_curves_lom", figs)
        if "bike" in scenes:
            d3, d2 = runs["LOM rung3"][("bike", seeds[0])]["dir"] / "rescore", runs["LOM rung2id"][("bike", seeds[0])]["dir"] / "rescore"
            f3, f2, fw = (d3 / f"example_{BIKE_VIEW}_in_pseudo_render_gt.png", d2 / f"example_{BIKE_VIEW}_in_pseudo_render_gt.png",
                          d3 / f"example_{BIKE_VIEW}_wlit.png")
            if f3.exists() and f2.exists() and fw.exists():
                e3, e2, ew = imageio.imread(f3), imageio.imread(f2), imageio.imread(fw)
                p4, p3 = e3.shape[1] // 4, ew.shape[1] // 3
                panels = [ew[:, :p3], ew[:, p3:2 * p3], e2[:, p4:2 * p4], e3[:, p4:2 * p4], e3[:, 3 * p4:]]
                imageio.imwrite(figs / f"bike_{BIKE_VIEW}_input_wlit_rung2id_rung3_gt.png", np.concatenate(panels, axis=1))
    fig, ax = plt.subplots(figsize=(5.2, 4))
    for j, (sc, p) in enumerate(pred["predictions"]["saturation"].items()):
        e = book.eff(lom, sc, "sat_ratio")
        ax.errorbar(p["delta"], e["diff"], yerr=REAL * e["noise"], fmt="o", color=SERIES[j % len(SERIES)], label=sc,
                    capsize=3)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("preview: Δ mean pseudo-target saturation, chromatic pixels")
    ax.set_ylabel("LOM validation: Δ saturation ratio (±2× noise)")
    ax.set_title("rung3 − rung2id: predicted vs measured")
    ax.legend(fontsize=8)
    savefig(fig, "saturation_predicted_vs_measured", figs)


# ------------------------------------------------------------------ M6b: Rung 3b
def zone_F(state):
    """A run's two zone curves on the 255-bin grid, [2, 255]. A one-curve run (rung2id, read as rung3b or rung3bt in
    --selftest) gives its F twice."""
    if "F_grid_zones" in state:
        return np.asarray(state["F_grid_zones"], float)
    F = np.asarray(state["F_grid"], float)
    return np.stack([F, F])


def interaction(book, tag, k, g):
    """H4c's interaction I = L_a - L_z, per seed rung3b - rung3bt - rung3 + rung2id, mean over seeds; noise = sqrt(half
    the sum of the four arms' seed variances) (pre-registered 2026-12-02, "M6b step 1")."""
    x = {v: book.vals(f"{tag} {v}", k, g) for v in M6B_ARMS}
    d = x["rung3b"] - x["rung3bt"] - x["rung3"] + x["rung2id"]
    noise = float(np.sqrt(0.5 * sum(np.var(x[v], ddof=1) for v in M6B_ARMS)))
    m = float(d.mean())
    return {"diff": m, "diff_sd": float(d.std(ddof=1)), "noise": noise,
            "x_noise": m / noise if noise > 0 else float("nan"), "real": bool(noise > 0 and abs(m) > REAL * noise),
            "n": int(len(d))}


def med_range(x, nd=2):
    x = np.asarray(x, float)
    return f"{np.median(x):.{nd}f} ({x.min():.{nd}f}–{x.max():.{nd}f})"


def mode_rung3b(a, book_args):
    """M6b (M6b_rung3b_plan.md sections 4 and 7): the 2x2 {tied, free} x {zone, anchored} on LOM and the varying set
    (rung2id, rung3, rung3bt, rung3b), over_exp exploratory (rung3b, rung3, rung2id; no tied control), detach as
    context. H4b on L_a = rung3b - rung3bt with M6's help and harm signals; H4c on R' = 1 - L_a / L_z and the
    interaction with its four-arm noise; bike's hue and the 4.4 mechanism check on L_a; everything else reported."""
    from rung2_headstart import curve_loss as headstart_curve_loss
    scenes, seeds = book_args
    pred = load_preview_predictions(PREVIEW_M6B, PREVIEW_M6B_SHA256, "M6b plan 4.4")
    pred6 = load_preview_predictions()  # M6's preview (rung3's objective), hash-checked as in --mode rung3
    m6 = json.loads(M6_SUMMARY.read_text())
    sets = [("LOM", "lom", "low", {"rung3b": RUNG3B, "rung3bt": RUNG3B, "rung3": RUNG3, "rung2id": RUNG2,
                                    "detach": RUNG0}),
            ("varying", "vexp", "low", {v: VEXP for v in (*M6B_ARMS, "detach")}),
            ("over_exp", "lom", "over_exp", {v: OVEREXP for v in ("rung3b", "rung3", "rung2id", "detach")})]
    arms, ctx = [], []
    for tag, set_, exp, roots in sets:
        for v in M6B_ARMS:
            if v in roots:
                ref = ("rung2id", [roots["rung2id"]]) if v in ("rung3b", "rung3bt") else None
                arms.append(arm(f"{tag} {v}", v, [roots[v]], set_, exp, ref=ref))
        ctx.append(arm(f"{tag} detach", "detach", [roots["detach"]], set_, exp))
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms + ctx, *book_args)
    book = Book(runs, *book_args)
    keys = VAL + EXTRA + ["rel_l1_pseudo"]
    book.cell_rows("Validation and extras per arm (detach: context only)", [x["name"] for x in arms + ctx], keys)

    # the contrasts (section 4): L_a (H4b), L_z (M6's H4), A, and rung3b against the base and against M6
    C = {"L_a": ("rung3b", "rung3bt", "L_a = rung3b − rung3bt (H4b)"),
         "L_z": ("rung3", "rung2id", "L_z = rung3 − rung2id (M6)"),
         "A": ("rung3bt", "rung2id", "A = rung3bt − rung2id"),
         "3b-2id": ("rung3b", "rung2id", "rung3b − rung2id"),
         "3b-3": ("rung3b", "rung3", "rung3b − rung3")}
    lab, pairs = {}, []
    for tag, *_, roots in sets:
        for c, (va, vb, text) in C.items():
            if va in roots and vb in roots:
                lab[(tag, c)] = f"{tag}: {text}" + (" (exploratory)" if tag == "over_exp" else "")
                pairs.append((lab[(tag, c)], f"{tag} {va}", f"{tag} {vb}"))
    book.diff_rows("The 2×2 contrasts, paired by seed (×noise, * = real above 2×)", pairs, keys)
    book.diff_rows("Against detach, paired by seed (context, reported only)",
                   [(f"{tag}: {v} − detach", f"{tag} {v}", f"{tag} detach") for tag, *_, roots in sets
                    for v in ("rung3b", "rung3bt") if v in roots], keys)

    # built-in check: L_z uses M6's runs and pairing, so it must equal M6's protected summary
    m6lab = {"LOM": "LOM: rung3 − rung2id", "varying": "varying: rung3 − rung2id",
             "over_exp": "over_exp: rung3 − rung2id (exploratory)"}
    lz_gap, lz_ok = float("nan"), None
    if seeds == [0, 1, 2]:
        gs = list(scenes) + (["pooled", "pooled_no_shrub"] if scenes == SCENES else [])
        lz_gap = max(abs(book.eff(lab[(tag, "L_z")], g, k)[q] - m6["effects"][m6lab[tag]][g][k][q])
                     for tag, *_ in sets for g in gs for k in VAL for q in ("diff", "noise"))
        lz_ok = bool(lz_gap <= LZ_TOL)
    book.numbers["lz_check"] = {"max_gap": lz_gap, "ok": lz_ok, "tolerance": LZ_TOL, "source": str(M6_SUMMARY)}

    # mechanism (harm 4 and 4.5): every arm, with max |s - s_rung2id| for the three Rung 3 arms
    book.tables["Mechanism (plan 4.1 harm 4, 4.5): paired pseudo-target leak and s_k slope on u_k (varying set; leak "
                "pairs each varying run with the same arm's LOM run), paired s RMSE, s drift = rmse_c(s_final − s_init) "
                "on each set, and max |s − s_rung2id| at the same seed"] = \
        mechanism_rows(book, runs, scenes, seeds, M6B_ARMS, ds=("rung3b", "rung3bt", "rung3"))
    mech = book.numbers["mechanism"]["pooled"]
    leak = {v: float(np.mean(mech[v]["pseudo_leak_paired"])) for v in M6B_ARMS}
    slope = {v: float(np.mean(mech[v]["slope"])) for v in M6B_ARMS}

    # harm 3 (M6 D5): decides for L_a (rung3b against rung3bt); the other contrasts as context
    cons = {}
    for c in ("L_a", "L_z", "A", "3b-2id"):
        va, vb, text = C[c]
        rows, cons[c] = consistency(runs, scenes, seeds, va, vb, decides=c == "L_a")
        if c == "L_a":
            book.tables["Harm signal 3 for H4b (D5 of M6): cross-view pseudo-target inconsistency on LOM, rung3b "
                        "against rung3bt (rel_l1_pseudo, mean over rescore/consistency.csv, shared reference depth; "
                        "mean ± sd over seeds)"] = rows
    book.tables["Harm signal 3 per contrast (relative change of rel_l1_pseudo on LOM; only L_a decides)"] = [
        {"contrast": C[c][2], **{sc: f"{cons[c]['relative_change'][sc]:+.1%}" for sc in scenes},
         "decision-scene mean": f"{cons[c]['decision_mean']:+.1%}", "five-scene pooled": f"{cons[c]['pooled_relative']:+.1%}"}
        for c in cons]
    book.numbers["consistency"] = cons

    # readings: H4b (4.1) on L_a; the same signals for A and rung3b - rung2id as context (4.5)
    sig = {c: signals(book, ((lab[("LOM", c)], "LOM"), (lab[("varying", c)], "varying")), cons[c]["decision_mean"],
                      leak[v], slope[v])
           for c, v in (("L_a", "rung3b"), ("A", "rung3bt"), ("3b-2id", "rung3b"))}
    helps, helps_ns, harm, h4b = sig["L_a"]

    # curves, gamma, beta, shares and split per set (4.5); a one-curve run (selftest) gives split 0 and no beta
    curves, crows, srows, beta_gap = {}, [], [], 0.0
    for tag in ("LOM", "varying"):
        for sc in scenes:
            st = {v: [runs[f"{tag} {v}"][(sc, s)]["state"] for s in seeds] for v in M6B_ARMS}
            Fm = {v: np.mean([zone_F(x) for x in st[v]], axis=0) for v in M6B_ARMS}
            split = {v: float(np.abs(Fm[v][0] - Fm[v][1]).max()) for v in M6B_ARMS}
            betas = [np.asarray(x["zone_betas"], float) for v in ("rung3b", "rung3bt") for x in st[v]
                     if x.get("zone_betas") is not None]
            if betas:  # beta depends on the photos only: identical across seeds and both anchored arms
                beta_gap = max(beta_gap, *(float(np.abs(b - betas[0]).max()) for b in betas))
            shares = st["rung3b"][0].get("zone_shares") or st["rung3"][0]["zone_shares"]
            curves.setdefault(tag, {})[sc] = {v: Fm[v].tolist() for v in M6B_ARMS}
            book.numbers.setdefault("curve_stats", {}).setdefault(tag, {})[sc] = {
                "split": split, "max_F_rung3bt_minus_rung2id": float(np.abs(Fm["rung3bt"][0] - Fm["rung2id"][0]).max()),
                "gamma": {v: [fnum(x["gamma"]) for x in st[v]] for v in M6B_ARMS},
                "betas": betas[0].tolist() if betas else None}
            lv = lambda F: json.dumps([round(255 * float(F[b]), 1) for b in Z_LEVELS])  # noqa: E731
            crows.append({"set": tag, "scene": sc, "rung3b F_sh": lv(Fm["rung3b"][0]), "rung3b F_lit": lv(Fm["rung3b"][1]),
                          "rung3bt F": lv(Fm["rung3bt"][0]), "rung3 F_sh": lv(Fm["rung3"][0]),
                          "rung3 F_lit": lv(Fm["rung3"][1]), "rung2id F": lv(Fm["rung2id"][0])})
            srows.append({"set": tag, "scene": sc, "split rung3b": f"{split['rung3b']:.3f}",
                          "split rung3": f"{split['rung3']:.3f}", "split rung3bt": f"{split['rung3bt']:.3f}",
                          "max abs(F_rung3bt − F_rung2id)":
                              f"{book.numbers['curve_stats'][tag][sc]['max_F_rung3bt_minus_rung2id']:.3f}",
                          **{f"γ {v}": stat([fnum(x["gamma"]) for x in st[v]], 4) for v in M6B_ARMS},
                          "β_sh median (range)": med_range(betas[0][:, 0]) if betas else "n/a",
                          "β_lit median (range)": med_range(betas[0][:, 1]) if betas else "n/a",
                          "zone shares (shadow, lit)": json.dumps(np.round(np.mean(shares, 0), 3).tolist())})
    book.numbers["zone_curves"] = curves
    book.numbers["beta_check"] = {"max_gap": beta_gap}
    book.tables["Curves at grid levels b = 1, 2, 4, 8, 16, 32, 64 (×255; mean over seeds; reported only)"] = crows
    book.tables["Curve split (max |F_sh − F_lit| of the seed-mean curves), γ, β (photo-only; identical across seeds and "
                f"both anchored arms: max |Δβ| {beta_gap:.1e}) and zone shares (reported only)"] = srows

    # readings: H4c (4.2), on pooled bm PSNR per set; the interaction for every metric reported
    inter = {}
    for tag in ("LOM", "varying"):
        for g in book.G:
            for k in VAL:
                inter[(tag, g, k)] = e = interaction(book, tag, k, g)
                book.effects.append({"scene": g, "comparison": f"{tag}: I = L_a − L_z (four-arm noise)", "metric": k, **e})
                book.numbers.setdefault("interaction", {}).setdefault(tag, {}).setdefault(g, {})[k] = e

    def ratios(tag, g, k="psnr_gtmean"):
        """R' = 1 - L_a / L_z and R (as first drafted) = (rung3b - rung3) / (rung2id - rung3)."""
        la, lz = book.eff(lab[(tag, "L_a")], g, k)["diff"], book.eff(lab[(tag, "L_z")], g, k)["diff"]
        d3 = book.eff(lab[(tag, "3b-3")], g, k)["diff"]
        return (1 - la / lz, d3 / -lz) if lz != 0 else (float("nan"), float("nan"))

    prev = {r["scene"]: r for r in pred["lom"]}
    hrows = []
    for tag in ("LOM", "varying"):
        for g in book.G:
            rp, r = ratios(tag, g)
            row = {"set": tag, "scene": g, "L_z (M6)": fx(book.eff(lab[(tag, "L_z")], g, "psnr_gtmean"), 2),
                   "L_a (H4b)": fx(book.eff(lab[(tag, "L_a")], g, "psnr_gtmean"), 2),
                   "A": fx(book.eff(lab[(tag, "A")], g, "psnr_gtmean"), 2),
                   "I = L_a − L_z (four-arm noise)": fx(inter[(tag, g, "psnr_gtmean")], 2),
                   "R′ = 1 − L_a/L_z": f"{rp:+.3f}", "R (first draft)": f"{r:+.3f}"}
            if g in curves[tag]:
                cs = book.numbers["curve_stats"][tag][g]["split"]
                row["split rung3 / rung3b"] = f"{cs['rung3']:.3f} / {cs['rung3b']:.3f}"
            else:
                row["split rung3 / rung3b"] = ""
            row["photo-only Δratio rung3 − rung2id / rung3b − rung3bt"] = (
                f"{prev[g]['ratio_3_minus_2id']:+.3f} / {prev[g]['ratio_3b_minus_3bt']:+.3f}"
                if tag == "LOM" and g in prev else "")
            hrows.append(row)
            book.numbers.setdefault("ratios", {}).setdefault(tag, {})[g] = {"R_prime": rp, "R": r}
    book.tables["H4c (plan 4.2) on bm PSNR, per set and scene: the 2×2 effects, the interaction with its four-arm noise "
                "(sqrt of half the sum of the four seed variances), R′ (decides, pooled) and R (first draft, reported); "
                "split and the preview's contrast effects (LOM) alongside"] = hrows
    book.tables["Interaction I = L_a − L_z for every metric (four-arm noise; reported)"] = [
        {"set": tag, "scene": g, **{NAME[k]: fx(inter[(tag, g, k)], ND[k]) for k in VAL}}
        for tag in ("LOM", "varying") for g in book.G]

    manip_failed = any("manipulation" in r for r in pred.get("stop_reasons", []))

    def h4c_verdict(g):
        es = [inter[(t, g, "psnr_gtmean")] for t in ("LOM", "varying")]
        rps = [ratios(t, g)[0] for t in ("LOM", "varying")]
        up = [bool(e["x_noise"] > REAL) for e in es]
        if manip_failed:
            return "not testable"
        if all(up) and all(np.isfinite(r) and r >= R_PRIME_MIN for r in rps):
            return "explained"
        if any(up):
            return "partly explained"
        return "not explained (worse)" if all(e["x_noise"] < -REAL for e in es) else "not explained"

    h4c, h4c_ns = h4c_verdict("pooled"), h4c_verdict("pooled_no_shrub")

    # readings: bike's hue (4.3) and the mechanism check (4.4), both on L_a
    la_lom, la_var = lab[("LOM", "L_a")], lab[("varying", "L_a")]
    hue_lom, hue_var, bike_cost, hue_verdict = hue_reading(book, la_lom, la_var)
    checks, mech44 = mechanism_check(book, pred, la_lom, "LOM val sat ratio, rung3b − rung3bt")
    book.tables["Mechanism check (plan 4.4): the logged photo-only predictions (rung3b − rung3bt) against LOM "
                "validation"] = checks

    # reported only (4.5): contrast (preview) next to the GT ratios of M6, and curve losses
    book.tables["Lit/shadow brightness ratio of the pseudo-targets (photo-only previews; LOM; GT from M6_results.md "
                "section 2, post hoc, no GT read here) next to the measured bm PSNR effects"] = [
        {"scene": sc, "photo": f"{prev[sc]['photo_lit_over_sh']:.3f}", "GT (M6)": f"{GT_RATIO_M6[sc]:.2f}",
         "rung2id": f"{prev[sc]['rung2id_lit_over_sh']:.3f}", "rung3": f"{prev[sc]['rung3_lit_over_sh']:.3f}",
         "rung3bt": f"{prev[sc]['rung3bt_lit_over_sh']:.3f}", "rung3b": f"{prev[sc]['rung3b_lit_over_sh']:.3f}",
         "L_z bm PSNR": fx(book.eff(lab[("LOM", "L_z")], sc, "psnr_gtmean"), 2),
         "L_a bm PSNR": fx(book.eff(la_lom, sc, "psnr_gtmean"), 2)} for sc in scenes]
    prev6 = {r["scene"]: r for r in pred6["lom"]}
    book.tables["Curve loss at 10k (LOM; last 10 logged hist_loss of each run, and the previews' all-view objectives; "
                "different objectives, side by side)"] = [
        {"scene": sc, **{f"{v}, runs": stat([headstart_curve_loss(runs[f"LOM {v}"][(sc, s)]["dir"]) for s in seeds], 5)
                         for v in M6B_ARMS},
         **{f"{v}, preview": f"{prev[sc][f'objective_{v}']:.5f}" for v in ("rung3b", "rung3bt", "rung2id")},
         "rung3, M6 preview": f"{prev6[sc]['objective_rung3']:.5f}"} for sc in scenes]

    # selftest: rung3b and rung3bt are rung2id's runs, so L_a, A and rung3b - rung2id are 0, R' = 1 and I = -L_z
    if a.selftest:
        bad = [f"{lab[(t, c)]} {g} {k}: {book.eff(lab[(t, c)], g, k)['diff']!r}"
               for c in ("L_a", "A", "3b-2id") for t, *_ in sets if (t, c) in lab for g in book.G for k in keys
               if np.isfinite(book.eff(lab[(t, c)], g, k)["diff"]) and book.eff(lab[(t, c)], g, k)["diff"] != 0.0]
        bad += [f"{t} {g}: R′ {ratios(t, g)[0]!r}" for t in ("LOM", "varying") for g in book.G if ratios(t, g)[0] != 1.0]
        bad += [f"{t} {g}: I + L_z = {inter[(t, g, 'psnr_gtmean')]['diff'] + book.eff(lab[(t, 'L_z')], g, 'psnr_gtmean')['diff']!r}"
                for t in ("LOM", "varying") for g in book.G
                if abs(inter[(t, g, "psnr_gtmean")]["diff"] + book.eff(lab[(t, "L_z")], g, "psnr_gtmean")["diff"]) > 1e-12]
        if bad:
            raise SystemExit("[rung2_ablation] selftest FAILS:\n  " + "\n  ".join(bad[:20]))

    figures_rung3b(a, book, runs, pred, scenes, seeds, lab)

    over = {c: book.eff(lab[("over_exp", c)], "pooled", "psnr_gtmean") for c in ("3b-2id", "3b-3")}
    over_ns = {c: book.eff(lab[("over_exp", c)], "pooled_no_shrub", "psnr_gtmean") for c in ("3b-2id", "3b-3")}
    h4c_q = {t: {"L_z": book.eff(lab[(t, "L_z")], "pooled", "psnr_gtmean"),
                 "L_a": book.eff(lab[(t, "L_a")], "pooled", "psnr_gtmean"),
                 "I": inter[(t, "pooled", "psnr_gtmean")], "R_prime": ratios(t, "pooled")[0], "R": ratios(t, "pooled")[1],
                 "R_prime_no_shrub": ratios(t, "pooled_no_shrub")[0]} for t in ("LOM", "varying")}
    book.numbers["m6b"] = {"h4b": h4b, "help": helps, "help_pooled_no_shrub": helps_ns, "harm": harm,
                           "pooled_leak": leak, "pooled_slope": slope,
                           "consistency_decision_mean": cons["L_a"]["decision_mean"],
                           "h4c": h4c, "h4c_pooled_no_shrub": h4c_ns, "h4c_quantities": h4c_q,
                           "context_signals": {c: {"verdict": sig[c][3], "help": sig[c][0], "harm": sig[c][2]}
                                               for c in ("A", "3b-2id")},
                           "bike_hue": hue_verdict, "bike_hue_lom": hue_lom, "bike_hue_varying": hue_var,
                           "bike_cost": bike_cost, "mechanism_4_4": mech44, "checks_4_4": checks,
                           "over_exp": {"pooled": over, "pooled_no_shrub": over_ns},
                           "lz_check_ok": lz_ok, "preview_sha256": pred["sha256"], "selftest_passed": bool(a.selftest)}
    q = h4c_q
    lz_msg = "passes" if lz_ok else "FAILS: the M6 arms read here differ from M6's summary; stop and investigate"
    dec = [f"- **Pre-registered predictions** (`{PREVIEW_M6B.relative_to(RESULTS.parent)}`): sha256 {pred['sha256']} = the "
           f"value logged before the batch; preview verdict: {pred['verdict']}.",
           f"- **Built-in check** (L_z here against M6's protected summary, same runs and pairing; effects and noises): "
           + (f"max |Δ| {lz_gap:.1e} -> **{lz_msg}**." if lz_ok is not None else "not run (needs seeds 0–2)."),
           f"- **H4b (plan 4.1), L_a = rung3b − rung3bt:** help signals (pooled): {'; '.join(helps) or 'none'}. Pooled "
           f"without shrub: {'; '.join(helps_ns) or 'none'}{'' if bool(helps) == bool(helps_ns) else ' -> **differs from pooled**'}. "
           f"Harm signals: {'; '.join(harm) or 'none'} (consistency: decision-scene mean {cons['L_a']['decision_mean']:+.1%}, "
           f"limit +{CONS_HARM:.0%}; rung3b's varying pooled leak {leak['rung3b']:.3f}, limit {LEAK_MAX}; pooled s_k slope "
           f"{slope['rung3b']:.3f}, range {SLOPE_RANGE[0]} to {SLOPE_RANGE[1]}) -> **{h4b}**."]
    for t in ("LOM", "varying"):
        dec.append(f"- **H4c quantities, {t}** (pooled bm PSNR): L_z {fx(q[t]['L_z'], 2)}, L_a {fx(q[t]['L_a'], 2)}, "
                   f"I = L_a − L_z {fx(q[t]['I'], 2)} (four-arm noise {q[t]['I']['noise']:.3f} dB), R′ {q[t]['R_prime']:+.3f} "
                   f"(without shrub {q[t]['R_prime_no_shrub']:+.3f}).")
    dec += [f"- **H4c (plan 4.2):** **{h4c}** (explained: on both sets I > 2× noise and R′ ≥ {R_PRIME_MIN}; partly: I > 2× "
            f"on one set; not explained: neither). Pooled without shrub: {h4c_ns}"
            f"{'' if h4c == h4c_ns else ' -> **differs from pooled**'}.",
            f"- **Reported, not decided (4.5):** R as first drafted, (rung3b − rung3)/(rung2id − rung3) on pooled bm PSNR: "
            f"LOM {q['LOM']['R']:+.3f}, varying {q['varying']['R']:+.3f}. A = rung3bt − rung2id, pooled bm PSNR: LOM "
            f"{fx(book.eff(lab[('LOM', 'A')], 'pooled', 'psnr_gtmean'), 2)}, varying "
            f"{fx(book.eff(lab[('varying', 'A')], 'pooled', 'psnr_gtmean'), 2)}; M6's signals on A -> {sig['A'][3]}. "
            f"rung3b − rung2id: LOM {fx(book.eff(lab[('LOM', '3b-2id')], 'pooled', 'psnr_gtmean'), 2)}, varying "
            f"{fx(book.eff(lab[('varying', '3b-2id')], 'pooled', 'psnr_gtmean'), 2)}; M6's signals -> {sig['3b-2id'][3]}.",
            f"- **Bike's hue (plan 4.3), on L_a:** LOM {fx(hue_lom, 2)}, varying {fx(hue_var, 2)}; bike bm PSNR cost "
            f"(L_a): {'; '.join(bike_cost) or 'none'} -> **{hue_verdict}**. Reported: LOM hue error rung3b − rung2id "
            f"{fx(book.eff(lab[('LOM', '3b-2id')], 'bike', 'hue_err_sat_deg'), 2)}, rung3b − rung3 "
            f"{fx(book.eff(lab[('LOM', '3b-3')], 'bike', 'hue_err_sat_deg'), 2)}.",
            f"- **Mechanism check (plan 4.4), on L_a:** "
            + ("; ".join(f"{c['check']}: {c['result']}" for c in checks) or "no check") + f" -> **{mech44}**.",
            f"- **Overexposure (exploratory; no tied control, so not attributed to locality):** pooled bm PSNR "
            f"rung3b − rung2id {fx(over['3b-2id'], 2)} (without shrub {fx(over_ns['3b-2id'], 2)}); rung3b − rung3 "
            f"{fx(over['3b-3'], 2)} (without shrub {fx(over_ns['3b-3'], 2)})."]
    if a.selftest:
        dec.append("- **Selftest passes:** every effect of L_a, A and rung3b − rung2id is exactly 0; R′ = 1 and "
                   "I = −L_z on both sets, per scene and pooled.")
    return book, dec


def figures_rung3b(a, book, runs, pred, scenes, seeds, lab):
    """Plan section 7's figures: the curves per scene (LOM), the lit/shadow ratios, bike's view 29, the 2×2 bars and
    the 4.4 check. Colour follows the arm: rung3b blue, rung3 orange, rung3bt green, rung2id ink; dashes = lit zone."""
    import imageio.v2 as imageio
    import matplotlib.pyplot as plt
    from rung0_analyze import INK, INK2, MUTED, SERIES, SURFACE, savefig
    col = {"rung3b": SERIES[0], "rung3": SERIES[1], "rung3bt": SERIES[2], "rung2id": INK}
    figs = a.out_dir / "figures"
    figs.mkdir(parents=True, exist_ok=True)

    # 1. curves (LOM; full range and dark end)
    fig, axes = plt.subplots(2, len(scenes), figsize=(3.4 * len(scenes), 6.6), squeeze=False)
    x = np.linspace(0, 1, 255)
    for j, sc in enumerate(scenes):
        F = {v: np.asarray(m) for v, m in book.numbers["zone_curves"]["LOM"][sc].items()}
        for i, xmax in enumerate((1.0, 64 / 254)):
            ax, k = axes[i, j], x <= xmax + 1e-9
            ax.plot(x[k], x[k], color=MUTED, lw=1.0, ls=":", label="identity")
            ax.plot(x[k], F["rung2id"][0][k], color=col["rung2id"], lw=2.0, label="rung2id F")
            ax.plot(x[k], F["rung3"][0][k], color=col["rung3"], lw=1.2, label="rung3 F_sh (M6)")
            ax.plot(x[k], F["rung3"][1][k], color=col["rung3"], lw=1.2, ls="--", label="rung3 F_lit (M6)")
            ax.plot(x[k], F["rung3bt"][0][k], color=col["rung3bt"], lw=1.6, label="rung3bt F (tied)")
            ax.plot(x[k], F["rung3b"][0][k], color=col["rung3b"], lw=1.6, label="rung3b F_sh")
            ax.plot(x[k], F["rung3b"][1][k], color=col["rung3b"], lw=1.6, ls="--", label="rung3b F_lit")
            ax.set_title(sc + ("" if i == 0 else " (dark end)"))
            if i == 1:
                ax.set_xlabel("input x")
    fig.subplots_adjust(hspace=0.3)
    h, lb = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.0))
    savefig(fig, "curves_lom_m6b", figs)

    # 2. lit/shadow ratio of the pseudo-targets (previews), GT from M6 (post hoc)
    prev = {r["scene"]: r for r in pred["lom"]}
    src = [("photo", lambda sc: prev[sc]["photo_lit_over_sh"], MUTED, "s"),
           ("GT (M6, post hoc)", lambda sc: GT_RATIO_M6[sc], SERIES[3], "D"),
           ("rung2id", lambda sc: prev[sc]["rung2id_lit_over_sh"], col["rung2id"], "o"),
           ("rung3 (M6)", lambda sc: prev[sc]["rung3_lit_over_sh"], col["rung3"], "o"),
           ("rung3bt", lambda sc: prev[sc]["rung3bt_lit_over_sh"], col["rung3bt"], "o"),
           ("rung3b", lambda sc: prev[sc]["rung3b_lit_over_sh"], col["rung3b"], "o")]
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    for i, (name, fn, c, m) in enumerate(src):
        off = (i - (len(src) - 1) / 2) * 0.11
        ax.plot([j + off for j in range(len(scenes))], [fn(sc) for sc in scenes], ls="none", marker=m, ms=8, color=c,
                markeredgecolor=SURFACE, markeredgewidth=1.0, label=name)
    ax.set_xticks(range(len(scenes)))
    ax.set_xticklabels(scenes)
    ax.set_ylabel("lit / shadow brightness ratio")
    ax.set_title("Pseudo-target contrast (photo-only previews; LOM)", loc="left")
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.12))
    savefig(fig, "lit_shadow_ratio_m6b", figs)

    # 3. bike's view 29: input, w_lit, the pseudo-targets of rung2id, rung3, rung3bt, rung3b, GT (seed 0)
    if "bike" in scenes:
        rd = {v: runs[f"LOM {v}"][("bike", seeds[0])]["dir"] / "rescore" for v in M6B_ARMS}
        ex = {v: rd[v] / f"example_{BIKE_VIEW}_in_pseudo_render_gt.png" for v in M6B_ARMS}
        fw = next((p for p in (rd["rung3b"] / f"example_{BIKE_VIEW}_wlit.png", rd["rung3"] / f"example_{BIKE_VIEW}_wlit.png")
                   if p.exists()), None)  # the weights are rung3's in every Rung 3 arm (fixed at s_init)
        if fw is not None and all(p.exists() for p in ex.values()):
            im = {v: imageio.imread(p) for v, p in ex.items()}
            ew = imageio.imread(fw)
            p4, p3 = im["rung3b"].shape[1] // 4, ew.shape[1] // 3
            panels = [ew[:, :p3], ew[:, p3:2 * p3]] + [im[v][:, p4:2 * p4] for v in ("rung2id", "rung3", "rung3bt", "rung3b")]
            panels.append(im["rung3b"][:, 3 * p4:])
            imageio.imwrite(figs / f"bike_{BIKE_VIEW}_input_wlit_rung2id_rung3_rung3bt_rung3b_gt.png",
                            np.concatenate(panels, axis=1))

    # 4. the 2x2 effects on bm PSNR per scene and pooled, with 2x noise
    groups_ = list(scenes) + ["pooled"]
    eff = [("L_z", "L_z = rung3 − rung2id (M6)", col["rung3"]), ("L_a", "L_a = rung3b − rung3bt (H4b)", col["rung3b"]),
           ("A", "A = rung3bt − rung2id", col["rung3bt"])]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    w = 0.26
    for ax, tag in zip(axes, ("LOM", "varying")):
        for i, (c, name, colr) in enumerate(eff):
            es = [book.eff(lab[(tag, c)], g, "psnr_gtmean") for g in groups_]
            xs = np.arange(len(groups_)) + (i - 1) * w
            ax.bar(xs, [e["diff"] for e in es], width=w, color=colr, edgecolor=SURFACE, linewidth=1.5, label=name)
            ax.errorbar(xs, [e["diff"] for e in es], yerr=[REAL * e["noise"] for e in es], fmt="none", ecolor=INK2,
                        elinewidth=1.0, capsize=3)
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_xticks(range(len(groups_)))
        ax.set_xticklabels(groups_)
        ax.set_title(tag, loc="left")
    axes[0].set_ylabel("Δ bm PSNR (dB), ±2× noise")
    h, lb = axes[0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0))
    savefig(fig, "two_by_two_bm_psnr", figs)

    # 5. the 4.4 check: preview change against LOM validation change, both rung3b - rung3bt
    fig, ax = plt.subplots(figsize=(5.2, 4))
    for j, (sc, p) in enumerate(pred["predictions"]["saturation"].items()):
        e = book.eff(lab[("LOM", "L_a")], sc, "sat_ratio")
        ax.errorbar(p["delta"], e["diff"], yerr=REAL * e["noise"], fmt="o", color=SERIES[j % len(SERIES)], label=sc,
                    capsize=3, ms=8)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("preview: Δ mean pseudo-target saturation\n(chromatic pixels)")
    ax.set_ylabel("LOM validation: Δ saturation ratio (±2× noise)")
    ax.set_title("rung3b − rung3bt: predicted vs measured")
    ax.legend(fontsize=8)
    savefig(fig, "saturation_predicted_vs_measured_m6b", figs)


# ------------------------------------------------------------------ E8: the 50k-step run
def npz_diff(pa: Path, pb: Path):
    """Max |a - b| per numeric key of two curve snapshots (NaN where both are NaN counts as equal; a NaN in one only is
    inf), plus whether the keys, shapes and view names agree."""
    A, B = np.load(pa), np.load(pb)
    same = sorted(A.files) == sorted(B.files)
    out = {}
    for k in A.files:
        if k not in B.files:
            continue
        x, y = A[k], B[k]
        if x.dtype.kind not in "fiu" or y.dtype.kind not in "fiu":
            same &= x.shape == y.shape and bool(np.all(x == y))
            continue
        if x.shape != y.shape:
            same, out[k] = False, float("inf")
            continue
        x, y = x.astype(np.float64), y.astype(np.float64)
        both = np.isnan(x) & np.isnan(y)
        if (np.isnan(x) ^ np.isnan(y)).any():
            out[k] = float("inf")
        else:
            out[k] = float(np.abs(x - y)[~both].max()) if (~both).any() else 0.0
    return same, out


def snapshot(r, step):
    return r["dir"] / "diagnostics" / f"curves_step{step:05d}.npz"


def step_value(r, step, key):
    """A metric at an in-run step. The last step: the re-score (value()). Earlier steps: render_3d.py --score in
    <root>/ckpt_scores/<run>/val_step<step>.json (NaN if not scored yet); raw psnr/ssim/lpips also from the training
    eval in stats/ (key 'stats:<metric>')."""
    n = int(r["cfg"]["max_steps"])
    if key.startswith("stats:"):
        p = r["dir"] / "stats" / f"val_step{step - 1:04d}.json"
        return float(json.loads(p.read_text())[key[6:]]) if p.exists() else float("nan")
    if step == n:
        return value(r, key)
    p = r["dir"].parent / "ckpt_scores" / r["dir"].name / f"val_step{step - 1:05d}.json"
    return float(json.loads(p.read_text())[key]) if p.exists() else float("nan")


def a1_gaps():
    return {(row["scene"], int(row["step"])): float(row["gap"]) for row in csv.DictReader(open(A1_GAPS))}


def r1_reading(e):
    """Plan 3.4, R1: closes / inconclusive / shrinks / persists / reverses (half = 0.27 dB = DELTA10 / 2)."""
    d, n, half = e["diff"], e["noise"], DELTA10 / 2
    if d < -REAL * n:
        return "reverses"
    if abs(d) <= REAL * n:
        return "closes" if abs(d) < half else "inconclusive"
    return "shrinks" if d < half else "persists"


def first_nonfinite_step(r):
    """E8 R2-PH: the first logged step whose total training loss is non-finite (diagnostics/loss_log.csv), else None.

    The divergence rule was fixed on 2026-12-04 before the sensitivity was computed, and does not look at the run's
    validation numbers. Returns "no loss_log" if the file is missing (then the run is not excluded)."""
    p = r["dir"] / "diagnostics" / "loss_log.csv"
    if not p.exists():
        return "no loss_log"
    with open(p, newline="") as f:
        for row in csv.DictReader(f):
            if not np.isfinite(float(row["total"])):
                return int(row["step"])
    return None


def r2_posthoc(book, runs, names, scenes, seeds, dec):
    """E8 R2-PH (post hoc, Bart's option 1, 2026-12-04; not pre-registered): count the diverged runs per arm, then
    repeat R2 with the diverged runs left out. effect() drops every seed pair with a NaN, so a diverged run removes
    its own scene-seed pair, and its seed from the pooled comparisons (n is reported)."""
    bad, div_rows = {}, []
    for an in names:
        which = []
        for (sc, s), r in sorted(runs[an].items()):
            st = first_nonfinite_step(r)
            if isinstance(st, int):
                bad[(an, sc, s)] = st
                which.append(f"{sc} seed {s} (first non-finite logged step {st})")
            elif st is not None:
                which.append(f"{sc} seed {s}: {st}")
        div_rows.append({"arm": an, "runs": len(runs[an]), "diverged": sum(1 for k in bad if k[0] == an),
                         "which": "; ".join(which) or "none"})
    book.tables["R2-PH (post hoc): runs whose training loss became non-finite (diagnostics/loss_log.csv)"] = div_rows
    runs_ph = {an: {(sc, s): ({**r, "posthoc_excluded": True} if (an, sc, s) in bad else r)
                    for (sc, s), r in rr.items()} for an, rr in runs.items()}
    ph = Book(runs_ph, scenes, seeds)
    labels = {v: f"{v} − detach @50k (R2-PH, diverged runs left out)" for v in ("rung2", "rung2id")}
    ph.diff_rows("x", [(labels[v], f"{v}@50k", "detach@50k") for v in labels], VAL)
    book.tables["R2-PH (post hoc): paired by seed at 50k with the diverged runs left out (n = seed pairs left)"] = [
        {**row, "n (bm PSNR)": ph.eff(row["comparison"], row["scene"], "psnr_gtmean")["n"]} for row in ph.tables["x"]]
    book.effects += ph.effects
    book.numbers["effects"].update(ph.numbers["effects"])
    out = {"diverged": [{"arm": an, "scene": sc, "seed": s, "first_nonfinite_step": st}
                        for (an, sc, s), st in sorted(bad.items())], "rule": "non-finite total in loss_log.csv"}
    counts = "; ".join(f"{x['arm']} {x['diverged']} of {x['runs']}" for x in div_rows)
    dec.append("- **R2-PH** (post hoc, added 2026-12-04, not pre-registered): a run counts as diverged if its training "
               f"loss is non-finite at any logged step. Diverged: {counts}.")
    for v, lab in labels.items():
        rows, n, per = h1_rule(ph, lab)
        book.tables[f"R2-PH (post hoc): H1 rule for {v} − detach at 50k, diverged runs left out"] = rows
        e = ph.eff(lab, "pooled_no_shrub", "psnr_gtmean")
        short = {sc: ph.eff(lab, sc, "psnr_gtmean")["n"] for sc in H1_SCENES if sc in scenes}
        short = {sc: k for sc, k in short.items() if k < len(seeds)}
        out[v] = {"n_pass": n, "per_scene": per, "pooled_bm": e, "short_scenes": short}
        dec.append(f"  - {v} − detach at 50k, diverged runs left out: meets {n} of 12 checks; "
                   f"{'; '.join(f'{k}: {x}' for k, x in per.items())}; pooled bm PSNR {fx(e, 3)} on {e['n']} seeds"
                   + (f"; scenes on fewer seeds: {', '.join(f'{sc} (n = {k})' for sc, k in short.items())}" if short
                      else "") + ".")
    book.numbers["R2_posthoc"] = out


def mode_long50k(a, book_args):
    scenes, seeds = book_args
    arms = []
    for v, roots10 in LONG_ARMS.items():
        arms.append(arm(f"{v}@50k", v, [LONG50K], ref=(v, roots10), steps=LONG_STEPS))
        arms.append(arm(f"{v}@10k", v, roots10))
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms, scenes, seeds)
    book = Book(runs, scenes, seeds)
    names = [x["name"] for x in arms]
    dec, dscenes = [], [s for s in scenes if s != "shrub"]
    P = "pooled_no_shrub"  # the four decision scenes in every reading (plan 3.2); shrub is reported in "pooled"

    # ---- C0 (every run; read first): the step-1 curve snapshot equals the 10k partner's
    c0_rows, c0_fail = [], []
    for v in LONG_ARMS:
        for sc in scenes:
            for s in seeds:
                r50, r10 = runs[f"{v}@50k"][(sc, s)], runs[f"{v}@10k"][(sc, s)]
                same, d = npz_diff(snapshot(r50, 1), snapshot(r10, 1))
                worst = max(d.values()) if d else float("inf")
                ok = same and (d.get("curve_adj", float("inf")) <= C0_DETACH_TOL if v == "detach" else worst == 0.0)
                c0_rows.append({"arm": v, "scene": sc, "seed": s, "keys and names equal": same,
                                "max |Δ| all keys": f"{worst:.3g}", "max |Δ| curve_global": f"{d.get('curve_global', float('nan')):.3g}",
                                "max |Δ| curve_adj": f"{d.get('curve_adj', float('nan')):.3g}",
                                "check": "pass" if ok else "FAIL"})
                if not ok:
                    c0_fail.append(f"{v}/{sc}/seed{s}")
    book.tables["C0: step-1 curve snapshot against the 10k partner (rung2, rung2id: max |Δ| = 0 on every key; "
                f"detach: curve_adj ≤ {C0_DETACH_TOL:g})"] = c0_rows
    book.numbers["C0"] = {"pass": not c0_fail, "failed": c0_fail, "rows": c0_rows}
    dec.append(f"- **C0** ({len(c0_rows)} runs): " + ("**pass**." if not c0_fail else
                                                       f"**FAIL** in {', '.join(c0_fail)}: stop and report (plan 3.4)."))

    # ---- C1 (seed 0 decides, at 10k only): the 50k runs' F gap against A1's replay
    gaps, c1_rows, c1_fail, c1_missing = a1_gaps(), [], [], []
    for sc in scenes:
        for s in seeds:
            row = {"scene": sc, "seed": s}
            for st in LONG_EVAL:
                pi, pc = snapshot(runs["rung2id@50k"][(sc, s)], st), snapshot(runs["rung2@50k"][(sc, s)], st)
                if pi.exists() and pc.exists():
                    g = float(np.abs(np.load(pi)["curve_global"].astype(np.float64)
                                     - np.load(pc)["curve_global"].astype(np.float64)).max())
                else:
                    g = float("nan")
                ref = gaps[(sc, st)]
                row[f"gap {st // 1000}k"] = f"{g:.4f}"
                row[f"A1 {st // 1000}k"] = f"{ref:.4f}"
                if st == 10_000 and s == 0 and sc != "shrub":
                    if not np.isfinite(g):
                        c1_missing.append(sc)
                    elif abs(g - ref) > C1_TOL:
                        c1_fail.append(f"{sc} (gap {g:.4f}, A1 {ref:.4f})")
                book.numbers.setdefault("C1", {}).setdefault("gaps", {}).setdefault(sc, {}).setdefault(str(s), {})[st] = g
            c1_rows.append(row)
    book.tables[f"C1: max over the 255 bins of |F_rung2id − F_rung2| in the 50k runs, against A1's replay "
                f"(seed 0 at 10k decides, tolerance {C1_TOL}; 25k and 50k and seeds 1–2 reported)"] = c1_rows
    c1 = "pass" if not c1_fail and not c1_missing else ("FAIL" if c1_fail else "incomplete")
    book.numbers["C1"].update(verdict=c1, failed=c1_fail, missing=c1_missing)
    dec.append(f"- **C1** (seed 0, 10k, decision scenes): **{c1}**"
               + (f"; outside {C1_TOL}: {'; '.join(c1_fail)} -> R1 waits until the cause is found (plan 3.4)" if c1_fail else "")
               + (f"; snapshot missing: {', '.join(c1_missing)}" if c1_missing else "") + ".")

    # ---- validation per arm, and every paired comparison
    book.cell_rows("Validation per arm (mean ± sd over seeds; pooled_no_shrub = the four decision scenes)", names, VAL)
    pairs = [("rung2id − rung2 @50k (R1)", "rung2id@50k", "rung2@50k"),
             ("rung2id − rung2 @10k (Δ10)", "rung2id@10k", "rung2@10k"),
             ("rung2 − detach @50k (R2)", "rung2@50k", "detach@50k"),
             ("rung2id − detach @50k (R2)", "rung2id@50k", "detach@50k"),
             ("rung2 − detach @10k", "rung2@10k", "detach@10k"),
             ("rung2id − detach @10k", "rung2id@10k", "detach@10k")]
    book.diff_rows("Paired by seed (×noise, * = real above 2×)", pairs, VAL)

    # ---- built-in check: the 10k partners reproduce Δ10 and the 10k H1 counts
    d10 = book.eff("rung2id − rung2 @10k (Δ10)", P, "psnr_gtmean")
    chk = {"delta10": d10["diff"], "delta10_ok": abs(d10["diff"] - DELTA10) <= DELTA10_TOL}
    for v in ("rung2", "rung2id"):
        _, n10, _ = h1_rule(book, f"{v} − detach @10k")
        chk[f"h1_10k_{v}"] = n10
        chk[f"h1_10k_{v}_ok"] = n10 == H1_10K[v]
    book.numbers["check_10k"] = chk
    if not a.selftest and not (chk["delta10_ok"] and chk["h1_10k_rung2_ok"] and chk["h1_10k_rung2id_ok"]) \
            and seeds == [0, 1, 2] and dscenes == H1_SCENES:
        raise SystemExit(f"[rung2_ablation] the 10k partners do not reproduce the logged 10k values: {chk}")

    # ---- R1 (primary)
    e = book.eff("rung2id − rung2 @50k (R1)", P, "psnr_gtmean")
    r1 = r1_reading(e)
    book.numbers["R1"] = {"delta50": e, "delta10": d10, "reading": r1, "predicted": "closes",
                          "per_scene": {sc: book.eff("rung2id − rung2 @50k (R1)", sc, "psnr_gtmean") for sc in scenes}}
    dec.append(f"- **R1** (primary): Δ50 = rung2id − rung2 at 50k, pooled bm PSNR (four decision scenes) {fx(e, 3)}, "
               f"against Δ10 = {fx(d10, 3)} (logged +{DELTA10:.3f}) -> **{r1}** (predicted: closes; closes needs "
               f"|Δ50| ≤ 2× noise and < {DELTA10 / 2:.2f} dB)."
               + (" C1 failed, so R1 is not read (plan 3.4)." if c1 == "FAIL" else ""))

    # ---- R1b (exploratory): the effect at the 10k checkpoint inside the 50k runs
    ids = np.array([np.mean([step_value(runs["rung2id@50k"][(sc, s)], 10_000, "psnr_gtmean") for sc in dscenes]) for s in seeds])
    cdf = np.array([np.mean([step_value(runs["rung2@50k"][(sc, s)], 10_000, "psnr_gtmean") for sc in dscenes]) for s in seeds])
    e1b = effect(ids, cdf)
    book.numbers["R1b"] = {"delta_10k_in_50k": e1b, "delta10": d10["diff"]}
    dec.append(f"- **R1b** (exploratory): rung2id − rung2 at step 10k inside the 50k runs, pooled bm PSNR "
               + (f"{fx(e1b, 3)}, next to Δ10 {d10['diff']:+.3f} (predicted: smaller than Δ10; "
                  f"{'it is' if e1b['diff'] < d10['diff'] else 'it is not'})." if np.isfinite(e1b["diff"]) else
                  "pending (render_3d.py --score at step 9999 not run yet)."))

    # ---- R2 (exploratory): the H1 rule at 50k
    r2 = {}
    for v in ("rung2", "rung2id"):
        rows, n, per = h1_rule(book, f"{v} − detach @50k (R2)")
        r2[v] = {"n_pass": n, "per_scene": per, "n_pass_10k": chk[f"h1_10k_{v}"]}
        book.tables[f"R2: H1 rule (plan 6.5) for {v} − detach at 50k"] = rows
        dec.append(f"- **R2** (exploratory): {v} − detach at 50k meets {n} of 12 checks "
                   f"(10k: {chk[f'h1_10k_{v}']} of 12); {'; '.join(f'{k}: {x}' for k, x in per.items())}.")
    book.numbers["R2"] = r2
    r2_posthoc(book, runs, names, scenes, seeds, dec)  # R2-PH: post hoc (2026-12-04), reported next to R2

    # ---- R3 (reported only): the budget effect per arm, and the learning curve
    book.diff_rows("R3: 50k − 10k per arm, paired by seed across roots (reported only)",
                   [(f"{v}: 50k − 10k", f"{v}@50k", f"{v}@10k") for v in LONG_ARMS], VAL + EXTRA)
    lc = []
    for v in LONG_ARMS:
        for g in [*scenes, P] + (["pooled"] if "shrub" in scenes else []):
            row = {"arm": v, "scene": g}
            for st in LONG_EVAL:
                for key, lab in (("psnr_gtmean", "bm"), ("stats:psnr", "raw")):
                    x = [np.mean([step_value(runs[f"{v}@50k"][(sc, s)], st, key) for sc in book.G[g]]) for s in seeds]
                    row[f"{lab} {st // 1000}k"] = stat(x, 2)
                    book.numbers.setdefault("R3_curve", {}).setdefault(v, {}).setdefault(g, {})[f"{lab}_{st}"] = x
            row["bm 10k run"] = stat(book.vals(f"{v}@10k", "psnr_gtmean", g), 2)
            lc.append(row)
    book.tables["R3: learning curve inside the 50k runs (bm: render_3d.py --score, last step the re-score; "
                "raw: the training eval), and the 10k run's bm"] = lc
    fr = []
    for v in ("rung2id", "rung2"):
        for sc in scenes:
            row = {"arm": v, "scene": sc}
            for tag in ("50k", "10k"):
                F = np.array([np.asarray(runs[f"{v}@{tag}"][(sc, s)]["state"]["F_grid"])[Z_LEVELS] * 255 for s in seeds])
                row[f"F@{tag}, b = {Z_LEVELS}"] = "[" + ", ".join(f"{m:.2f}" for m in F.mean(0)) + "]"
                book.numbers.setdefault("R3_F", {}).setdefault(v, {}).setdefault(sc, {})[tag] = F.tolist()
            fr.append(row)
    book.tables["R3: F on the 255-bin grid at b (x = b/254), ×255, mean over seeds, at both lengths"] = fr
    return book, dec


# ------------------------------------------------------------------ E9
def dose_interaction(book, v, k, g, hi="±2", lo="±1"):
    """E9's I = (v − detach)@hi − (v − detach)@lo, per seed, mean over seeds; noise = sqrt(half the sum of the four arms'
    seed variances), as H4c's interaction (pre-registered 2026-12-03, "E7/E8/E9/V1 step 1")."""
    x = {(st, w): book.vals(f"{st} {w}", k, g) for st in (hi, lo) for w in (v, "detach")}
    d = (x[(hi, v)] - x[(hi, "detach")]) - (x[(lo, v)] - x[(lo, "detach")])
    noise = float(np.sqrt(0.5 * sum(np.var(y, ddof=1) for y in x.values())))
    m = float(d.mean())
    return {"diff": m, "diff_sd": float(d.std(ddof=1)), "noise": noise,
            "x_noise": m / noise if noise > 0 else float("nan"), "real": bool(noise > 0 and abs(m) > REAL * noise),
            "n": int(len(d)), "per_seed": d.tolist()}


def dose_gains(path):
    rows = json.loads(Path(path).read_text())["rows"]
    return ({sc: {r["view"]: r["u"] for r in rows if r["scene"] == sc} for sc in SCENES},
            {sc: {r["view"]: r["log2_ratio"] for r in rows if r["scene"] == sc} for sc in SCENES})


def mode_dose(a, book_args):
    """E9 (E7_E8_V1_plan.md 5.4): detach, rung2 and rung2id on LOM, ±1 (results/vexp) and ±2 (results/vexp2); the
    dose-response I for rung2 (primary) and rung2id (reported), H2's rule at ±2, the mechanism (s_k against the
    gains, leak, dark fit), the three-point curve. --selftest reads the ±2 arms from the ±1 runs (I = 0 exactly)."""
    scenes, seeds = book_args
    arms = []
    for v in DOSE_ARMS:
        arms += [arm(f"LOM {v}", v, [DOSE_LOM_ROOT[v]], "lom"), arm(f"±1 {v}", v, [VEXP], "vexp"),
                 arm(f"±2 {v}", v, [VEXP2], "vexp2", ref=(v, [VEXP], "vexp"))]
    if a.selftest:
        arms = [as_selftest(x) for x in arms]
    runs = load_all(arms, *book_args)
    book = Book(runs, *book_args)
    g1 = dose_gains(DATASET / "gains.json")
    g2 = g1 if a.selftest else dose_gains(VEXP2 / "dataset" / "gains.json")
    gains = {"±1": g1, "±2": g2}
    checks = []

    # check: every view's u_k at ±2 is exactly twice its ±1 value (both manifests; plan 5.2)
    if not a.selftest:
        du = max(abs(g2[0][sc][n] - 2 * g1[0][sc][n]) for sc in scenes for n in g1[0][sc])
        same = all(set(g1[0][sc]) == set(g2[0][sc]) for sc in scenes)
        checks.append({"check": "u_k(±2) = 2·u_k(±1), every view (gains.json of both sets)", "value": f"{du:.1e}",
                       "tolerance": "1e-12, same views", "result": "pass" if du <= 1e-12 and same else "FAIL"})

    keys = VAL + ["pseudo_bm", "dark_fit", "num_GS", "params", "minutes"]
    book.cell_rows("Validation and extras per arm and set", [x["name"] for x in arms], keys)
    pairs = [(f"{st}: {v} − detach", f"{st} {v}", f"{st} detach") for st, _, _ in DOSE_SETS for v in ("rung2", "rung2id")]
    pairs += [(f"{st}: rung2id − rung2", f"{st} rung2id", f"{st} rung2") for st, _, _ in DOSE_SETS]
    book.diff_rows("Simple effects per set, paired by seed (×noise, * = real above 2×)", pairs, keys)
    book.diff_rows("Each arm across sets (±2 − ±1, ±1 − LOM), paired by seed",
                   [(f"{v}: ±2 − ±1", f"±2 {v}", f"±1 {v}") for v in DOSE_ARMS] +
                   [(f"{v}: ±1 − LOM", f"±1 {v}", f"LOM {v}") for v in DOSE_ARMS], VAL)

    # check: the ±1 shared-column effects reproduce M3's and M5's (same runs, same pairing)
    for v, (path, lab) in DOSE_REF.items():
        with open(path, newline="", encoding="utf-8") as f:
            ref = next(float(r["mean"]) for r in csv.DictReader(f)
                       if r["scene"] == "pooled" and r["metric"] == "psnr_gtmean" and r["effect"] == lab)
        got = book.eff(f"±1: {v} − detach", "pooled", "psnr_gtmean")["diff"]
        checks.append({"check": f"±1 {v} − detach, pooled bm PSNR, equals {path.parent.name}/{path.name}",
                       "value": f"{got:.6f} vs {ref:.6f}", "tolerance": f"{DOSE_REF_TOL:g}",
                       "result": "pass" if abs(got - ref) <= DOSE_REF_TOL else "FAIL"})

    # the dose-response interactions: primary (rung2, ±2 vs ±1); reported (rung2id; and LOM -> ±1 for context)
    irows, inum = [], {}
    for v in ("rung2", "rung2id"):
        for hi, lo in (("±2", "±1"), ("±1", "LOM"), ("±2", "LOM")):
            lab = f"I[{v}]: ({v} − detach)@{hi} − ({v} − detach)@{lo}"
            for g in book.G:
                row = {"scene": g, "interaction": lab}
                for k in VAL:
                    e = dose_interaction(book, v, k, g, hi, lo)
                    row[NAME[k]] = fx(e, ND[k])
                    inum.setdefault(lab, {}).setdefault(g, {})[k] = e
                    book.effects.append({"scene": g, "comparison": lab, "metric": k,
                                         **{x: y for x, y in e.items() if x != "per_seed"}})
                irows.append(row)
    book.numbers["interactions"] = inum
    book.tables["Dose-response interactions, noise = sqrt(½ Σ of the four arms' seed variances) (×noise, * = real "
                "above 2×)"] = irows

    # mechanism: s_k against the gains (Rung 2 arms), leak (all arms; paired with the same arm's LOM run), dark fit
    mech = {}
    for st in ("±1", "±2"):
        u_by, ue_by = gains[st]
        for v in DOSE_ARMS:
            for sc in scenes:
                for s in seeds:
                    rv, rl = runs[f"{st} {v}"][(sc, s)], runs[f"LOM {v}"][(sc, s)]
                    lk = leak_stats(rv, rl, u_by[sc])
                    m = {k: lk[k] for k in ("pseudo_leak", "pseudo_leak_paired", "render_leak_paired")}
                    if rv["state"] is not None:
                        names = rv["state"]["view_names"]
                        assert names == rl["state"]["view_names"], f"{st} {v} {sc} seed {s}: view order differs from LOM"
                        u = np.array([u_by[sc][n] for n in names])
                        ue = np.array([ue_by[sc][n] for n in names])
                        rec = recovery_stats(np.array(rv["state"]["s_final"]), np.array(rl["state"]["s_final"]), u, ue)
                        m.update({k: rec[k] for k in ("slope", "r", "slope_paired", "rmse_paired", "rmse_paired_ueff")})
                    mech[(st, v, sc, s)] = m
    mkeys = {"pseudo_leak": 3, "pseudo_leak_paired": 3, "render_leak_paired": 3, "slope": 3, "r": 3,
             "slope_paired": 3, "rmse_paired": 3, "rmse_paired_ueff": 3}
    mrows = []
    for g in book.G:
        for st in ("±1", "±2"):
            for v in DOSE_ARMS:
                row = {"scene": g, "set": st, "arm": v}
                for k, nd in mkeys.items():
                    x = np.array([np.mean([mech[(st, v, sc, s)].get(k, np.nan) for sc in book.G[g]]) for s in seeds])
                    row[k] = stat(x, nd)
                    book.numbers.setdefault("mechanism", {}).setdefault(g, {}).setdefault(st, {}).setdefault(v, {})[k] = \
                        x.tolist()
                mrows.append(row)
    book.tables["Mechanism: leak = slope of log2 mean brightness on u_k (pseudo-targets; paired = against the same arm's "
                "LOM run; 0 = compensated, 1 = passes through); s_k slope on u_k (ideal −1), r, paired slope, paired "
                "RMSE (stops) against the nominal u_k and the measured log2 ratio (ueff)"] = mrows
    lrows = []
    for st in ("±1", "±2"):
        for v in ("rung2", "rung2id"):
            for g in ("pooled", "pooled_no_shrub"):
                xa = np.array(book.numbers["mechanism"][g][st][v]["pseudo_leak_paired"])
                xb = np.array(book.numbers["mechanism"][g][st]["detach"]["pseudo_leak_paired"])
                e = effect(xa, xb)
                lrows.append({"set": st, "comparison": f"{v} − detach", "scene": g, "paired pseudo leak": fx(e, 3)})
                book.numbers.setdefault("leak_effects", {}).setdefault(st, {}).setdefault(v, {})[g] = e
    book.tables["Paired pseudo-target leak, Rung 2 arm − detach (M3's mechanism reading, here reported)"] = lrows

    # three-point curve (pooled and per scene), for the figure and the report
    curve = {g: {v: {st: book.vals(f"{st} {v}", "psnr_gtmean", g).tolist() for st, _, _ in DOSE_SETS} for v in DOSE_ARMS}
             for g in book.G}
    book.numbers["three_point_bm"] = curve

    # selftest checks: the ±2 arms are the ±1 runs, so every ±2 − ±1 quantity is exactly 0
    if a.selftest:
        zi = max(abs(e["diff"]) for lab, gg in inum.items() if "@±2 − " in lab and "@±1" in lab
                 for d in gg.values() for e in d.values())
        zd = max(abs(book.eff(f"{v}: ±2 − ±1", g, k)["diff"]) for v in DOSE_ARMS for g in book.G for k in VAL)
        zm = max(float(np.max(np.abs(np.nan_to_num(np.array(book.numbers["mechanism"][g]["±2"][v][k]) -
                                                   np.array(book.numbers["mechanism"][g]["±1"][v][k])))))
                 for g in book.G for v in DOSE_ARMS for k in mkeys)
        for name, z in (("I(±2 vs ±1), every arm, scene and metric", zi), ("±2 − ±1 per arm", zd),
                        ("mechanism ±2 − ±1", zm)):
            checks.append({"check": f"selftest: {name}", "value": f"{z:.1e}", "tolerance": "0 exactly",
                           "result": "pass" if z == 0 else "FAIL"})
    book.tables["Built-in checks"] = checks
    book.numbers["checks"] = checks

    # readings (plan 5.4)
    dec = []
    lab = "I[rung2]: (rung2 − detach)@±2 − (rung2 − detach)@±1"
    verdicts = {}
    for g in ("pooled", "pooled_no_shrub"):
        e = inum[lab][g]["psnr_gtmean"]
        verdicts[g] = "grows" if e["x_noise"] > REAL else "shrinks" if e["x_noise"] < -REAL else "no change"
    ps = ", ".join(f"{x:+.2f}" for x in inum[lab]["pooled"]["psnr_gtmean"]["per_seed"])
    dec.append(f"- **Primary (dose-response), pooled:** I = {fx(inum[lab]['pooled']['psnr_gtmean'], 2)} dB bm PSNR "
               f"(per seed {ps}; noise {inum[lab]['pooled']['psnr_gtmean']['noise']:.3f}) -> **{verdicts['pooled']}** "
               f"(grows: I > 2× noise; shrinks: I < −2× noise; else no change). Predicted: grows. Pooled without shrub: "
               f"{fx(inum[lab]['pooled_no_shrub']['psnr_gtmean'], 2)} -> {verdicts['pooled_no_shrub']}"
               f"{'' if verdicts['pooled'] == verdicts['pooled_no_shrub'] else ' (**differs from pooled**)'}.")
    rep = {}
    for g in ("pooled", "pooled_no_shrub"):
        bm, lp = book.eff("±2: rung2 − detach", g, "psnr_gtmean"), book.eff("±2: rung2 − detach", g, "lpips")
        rep[g] = "replicates" if (bm["real"] and bm["diff"] > 0 and not lp["x_noise"] > REAL) else "does not"
        dec.append(f"- **H2 replicated at ±2 (shared column), {g}:** rung2 − detach bm PSNR {fx(bm, 2)}, LPIPS "
                   f"{fx(lp, 4)} -> **{rep[g]}** (bm real and positive, LPIPS not worse beyond 2×).")
    li = "I[rung2id]: (rung2id − detach)@±2 − (rung2id − detach)@±1"
    dec.append(f"- **Reported, rung2id (H2b):** ±2 rung2id − detach bm PSNR {fx(book.eff('±2: rung2id − detach', 'pooled', 'psnr_gtmean'), 2)}; "
               f"I[rung2id] {fx(inum[li]['pooled']['psnr_gtmean'], 2)}.")
    dec.append(f"- **Reported, LOM -> ±1 (context):** I[rung2](±1 vs LOM) "
               f"{fx(inum['I[rung2]: (rung2 − detach)@±1 − (rung2 − detach)@LOM']['pooled']['psnr_gtmean'], 2)}; "
               f"I[rung2](±2 vs LOM) {fx(inum['I[rung2]: (rung2 − detach)@±2 − (rung2 − detach)@LOM']['pooled']['psnr_gtmean'], 2)}.")
    mp = book.numbers["mechanism"]["pooled"]
    dec.append("- **Mechanism (pooled, mean over seeds):** " + "; ".join(
        f"{st} {v}: s_k slope {np.mean(mp[st][v]['slope']):.3f}, paired RMSE {np.mean(mp[st][v]['rmse_paired']):.3f} stops, "
        f"paired leak {np.mean(mp[st][v]['pseudo_leak_paired']):.3f}" for st in ("±1", "±2") for v in ("rung2", "rung2id"))
        + "; detach paired leak " + ", ".join(f"{st} {np.mean(mp[st]['detach']['pseudo_leak_paired']):.3f}"
                                              for st in ("±1", "±2")) + ".")
    bad = [c["check"] for c in checks if c["result"] != "pass"]
    dec.append(f"- **Built-in checks:** {'all pass' if not bad else 'FAIL: ' + '; '.join(bad)} ({len(checks)}).")
    book.numbers["verdicts"] = {"dose_response": verdicts, "h2_replication": rep}
    if not a.selftest:
        figures_dose(a, book, runs, scenes, seeds, gains)
    return book, dec


def figures_dose(a, book, runs, scenes, seeds, gains):
    """The three-point curve (pooled; per scene) and the s_k recovery at ±2. Arms keep one colour, marker and dash each:
    detach orange squares (dotted), rung2 blue diamonds (dashed), rung2id green circles (solid)."""
    import matplotlib.pyplot as plt
    from rung0_analyze import INK2, MUTED, SERIES, SURFACE, savefig
    sty = {"detach": (SERIES[1], "s", ":"), "rung2": (SERIES[0], "D", "--"), "rung2id": (SERIES[2], "o", "-")}
    figs = a.out_dir / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    xs = [x for _, _, x in DOSE_SETS]
    xl = [f"{lab}\n({x} stop{'s' if x != 1 else ''})" if x else "LOM\n(0)" for lab, _, x in DOSE_SETS]
    curve = book.numbers["three_point_bm"]

    # 1. pooled bm PSNR per arm, and the advantage over detach (2x noise bars), against the spread
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.2))
    ax = axes[0]
    for v in DOSE_ARMS:
        c, mk, ls = sty[v]
        m = [np.mean(curve["pooled"][v][st]) for st, _, _ in DOSE_SETS]
        sd = [np.std(curve["pooled"][v][st], ddof=1) for st, _, _ in DOSE_SETS]
        ax.errorbar(xs, m, yerr=sd, color=c, marker=mk, ls=ls, lw=2, ms=8, capsize=3, mec=SURFACE, mew=1, label=v)
        ax.annotate(v, (xs[-1], m[-1]), xytext=(8, 0), textcoords="offset points", va="center", color=INK2)
    ax.set_xticks(xs)
    ax.set_xticklabels(xl)
    ax.set_xlim(-0.3, 2.6)
    ax.set_ylabel("bm PSNR (dB), pooled, mean ± seed sd")
    ax.set_title("Validation bm PSNR against the exposure spread", loc="left")
    ax.legend(loc="lower left", frameon=False)
    ax = axes[1]
    ax.axhline(0, color=MUTED, lw=1)
    for v in ("rung2", "rung2id"):
        c, mk, ls = sty[v]
        e = [book.eff(f"{st}: {v} − detach", "pooled", "psnr_gtmean") for st, _, _ in DOSE_SETS]
        ax.errorbar(xs, [x["diff"] for x in e], yerr=[REAL * x["noise"] for x in e], color=c, marker=mk, ls=ls, lw=2,
                    ms=8, capsize=3, mec=SURFACE, mew=1, label=f"{v} − detach")
        ax.annotate(f"{v} − detach", (xs[-1], e[-1]["diff"]), xytext=(8, 0), textcoords="offset points", va="center",
                    color=INK2)
    ax.set_xticks(xs)
    ax.set_xticklabels(xl)
    ax.set_xlim(-0.3, 2.9)
    ax.set_ylabel("Δ bm PSNR (dB), pooled")
    ax.set_title("Advantage over detach (paired; bars ±2× noise)", loc="left")
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    savefig(fig, "dose_response_pooled", figs)

    # 2. per scene (small multiples, shared spread axis; each panel its own y range)
    gs = list(scenes) + ["pooled"]
    fig, axes = plt.subplots(1, len(gs), figsize=(2.9 * len(gs), 3.4), squeeze=False)
    for j, g in enumerate(gs):
        ax = axes[0, j]
        for v in DOSE_ARMS:
            c, mk, ls = sty[v]
            m = [np.mean(curve[g][v][st]) for st, _, _ in DOSE_SETS]
            sd = [np.std(curve[g][v][st], ddof=1) for st, _, _ in DOSE_SETS]
            ax.errorbar(xs, m, yerr=sd, color=c, marker=mk, ls=ls, lw=1.6, ms=6, capsize=2, mec=SURFACE, mew=1, label=v)
        ax.set_xticks(xs)
        ax.set_xticklabels([lab for lab, _, _ in DOSE_SETS])
        ax.set_title(g, loc="left")
        if j == 0:
            ax.set_ylabel("bm PSNR (dB)")
    h, lb = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0), frameon=False)
    fig.tight_layout()
    savefig(fig, "dose_response_per_scene", figs)

    # 3. s_k recovery at ±1 and ±2 (seed 0): s(varying) − s(LOM) for the same view against u_k; ideal slope −1
    fig, axes = plt.subplots(2, len(scenes), figsize=(2.9 * len(scenes), 5.8), squeeze=False)
    for i, st in enumerate(("±1", "±2")):
        u_by = gains[st][0]
        for j, sc in enumerate(scenes):
            ax = axes[i, j]
            umax = max(abs(x) for x in u_by[sc].values())
            ax.plot([-umax, umax], [umax, -umax], color=MUTED, lw=1, ls=":", label="ideal (−u_k)")
            for v in ("rung2", "rung2id"):
                rv, rl = runs[f"{st} {v}"][(sc, seeds[0])], runs[f"LOM {v}"][(sc, seeds[0])]
                names = rv["state"]["view_names"]
                u = np.array([u_by[sc][n] for n in names])
                d = np.array(rv["state"]["s_final"]) - np.array(rl["state"]["s_final"])
                c, mk, _ = sty[v]
                ax.plot(u, d - d.mean() - (-u).mean(), ls="none", marker=mk, ms=5, color=c, mec=SURFACE, mew=0.6,
                        label=f"{v}")
            ax.set_title(f"{sc}, {st}", loc="left")
            if i == 1:
                ax.set_xlabel("applied gain u_k (stops)")
            if j == 0:
                ax.set_ylabel("s(varying) − s(LOM), centred")
    h, lb = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.0), frameon=False)
    fig.tight_layout()
    savefig(fig, "s_recovery_seed0", figs)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", required=True, choices=["h3", "noprior", "h1", "init", "lum", "rung3", "rung3b",
                                                      "long50k", "mix", "dose"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--scenes", nargs="+", default=None, choices=SCENES,
                    help="default: all five (long50k: the four decision scenes; add shrub once tier 3 is in)")
    ap.add_argument("--selftest", action="store_true", help="read the arm under test from its reference arm's runs")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--a", help="h1: arm A's variant")
    ap.add_argument("--a_roots", nargs="+", type=Path)
    ap.add_argument("--b", help="h1: arm B's variant (the reference)")
    ap.add_argument("--b_roots", nargs="+", type=Path)
    ap.add_argument("--official_roots", nargs="+", type=Path, default=None, help="h1: where the baseline runs are")
    ap.add_argument("--extra", nargs="+", default=None, help="h1: further variants in A's roots (exploratory)")
    ap.add_argument("--exp_name", default="low", choices=["low", "over_exp"])
    ap.add_argument("--title", default="", help="h1: a note for the heading (e.g. 'context only')")
    a = ap.parse_args()
    if a.mode == "h1" and not (a.a and a.a_roots and a.b and a.b_roots and (a.out or a.selftest)):
        raise SystemExit("--mode h1 needs --a, --a_roots, --b, --b_roots and --out")
    if a.mode != "h1" and (a.a or a.b or a.extra or a.official_roots or a.exp_name != "low"):
        raise SystemExit("--a/--b/--extra/--official_roots/--exp_name apply to --mode h1 only")
    if a.selftest:
        out = a.out or SMOKE / f"ablation_{a.mode}_selftest"
        if not any(p.name.startswith("smoke") for p in out.resolve().parents):
            raise SystemExit("--selftest writes only into a results/**/smoke*/ folder")
    else:
        out = a.out or {**DEFAULT_OUT, "long50k": LONG50K / "summary", "mix": RUNG2 / "summary_e7",
                        "dose": VEXP2 / "summary"}[a.mode]
    out = guard_out(out)
    a.out_dir = out  # M6, M6b: mode_rung3 and mode_rung3b write figures there
    t0 = time.time()
    wanted = a.scenes or (H1_SCENES if a.mode == "long50k" else SCENES)
    scenes = [s for s in SCENES if s in wanted]
    seeds = sorted(set(a.seeds))
    book, dec = {"h1": mode_h1, "noprior": mode_noprior, "init": mode_init, "h3": mode_h3,
                 "lum": mode_lum, "rung3": mode_rung3, "rung3b": mode_rung3b,
                 "long50k": mode_long50k, "mix": mode_mix, "dose": mode_dose}[a.mode](a, (scenes, seeds))

    out.mkdir(parents=True, exist_ok=True)
    meta = {"date": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0), "mode": a.mode,
            "selftest": a.selftest, "seeds": seeds, "scenes": scenes, "argv": sys.argv[1:],
            "script_sha256_16": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]}
    for name, rows in (("cells", book.cells), ("effects", book.effects)):
        if rows:
            with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
                w.writeheader()
                w.writerows(rows)
    (out / "numbers.json").write_text(json.dumps({"meta": meta, "decisions": dec, **book.numbers}, indent=1,
                                                 default=float), encoding="utf-8")
    heading = {"h3": "H3 (restated): rung2att − rung2 on LOM and the varying set (M5 E2)",
               "noprior": "No shape prior: rung2noprior − rung2 on LOM (M5 E4)",
               "init": "H2b(a): the identity init on the varying set, init × dark-branch 2×2 (M5 E1)",
               "lum": "E5: the colour-preserving variant, rung2idlum − rung2id on LOM, the varying set and over_exp",
               "rung3": "M6 (H4): Rung 3, rung3 − rung2id on LOM, the varying set and over_exp (exploratory)",
               "rung3b": "M6b (H4b, H4c): Rung 3b, the 2×2 {tied, free curves} × {zone, anchored targets} on LOM and "
                         "the varying set, over_exp exploratory",
               "long50k": "E8: the 50k-step run, rung2id, rung2 and detach at 50k against their 10k partners (LOM)",
               "mix": "E7: the fixed colour half-blend, rung2idmix − rung2id on LOM and the varying set",
               "dose": "E9: the H2 dose-response, detach, rung2 and rung2id on LOM, ±1 and ±2 stops",
               "h1": f"H1 rule: {a.a} − {a.b}, LOM {a.exp_name} (M5 E3/E6){' — ' + a.title if a.title else ''}"}[a.mode]
    prereg = {"lum": "docs/RESEARCH_LOG.md (2026-11-25, \"E5 plan approved\"), E5_luminance_plan.md section 4",
              "rung3": "docs/RESEARCH_LOG.md (2026-11-26, \"M6 step 1\"; the 4.3 predictions 2026-11-27, \"M6 step 3, "
                       "test 5\"), M6_rung3_plan.md section 4",
              "rung3b": "docs/RESEARCH_LOG.md (2026-12-02, \"M6b step 1\"; the 4.4 predictions 2026-12-02, \"M6b step "
                        "3\"), M6b_rung3b_plan.md section 4; the interaction's noise is sqrt(half the sum of the four "
                        "arms' seed variances)",
              "mix": "docs/RESEARCH_LOG.md (2026-12-03, \"E7/E8/E9/V1 step 1\"; the preview's predictions logged "
                     "2026-12-03), E7_E8_V1_plan.md 4.4",
              "dose": "docs/RESEARCH_LOG.md (2026-12-03, \"E7/E8/E9/V1 step 1\"), E7_E8_V1_plan.md 5.4; the "
                      "interaction's noise is sqrt(half the sum of the four arms' seed variances)",
              "long50k": "docs/RESEARCH_LOG.md (2026-12-03, \"E7/E8/E9/V1 step 1\"), E7_E8_V1_plan.md 3.4; pooled_no_shrub "
                         "(the four decision scenes) decides; the in-run 10k/25k bm values come from render_3d.py --score"
              }.get(a.mode, "docs/RESEARCH_LOG.md (2026-11-24), M5_plan.md 3.1–3.6")
    md = [f"# {heading}\n",
          ("**SELFTEST:** the arm under test is read from its reference arm's runs; every effect must be 0. " if a.selftest
           else "") +
          f"Seeds {', '.join(map(str, seeds))}. Paired by seed; noise = sqrt(mean of the arms' seed variances); ×noise; "
          f"* = real (above 2×). Pooled = mean over the five scenes per seed. Readings pre-registered in "
          f"{prereg}. Generated {meta['date']} in {meta['seconds']} s by "
          f"`rung2_ablation.py` ({meta['script_sha256_16']}). Every number is *measured*.\n",
          "## Readings\n", "\n".join(dec), ""]
    for title, rows in book.tables.items():
        md += [f"\n## {title}\n", md_table(rows)]
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(dec))
    print(f"[rung2_ablation] wrote {out} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
