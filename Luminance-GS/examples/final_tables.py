"""M7 step 4 (Implementation_guides/M7_plan.md, section 7.4 step 4): the final tables T1-T4, the README blocks, the
experiment index and the input checks. CPU only. Reads finished, re-scored runs and the protected summaries, and
writes only results/final_tables/ (a new folder; never a finished one: protected.py).

Tables (each as .md, .csv, .html and .tex; all of them also in tables.md and tables.html):
    T1        main results: official, detach, rung2, rung2id on LOM, ±1, ±2 and over_exp; seeds 0-2; pooled (five
              scenes), pooled without shrub, and per scene; raw and brightness-matched PSNR, SSIM, LPIPS, curve
              parameters, minutes per run. The official ±2 cells read "not run" (E9 ran no baseline).
    T2        scorecard: every reading, in three classes (confirmatory, pre-registered exploratory, post hoc), read
              through an explicit source map (SOURCE below) from the summaries' numbers.json.
    T3a-c     ablations on the rung2 base (E4, E2), on the rung2id base (E5, E7, Rung 3, M6b), and the 50k budget (E8).
    T4a-d     future work: A3's oracle budget, A4/A4+ enhancer targets, E10's readings, and bike's hue per variant.
    index     runs and GPU-hours per experiment, from each root's runs.csv (every row assigned exactly once).

Checks (the script exits non-zero if one fails, before writing anything):
    1  coverage: every T1 cell has 15 of 15 runs, each with an ok row in its root's runs.csv, re-scored, and with the
       flags, data set, exp_name, seed and step count of its variant (rung2_ablation.check_run, unchanged);
    2  cross-summary agreement: every effect that a protected summary reports between two T1 cells (diff and noise,
       per scene and pooled) equals the one recomputed here from the per-run files, |Δ| <= 1e-9; so do the per-seed
       values in summary_headstart_seeds012, and bike's hue effects for the extra arms;
    3  the T2 source map: each headline number, formatted as its summary prints it, appears in that summary's
       decision text; each verdict word appears in its summary (or results doc) and in CLAUDE.md;
    4  --selftest perturbs one per-run value in memory by 1e-6; check 2 must then fail (exit 0 if it does);
    5  --check_readme (read-only): the README's marker blocks equal results/final_tables/readme_blocks.md.

Run from Luminance-GS/examples:
    python final_tables.py                 # build, check, write results/final_tables/ (protected since 2026-12-09:
                                           # it now refuses; rebuild with --out ../results/final_tables_check)
    python final_tables.py --selftest      # nothing is written
    python final_tables.py --check_readme  # nothing is written
"""

import argparse
import csv
import hashlib
import html
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

import rung2_ablation as ab  # noqa: E402  (read-only use: arm, load_arm, check_run, value, effect)
from protected import refuse_finished  # noqa: E402
from rung0_analyze import SCENES, read_csv, run_name  # noqa: E402
from rung2_analyze import VAL, curve_params, fnum, load_run  # noqa: E402
from vexp_analyze import last_ok_minutes  # noqa: E402

RESULTS = EXAMPLES.parent / "results"
REPO = EXAMPLES.parent.parent
GUIDES = EXAMPLES.parent / "Implementation_guides"
OUT = RESULTS / "final_tables"
README = REPO / "README.md"
CLAUDE_MD = REPO / "CLAUDE.md"
SEEDS = [0, 1, 2]
TOL = 1e-9
RUNG0, RUNG2, VEXP, VEXP2 = RESULTS / "rung0", RESULTS / "rung2", RESULTS / "vexp", RESULTS / "vexp2"
OVEREXP, RUNG3, RUNG3B, ENHFIT = RESULTS / "overexp", RESULTS / "rung3", RESULTS / "rung3b", RESULTS / "enhfit"
GROUPS = list(SCENES) + ["pooled", "pooled_no_shrub"]
MEMBERS = {**{s: [s] for s in SCENES}, "pooled": list(SCENES), "pooled_no_shrub": [s for s in SCENES if s != "shrub"]}
MNAME = {"psnr_gtmean": "bm PSNR", "psnr": "raw PSNR", "ssim": "SSIM", "lpips": "LPIPS", "hue_err_sat_deg": "hue err (°)"}
MND = {"psnr_gtmean": 2, "psnr": 2, "ssim": 4, "lpips": 4, "hue_err_sat_deg": 2}

# ------------------------------------------------------------------ T1 cells: (set label, model) -> run source
SETS = [  # label, data set (rung2_ablation.SET_DATA), exp_name, root per model
    ("LOM", "lom", "low", {"official": RUNG0, "detach": RUNG0, "rung2": RUNG2, "rung2id": RUNG2}),
    ("±1", "vexp", "low", {"official": VEXP, "detach": VEXP, "rung2": VEXP, "rung2id": VEXP}),
    ("±2", "vexp2", "low", {"detach": VEXP2, "rung2": VEXP2, "rung2id": VEXP2}),
    ("over_exp", "lom", "over_exp", {"official": OVEREXP, "detach": OVEREXP, "rung2": OVEREXP, "rung2id": OVEREXP}),
]
MODELS = ["official", "detach", "rung2", "rung2id"]
VARIANT = {"official": "baseline", "detach": "detach", "rung2": "rung2", "rung2id": "rung2id"}
SET_NOTE = {"LOM": "LOM low-light", "±1": "varying exposure, ±1 stop (M1)", "±2": "varying exposure, ±2 stops (E9)",
            "over_exp": "LOM overexposure (E6)"}
# extra arms (bike's hue, T4d; curve parameters against quality, F-params): (set label, model) -> (variant, root)
EXTRA = {("LOM", "rung2idlum"): RUNG2, ("LOM", "rung2idmix"): RUNG2, ("LOM", "rung3"): RUNG3, ("LOM", "rung3b"): RUNG3B,
         ("±1", "rung2idlum"): VEXP, ("±1", "rung2idmix"): VEXP, ("±1", "rung3"): VEXP, ("±1", "rung3b"): VEXP}
ENHFIT_ARMS = ["enhfit"]  # E10 (results/enhfit), LOM; loaded without the flag check (its wrapper's flags are its own)

# ------------------------------------------------------------------ check 2: summaries that report T1 effects
# (summary, effects label, set, arm a, arm b): the effect a - b, every scene and pooled group the summary reports
CROSS = [
    ("vexp2/summary", "LOM: rung2 − detach", "LOM", "rung2", "detach"),
    ("vexp2/summary", "LOM: rung2id − detach", "LOM", "rung2id", "detach"),
    ("vexp2/summary", "LOM: rung2id − rung2", "LOM", "rung2id", "rung2"),
    ("vexp2/summary", "±1: rung2 − detach", "±1", "rung2", "detach"),
    ("vexp2/summary", "±1: rung2id − detach", "±1", "rung2id", "detach"),
    ("vexp2/summary", "±1: rung2id − rung2", "±1", "rung2id", "rung2"),
    ("vexp2/summary", "±2: rung2 − detach", "±2", "rung2", "detach"),
    ("vexp2/summary", "±2: rung2id − detach", "±2", "rung2id", "detach"),
    ("vexp2/summary", "±2: rung2id − rung2", "±2", "rung2id", "rung2"),
    ("overexp/summary", "rung2 − detach", "over_exp", "rung2", "detach"),
    ("overexp/summary", "detach − official", "over_exp", "detach", "official"),
    ("overexp/summary", "rung2 − official", "over_exp", "rung2", "official"),
    ("overexp/summary", "rung2id − detach (exploratory)", "over_exp", "rung2id", "detach"),
    ("overexp/summary", "rung2id − rung2 (exploratory)", "over_exp", "rung2id", "rung2"),
    ("overexp/summary_e5", "detach − official", "over_exp", "detach", "official"),
    ("overexp/summary_e5", "rung2id − detach (exploratory)", "over_exp", "rung2id", "detach"),
    ("overexp/summary_m6", "rung2id − detach (exploratory)", "over_exp", "rung2id", "detach"),
    ("overexp/summary_m6b", "rung2id − detach (exploratory)", "over_exp", "rung2id", "detach"),
    ("rung2/summary_e5", "LOM: rung2id − detach", "LOM", "rung2id", "detach"),
    ("rung2/summary_e5", "varying: rung2id − detach", "±1", "rung2id", "detach"),
    ("rung2/summary_e5", "over_exp: rung2id − detach", "over_exp", "rung2id", "detach"),
    ("rung3/summary", "LOM: rung2id − detach", "LOM", "rung2id", "detach"),
    ("rung3/summary", "varying: rung2id − detach", "±1", "rung2id", "detach"),
    ("rung3/summary", "over_exp: rung2id − detach", "over_exp", "rung2id", "detach"),
    ("rung2/summary_e5_h1", "detach − official", "LOM", "detach", "official"),
    ("rung2/summary_e7_h1", "detach − official", "LOM", "detach", "official"),
    ("rung3/summary_h1", "detach − official", "LOM", "detach", "official"),
    ("rung3b/summary_h1", "detach − official", "LOM", "detach", "official"),
    ("rung3/summary_h1", "rung2id − detach (exploratory)", "LOM", "rung2id", "detach"),
    ("rung2/summary_h2b", "rung2id − rung2 (shared column)", "±1", "rung2id", "rung2"),
    ("long50k/summary_5scenes", "rung2 − detach @10k", "LOM", "rung2", "detach"),
    ("long50k/summary_5scenes", "rung2id − detach @10k", "LOM", "rung2id", "detach"),
    ("long50k/summary_5scenes", "rung2id − rung2 @10k (Δ10)", "LOM", "rung2id", "rung2"),
]
# M3's own layout: R1 = LOM rung2 − detach (rung2id in summary_rung2id); R4 rows "rung2 − detach (shared column)" = ±1
CROSS_R1 = [("rung2/summary", "LOM", "rung2", "detach"), ("rung2/summary_rung2id", "LOM", "rung2id", "detach")]
CROSS_R4 = [("rung2/summary", "±1", "rung2", "detach"), ("rung2/summary_rung2id", "±1", "rung2id", "detach")]
# bike's hue: extra arms against rung2id, as the summaries report them
CROSS_HUE = [("rung2/summary_e5", "LOM: rung2idlum − rung2id", "LOM", "rung2idlum", "rung2id"),
             ("rung2/summary_e5", "varying: rung2idlum − rung2id", "±1", "rung2idlum", "rung2id"),
             ("rung2/summary_e7", "LOM: rung2idmix − rung2id", "LOM", "rung2idmix", "rung2id"),
             ("rung2/summary_e7", "varying: rung2idmix − rung2id", "±1", "rung2idmix", "rung2id"),
             ("rung3/summary", "LOM: rung3 − rung2id", "LOM", "rung3", "rung2id"),
             ("rung3/summary", "varying: rung3 − rung2id", "±1", "rung3", "rung2id"),
             ("rung3b/summary", "LOM: rung3b − rung2id", "LOM", "rung3b", "rung2id"),
             ("rung3b/summary", "varying: rung3b − rung2id", "±1", "rung3b", "rung2id")]

# ------------------------------------------------------------------ the experiment index (every runs.csv row once)
EXPERIMENTS = [  # id, question, [(root, variants)], results doc
    ("Rung 0", "Diagnostics of the official curve", [("rung0", ["baseline", "detach"])], "Rung0_results.md"),
    ("Rung 0.5", "Colour basis × curve detach, a 2×2", [("rung0", ["detachcurve", "frozenbasis"])],
     "Rung0.5_results.md"),
    ("M1", "Varying-exposure set: official and detach (the H2 bar)", [("vexp", ["baseline", "detach"])],
     "M1_vexp_results.md"),
    ("M2", "Exposure-aware dark branch (detachexp)", [("vexp", ["detachexp"])], "Rung2_results.md"),
    ("M3", "Rung 2: H1 on LOM, H2 on the varying set", [("rung2", ["rung2"]), ("vexp", ["rung2", "rung2exp"])],
     "Rung2_results.md"),
    ("M3 5.3", "Head start: F initialised at the identity (rung2id), LOM", [("rung2", ["rung2id"])],
     "Rung2_results.md"),
    ("M5", "H1b, H2b, H3, no prior, overexposure (E1–E4, E6)",
     [("vexp", ["rung2id", "rung2idexp", "rung2att"]), ("rung2", ["rung2att", "rung2noprior"]),
      ("h1b", ["detach", "rung2id"]), ("overexp", ["baseline", "detach", "rung2", "rung2id"])], "M5_results.md"),
    ("E5", "Colour-preserving luminance variant (rung2idlum)",
     [("rung2", ["rung2idlum"]), ("vexp", ["rung2idlum"]), ("overexp", ["rung2idlum"])], "E5_results.md"),
    ("M6", "Rung 3: two zone curves (H4)", [("rung3", ["rung3"]), ("vexp", ["rung3"]), ("overexp", ["rung3"])],
     "M6_results.md"),
    ("M6b", "Rung 3b: anchored zone targets and a tied control (H4b, H4c)",
     [("rung3b", ["rung3b", "rung3bt"]), ("vexp", ["rung3b", "rung3bt"]), ("overexp", ["rung3b"])],
     "M6b_results.md"),
    ("E7", "Fixed colour half-blend (rung2idmix)", [("rung2", ["rung2idmix"]), ("vexp", ["rung2idmix"])],
     "E7_results.md"),
    ("E8", "50k-step budget", [("long50k", ["detach", "rung2", "rung2id"])], "E8_results.md"),
    ("E9", "H2 dose-response at ±2 stops", [("vexp2", ["detach", "rung2", "rung2id"])], "E9_results.md"),
    ("E10", "2D-enhancer targets trained into 3DGS (future work)",
     [("enhfit", ["enhfit", "enhfitrgb", "enhraw", "r2idfix"])], "E10_results.md"),
]
CPU_ONLY = [("A1", "Long curve replay (identity against cdf init)", "M5_results.md"),
            ("A2", "Rung 3 long replay (10k against 50k)", "M6_results.md"),
            ("A3", "Oracle error budget", "results/oracle/summary/tables.md"),
            ("A4", "2D-enhancer targets through the shared curve", "results/enhfit/summary/tables.md"),
            ("A4+", "LOM's other enhancers through A4 (step 1)", "results/enhfit/summary_more/tables.md")]
SLEPT = {("rung0", "sofa_detach_seed1"), ("vexp", "chair_rung2id_seed2")}  # the PC slept (log 2026-10-21, 2026-11-25)


# ------------------------------------------------------------------ small helpers
class Fail(Exception):
    pass


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


_J = {}


def J(rel):
    """A protected summary's numbers.json (cached; its sha256 is recorded as an input)."""
    if rel not in _J:
        p = RESULTS / rel / "numbers.json"
        _J[rel] = json.loads(p.read_text(encoding="utf-8"))
        INPUTS[p] = None
    return _J[rel]


INPUTS = {}


def decisions_text(rel):
    d = J(rel)
    parts = []
    for k in ("decisions", "readings_lines"):
        v = d.get(k)
        if isinstance(v, list):
            parts += [x for x in v if isinstance(x, str)]
    return "\n".join(parts)


def uminus(s: str) -> str:
    return s.replace("-", "−")


def fnd(x, nd, sign=True):
    if x is None or not np.isfinite(x):
        return "n/a"
    return uminus(f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")


def fx(x):
    return uminus(f"{x:+.1f}×") if x is not None and np.isfinite(x) else "—"


def eff_disp(e, nd):
    """'+0.65 (+7.9×)*': effect, × seed noise, * = real (beyond 2× noise)."""
    if e is None or not np.isfinite(e.get("diff", np.nan)):
        return "n/a"
    star = "*" if e.get("real") else ""
    return f"{fnd(e['diff'], nd)} ({fx(e.get('x_noise'))}){star}"


def eff_ascii(e, nd):
    """As the summaries print an effect: '+0.65 (+7.9×)' with ASCII minus."""
    return f"{e['diff']:+.{nd}f} ({e['x_noise']:+.1f}×)"


def pm(m, s, nd):
    return f"{m:.{nd}f} ± {s:.{nd}f}"


def norm(e):
    """An effect dict in any of the summaries' layouts -> {diff, noise, x_noise, real}."""
    d = e.get("diff", e.get("mean"))
    return {"diff": float(d), "noise": float(e["noise"]), "x_noise": float(e["x_noise"]),
            "real": bool(e.get("real", abs(d) > 2 * e["noise"]))}


# ------------------------------------------------------------------ loading
def load_t1(problems):
    runs = {}
    for label, set_, exp, roots in SETS:
        for m in MODELS:
            if m not in roots:
                continue
            a = ab.arm(m, VARIANT[m], [roots[m]], set_=set_, exp_name=exp)
            got = ab.load_arm(a, SCENES, SEEDS, problems)
            if len(got) != len(SCENES) * len(SEEDS):
                problems.append(f"T1 {label}/{m}: {len(got)} of {len(SCENES) * len(SEEDS)} runs")
            runs[(label, m)] = got
    for (label, m), root in EXTRA.items():
        set_ = {"LOM": "lom", "±1": "vexp"}[label]
        runs[(label, m)] = ab.load_arm(ab.arm(m, m, [root], set_=set_), SCENES, SEEDS, problems)
    for v in ENHFIT_ARMS:
        runs[("LOM", v)] = load_enhfit(v, problems)
    for arm_runs in runs.values():
        for r in arm_runs.values():
            for f in ("cfg.json", "rescore/val_summary.json", "diagnostics/rung2_state.json"):
                if (r["dir"] / f).exists():
                    INPUTS[r["dir"] / f] = None
    return runs


def load_enhfit(v, problems):
    """E10's runs: the trainer under e10_train.py's wrapper. Checked: ok row, re-scored against the shared reference
    depth, exp_name low, LOM data, seed, 10k steps."""
    ok = last_ok_minutes(ENHFIT / "runs.csv")
    out = {}
    for sc in SCENES:
        for s in SEEDS:
            r = load_run(ENHFIT, sc, v, s, ok)
            if r is None:
                problems.append(f"enhfit: {run_name(sc, v, s)} missing, not re-scored or no ok row")
                continue
            c = r["cfg"]
            want = (ab.SET_DATA["lom"] / sc).resolve()
            if ab.as_path(c["data_dir"]) != want or c.get("exp_name", "low") != "low" or int(c["seed"]) != s \
                    or int(c["max_steps"]) != 10_000:
                problems.append(f"enhfit: {r['dir'].name}: data, exp_name, seed or steps differ")
            ref = (RUNG0 / run_name(sc, "baseline", 0)).resolve()
            if ab.as_path(r["val"]["ref_depth_run"]) != ref:
                problems.append(f"enhfit: {r['dir'].name}: reference depth differs")
            out[(sc, s)] = r
    return out


def run_value(r, key):
    if key == "params":
        return float(curve_params(r))
    return ab.value(r, key)


def per_seed(runs, cell, key, g):
    arm = runs[cell]
    return np.array([np.mean([run_value(arm[(sc, s)], key) for sc in MEMBERS[g]]) for s in SEEDS], float)


# ------------------------------------------------------------------ check 2
def cross_checks(runs):
    rows = []

    def cmp(src, label, g, m, mine, theirs):
        for q in ("diff", "noise"):
            d = abs(mine[q] - float(theirs[q] if q in theirs else theirs["mean"]))
            rows.append({"source": src, "label": label, "group": g, "metric": m, "q": q, "abs_diff": d})

    for rel, lab, st, a, b in CROSS:
        eff = J(rel)["effects"][lab]
        for g, by in eff.items():
            if g not in GROUPS or g not in MEMBERS:
                continue
            for m in VAL:
                if m in by:
                    mine = ab.effect(per_seed(runs, (st, a), m, g), per_seed(runs, (st, b), m, g))
                    cmp(rel, lab, g, m, mine, by[m])
    for rel, st, a, b in CROSS_R1:
        for g, by in J(rel)["R1_rung2_minus_detach"].items():
            for m in VAL:
                mine = ab.effect(per_seed(runs, (st, a), m, g), per_seed(runs, (st, b), m, g))
                cmp(rel, "R1", g, m, mine, by[m])
    for rel, st, a, b in CROSS_R4:
        for row in J(rel)["R4"]:
            if row["effect"] == "rung2 − detach (shared column)" and row["metric"] in VAL:
                g, m = row["scene"], row["metric"]
                mine = ab.effect(per_seed(runs, (st, a), m, g), per_seed(runs, (st, b), m, g))
                cmp(rel, "R4 shared column", g, m, mine, {"diff": row["mean"], "noise": row["noise"]})
    for rel, lab, st, a, b in CROSS_HUE:
        by = J(rel)["effects"][lab]["bike"]
        for m in VAL + ["hue_err_sat_deg"]:
            if m in by:
                mine = ab.effect(per_seed(runs, (st, a), m, "bike"), per_seed(runs, (st, b), m, "bike"))
                cmp(rel, lab, "bike", m, mine, by[m])
    by_e10 = J("enhfit/summary_e10")["effects"]["R1"]
    for g in GROUPS:
        for m in VAL:
            mine = ab.effect(per_seed(runs, ("LOM", "enhfit"), m, g), per_seed(runs, ("LOM", "rung2id"), m, g))
            cmp("enhfit/summary_e10", "R1 enhfit − rung2id", g, m, mine, by_e10[g][m])
    hs = J("rung2/summary_headstart_seeds012")["validation"]
    for key, arms in hs.items():
        sc, m = key.split("/")
        if m not in VAL:
            continue
        for model in ("rung2id", "rung2", "detach"):
            mine = per_seed(runs, ("LOM", model), m, sc)
            for i, (x, y) in enumerate(zip(mine, arms[model])):
                rows.append({"source": "rung2/summary_headstart_seeds012", "label": f"{model} seed {SEEDS[i]}",
                             "group": sc, "metric": m, "q": "value", "abs_diff": abs(float(x) - float(y))})
    return rows


# ------------------------------------------------------------------ T1
def build_t1(runs):
    data, tables = {}, {}
    for g_label, groups in (("pooled", ["pooled"]), ("no_shrub", ["pooled_no_shrub"]), ("scenes", list(SCENES))):
        rows = []
        for g in groups:
            for label, _, _, roots in SETS:
                for m in MODELS:
                    row = [g, label, m] if g_label == "scenes" else [SET_NOTE[label], m]
                    if m not in roots:
                        rows.append(row + ["not run"] * 4 + ["—", "—"])
                        continue
                    cell = {}
                    for k in VAL:
                        x = per_seed(runs, (label, m), k, g)
                        cell[k] = {"mean": float(x.mean()), "sd": float(x.std(ddof=1)), "per_seed": x.tolist()}
                    params = [run_value(runs[(label, m)][(sc, 0)], "params") for sc in MEMBERS[g]]
                    mins = [ab.value(r, "minutes") for (sc, s), r in runs[(label, m)].items() if sc in MEMBERS[g]]
                    mins = [x for x in mins if np.isfinite(x)]
                    cell["params"] = [int(p) for p in params]
                    cell["minutes_mean"] = float(np.mean(mins))
                    cell["minutes_n"] = len(mins)
                    data.setdefault(label, {}).setdefault(m, {})[g] = cell
                    ptxt = f"{min(params):,.0f}" if min(params) == max(params) else \
                        f"{min(params):,.0f}–{max(params):,.0f}"
                    rows.append(row + [pm(cell[k]["mean"], cell[k]["sd"], MND[k]) for k in VAL]
                                + [ptxt, f"{cell['minutes_mean']:.1f}"])
        head = (["Data", "Model"] if g_label != "scenes" else ["Scene", "Data", "Model"]) + \
            [MNAME[k] for k in VAL] + ["Curve params", "Min/run"]
        tables[g_label] = (head, rows)
    return data, tables


# ------------------------------------------------------------------ T2: the source map
C, X, P = "confirmatory", "pre-registered exploratory", "post hoc"


def at(rel, *path):
    o = J(rel)
    for k in path:
        o = o[k]
    return o


def r4(rel, prefix, scene, metric):
    for row in J(rel)["R4"]:
        if row["effect"].startswith(prefix) and row["scene"] == scene and row["metric"] == metric:
            return norm(row)
    raise Fail(f"{rel}: no R4 row {prefix!r} {scene} {metric}")


def guess(rel, rid):
    m = re.search(r"guess ([a-z ]+)\)", at(rel, "readings", rid, "what"))
    return m.group(1) if m else None


def source_map():
    """One dict per reading. eff: () -> effect dict or None; expect: () -> substring of the summary's decision text;
    vtext: substring proving the verdict in the summary (or vdoc); claude: substring of CLAUDE.md."""
    S = []

    def add(**kw):
        kw.setdefault("note", lambda: "")
        kw.setdefault("expect", None)
        kw.setdefault("vdoc", None)
        kw.setdefault("claude", None)
        kw.setdefault("pred", None)
        kw.setdefault("nd", 2)
        S.append(kw)

    lom_bm = ("pooled", "psnr_gtmean")
    # ---- confirmatory
    add(id="H1", cls=C, claim="On LOM, Rung 2 matches detach within the detectable effect",
        comp="rung2 − detach, LOM", metric="bm PSNR, bike (the check that fails)", src="rung2/summary",
        eff=lambda: norm(at("rung2/summary", "R1_rung2_minus_detach", "bike", "psnr_gtmean")),
        verdict="not supported", vtext="bike: fails: bm PSNR -> **not supported**", claude="**H1 is not**",
        prereg="M2_rung2_plan.md 6.5 (2026-11-11)",
        note=lambda: "pooled bm PSNR " + eff_disp(norm(at("rung2/summary", "R1_rung2_minus_detach", *lom_bm)), 2))
    add(id="H2", cls=C, claim="On the varying set, Rung 2 beats detach", comp="curve-model main effect, ±1 (2×2)",
        metric="bm PSNR, pooled", src="rung2/summary", eff=lambda: r4("rung2/summary", "curve model", "pooled",
                                                                       "psnr_gtmean"),
        expect=lambda e: f"{e['diff']:+.2f} dB ({e['x_noise']:+.1f}×", verdict="supported",
        vtext="-> **supported**", claude="**H2 is supported**", prereg="M2_rung2_plan.md 6.5 (2026-11-11)",
        note=lambda: "pooled leak, rung2 − detach " + eff_disp(norm(at("rung2/summary", "R5a_leak_rung2_minus_detach",
                                                                          "pooled")), 3))
    add(id="H1b", cls=C, claim="The identity-init variant meets the H1 rule on fresh seeds 3–5",
        comp="rung2id − detach, LOM, seeds 3–5", metric="bm PSNR, pooled", src="h1b/summary",
        eff=lambda: norm(at("h1b/summary", "effects", "rung2id − detach", *lom_bm)),
        expect=lambda e: f"{at('h1b/summary', 'h1', 'n_pass')} of 12 checks meet", verdict="supported",
        vtext="-> **supported**", claude="H1b **supported**", prereg="log 2026-11-24 (M5 readings)",
        note=lambda: f"{at('h1b/summary', 'h1', 'n_pass')} of 12 checks meet")
    add(id="H1-over", cls=C, claim="The H1 rule holds on LOM's overexposure set", comp="rung2 − detach, over_exp",
        metric="bm PSNR, pooled", src="overexp/summary",
        eff=lambda: norm(at("overexp/summary", "effects", "rung2 − detach", *lom_bm)),
        expect=lambda e: f"{at('overexp/summary', 'h1', 'n_pass')} of 12 checks meet", verdict="not supported",
        vtext="-> **not supported**", claude="H1-over **not supported**", prereg="log 2026-11-24 (M5 readings)",
        note=lambda: f"{at('overexp/summary', 'h1', 'n_pass')} of 12 checks meet; detach − official "
                     + eff_disp(norm(at("overexp/summary", "effects", "detach − official", *lom_bm)), 2))
    add(id="H2b(a)", cls=C, claim="The identity init helps on the varying set", comp="init main effect, ±1 (2×2)",
        metric="bm PSNR, pooled", src="rung2/summary_h2b",
        eff=lambda: norm(at("rung2/summary_h2b", "effects", "init (H2b(a))", *lom_bm)),
        expect=lambda e: eff_ascii(e, 2), verdict="confirmed", vtext="-> **confirmed**", claude="H2b(a) confirmed",
        prereg="log 2026-11-24 (M5 readings)")
    add(id="H2b(b)", cls=C, claim="The H2 rule holds for the identity-init variant", comp="curve-model main effect "
        "with rung2id, ±1 (2×2)", metric="bm PSNR, pooled", src="rung2/summary_rung2id",
        eff=lambda: r4("rung2/summary_rung2id", "curve model", "pooled", "psnr_gtmean"),
        expect=lambda e: f"{e['diff']:+.2f} dB ({e['x_noise']:+.1f}×", verdict="supported",
        vtext="-> **supported**", claude="H2b(b) supported", prereg="log 2026-11-24 (M5 readings)")
    add(id="H2 ±2", cls=C, claim="H2's rule replicates at ±2 stops", comp="rung2 − detach, ±2",
        metric="bm PSNR, pooled", src="vexp2/summary",
        eff=lambda: norm(at("vexp2/summary", "effects", "±2: rung2 − detach", *lom_bm)),
        expect=lambda e: eff_ascii(e, 2), verdict="replicates", vtext="-> **replicates**",
        claude="H2 **replicates**", prereg="log 2026-12-03 (E7/E8/E9/V1 step 1)")
    add(id="E9 I", cls=C, claim="Rung 2's advantage over detach grows with the exposure spread",
        comp="(rung2 − detach)@±2 − (rung2 − detach)@±1", metric="bm PSNR, pooled (four-arm noise)",
        src="vexp2/summary",
        eff=lambda: norm(at("vexp2/summary", "interactions", "I[rung2]: (rung2 − detach)@±2 − (rung2 − detach)@±1",
                            *lom_bm)),
        expect=lambda e: "I = " + eff_ascii(e, 2), verdict="grows", vtext="-> **grows**", claude="**grows**",
        pred="grows", prereg="log 2026-12-03 (E7/E8/E9/V1 step 1)")
    add(id="H3", cls=C, claim="Sending the image loss into the exposures s_k changes quality",
        comp="rung2att − rung2, LOM", metric="bm PSNR, pooled", src="rung2/summary_h3",
        eff=lambda: norm(at("rung2/summary_h3", "effects", "LOM: rung2att − rung2", *lom_bm)),
        verdict="no effect", vtext="**H3 (restated):** **no effect**", claude="**no effect** (LOM +0.08 dB",
        prereg="log 2026-11-24 (M5 readings)",
        note=lambda: "±1: " + eff_disp(norm(at("rung2/summary_h3", "effects", "varying: rung2att − rung2",
                                               *lom_bm)), 2))
    add(id="E5", cls=C, claim="Applying F to luminance fixes bike's hue without a cost",
        comp="rung2idlum − rung2id", metric="hue error (°), bike, ±1", src="rung2/summary_e5",
        eff=lambda: norm(at("rung2/summary_e5", "e5", "bike_hue_varying")),
        expect=lambda e: eff_ascii(e, 2), verdict="fixes at a cost", vtext="**fixes at a cost**",
        claude="**fixes at a cost**", prereg="log 2026-11-25 (E5 readings)",
        note=lambda: "costs: " + "; ".join(at("rung2/summary_e5", "e5", "costs")).replace(" *", "").replace("-", "−"))
    add(id="E5 adopt", cls=C, claim="E5's adoption rule: rung2idlum replaces rung2id as M6's base",
        comp="rung2idlum − rung2id, LOM", metric="SSIM, pooled", src="rung2/summary_e5",
        eff=lambda: norm(at("rung2/summary_e5", "effects", "LOM: rung2idlum − rung2id", "pooled", "ssim")),
        expect=lambda e: "LOM SSIM " + eff_ascii(e, 4), verdict="not adopted",
        vtext="**M6 builds on rung2id; E5 is reported as an ablation**", claude="not adopted",
        prereg="log 2026-11-25 (E5 readings)", nd=4)
    add(id="H4", cls=C, claim="Rung 3 (two zone curves, mixed per pixel) changes quality", comp="rung3 − rung2id, LOM",
        metric="bm PSNR, pooled", src="rung3/summary",
        eff=lambda: norm(at("rung3/summary", "effects", "LOM: rung3 − rung2id", *lom_bm)),
        expect=lambda e: "LOM pooled bm PSNR " + eff_ascii(e, 2), verdict="hurts", vtext="**H4 (plan 4.1):** **hurts**",
        claude="**hurts** (pooled bm PSNR", prereg="log 2026-11-26 (M6 step 1)",
        note=lambda: "±1: " + eff_disp(norm(at("rung3/summary", "effects", "varying: rung3 − rung2id", *lom_bm)), 2))
    add(id="H4b", cls=C, claim="With anchored targets, letting the two curves separate changes quality",
        comp="rung3b − rung3bt, LOM", metric="bm PSNR, pooled", src="rung3b/summary",
        eff=lambda: norm(at("rung3b/summary", "effects", "LOM: L_a = rung3b − rung3bt (H4b)", *lom_bm)),
        expect=lambda e: "LOM pooled bm PSNR " + eff_ascii(e, 2), verdict="mixed", vtext="-> **mixed**",
        claude="H4b **mixed**", prereg="log 2026-12-02 (M6b step 1)",
        note=lambda: "harm: varying sofa bm PSNR; ±1 pooled bm "
                     + eff_disp(norm(at("rung3b/summary", "effects", "varying: L_a = rung3b − rung3bt (H4b)",
                                        *lom_bm)), 2))
    add(id="H4c", cls=C, claim="M6's loss comes from its zone targets' brightness allocation",
        comp="interaction (rung3b − rung3bt) − (rung3 − rung2id), LOM", metric="bm PSNR, pooled (four-arm noise)",
        src="rung3b/summary", eff=lambda: norm(at("rung3b/summary", "interaction", "LOM", *lom_bm)),
        expect=lambda e: "I = L_a − L_z " + eff_ascii(e, 2), verdict="explained", vtext="**H4c (plan 4.2):** **explained**",
        claude="H4c **explained**", pred="explained", prereg="log 2026-12-02 (M6b step 1)",
        note=lambda: f"R′ {at('rung3b/summary', 'ratios', 'LOM', 'pooled', 'R_prime'):.2f} (LOM), "
                     f"{at('rung3b/summary', 'ratios', 'varying', 'pooled', 'R_prime'):.2f} (±1)")
    add(id="E8 R1", cls=C, claim="rung2id's 10k gain over rung2 closes with a 50k budget",
        comp="rung2id − rung2 at 50k (Δ50)", metric="bm PSNR, pooled (four decision scenes)", src="long50k/summary",
        eff=lambda: norm(at("long50k/summary", "R1", "delta50")), expect=lambda e: eff_ascii(e, 3),
        verdict="closes", vtext="-> **closes**", claude="R1 **closes**", pred="closes", nd=3,
        prereg="log 2026-12-03 (E7/E8/E9/V1 step 1)",
        note=lambda: "Δ10 " + eff_disp(norm(at("long50k/summary", "R1", "delta10")), 3))
    add(id="old H3", cls=C, claim="A fixed RGB colour basis removes the hue flips and explains most of the detach gain",
        comp="Rung 0.5 2×2 (basis × curve detach), LOM", metric="share of the bm detach gain, pooled",
        src="rung0/summary_rung05", eff=lambda: None, verdict="not supported",
        vdoc=(GUIDES / "Rung0.5_results.md", "**H3 is not supported.**"), vtext=None,
        claude="Old H3", prereg="Rung0.5_diagnostics_plan.md",
        note=lambda: "freezing the basis explains {:.0f}–{:.0f}% (needs ≥ 75%); detaching the curve {:.0f}%".format(
            *sorted(100 * x for x in [rung05_share("share_freeze_last"), rung05_share("share_freeze_first")]),
            100 * rung05_share("share_curve_first")))
    # ---- pre-registered exploratory
    add(id="E7", cls=X, claim="A fixed ½ RGB + ½ luminance blend changes quality", comp="rung2idmix − rung2id, LOM",
        metric="bm PSNR, pooled", src="rung2/summary_e7",
        eff=lambda: norm(at("rung2/summary_e7", "effects", "LOM: rung2idmix − rung2id", *lom_bm)),
        expect=lambda e: "LOM pooled bm PSNR " + eff_ascii(e, 2), verdict="mixed", vtext="**Verdict** (pooled = five "
        "scenes; without shrub reported above): **mixed**", claude="**mixed**. Help on both sets",
        prereg="log 2026-12-03 (E7/E8/E9/V1 step 1)", note=lambda: "harm: pooled SSIM on both sets (shrub)")
    add(id="E8 R1b", cls=X, claim="Inside the 50k runs, the 10k gap is smaller than Δ10",
        comp="rung2id − rung2 at the 10k checkpoint of the 50k runs", metric="bm PSNR, pooled (four decision scenes)",
        src="long50k/summary", eff=lambda: norm(at("long50k/summary", "R1b", "delta_10k_in_50k")),
        expect=lambda e: eff_ascii(e, 3), verdict="smaller than Δ10", vtext="predicted: smaller than Δ10; it is",
        pred="smaller than Δ10", nd=3, prereg="log 2026-12-03 (E7/E8/E9/V1 step 1)")
    hue = [("M6 4.2", "rung3/summary", "LOM: rung3 − rung2id", "fixes at a cost", "**fixes at a cost**",
            "Bike's hue \"fixes at a cost\"", "log 2026-11-26 (M6 step 1)", "rung3 − rung2id, LOM"),
           ("M6b 4.3", "rung3b/summary", "LOM: L_a = rung3b − rung3bt (H4b)", "no fix", "**no fix**",
            "Bike's hue: no fix", "log 2026-12-02 (M6b step 1)", "rung3b − rung3bt, LOM"),
           ("E7 hue", "rung2/summary_e7", "LOM: rung2idmix − rung2id", "fixes", "-> **fixes**",
            "Bike's hue **fixes**", "log 2026-12-03 (E7/E8/E9/V1 step 1)", "rung2idmix − rung2id, LOM")]
    for rid, rel, lab, v, vt, cl, pr, comp in hue:
        add(id=rid, cls=X, claim="Bike's hue error falls (\"fixes\") without a bike bm PSNR cost", comp=comp,
            metric="hue error (°), bike", src=rel,
            eff=(lambda rel=rel, lab=lab: norm(at(rel, "effects", lab, "bike", "hue_err_sat_deg"))),
            expect=lambda e: "LOM " + eff_ascii(e, 2), verdict=v, vtext=vt, claude=cl, prereg=pr)
    mech = [("M6 4.3", "rung3/summary", "log 2026-11-27 (M6 step 3, test 5)", "\"as predicted\""),
            ("M6b 4.4", "rung3b/summary", "log 2026-12-02 (M6b step 3)", "4.4: as predicted"),
            ("E7 mech", "rung2/summary_e7", "log 2026-12-03 (E7/E8/E9/V1 step 1)", "mechanism check is **as predicted**")]
    for rid, rel, pr, cl in mech:
        add(id=rid, cls=X, claim="The saturation change follows the photo-only preview's predicted direction",
            comp="validation saturation ratio, decision scenes", metric="scenes as predicted", src=rel,
            eff=lambda: None, verdict="as predicted", vtext="-> **as predicted**", claude=cl,
            pred="as predicted", prereg=pr, note=(lambda rel=rel: mech_count(rel)))
    for p in ("P1", "P2", "P3", "P4", "P5"):
        add(id="A3 " + p, cls=X, claim=A3_CLAIM[p], comp="least-squares fits to the GT (deterministic)",
            metric="bm PSNR gap", src="oracle/summary", eff=lambda: None, verdict=at("oracle/summary", "verdicts", p),
            vtext=f"-> **{at('oracle/summary', 'verdicts', p)}**", claude=A3_CLAUDE[p], pred="holds",
            prereg="log 2026-12-02 (A3 predictions)", note=(lambda p=p: a3_note(p)))
    zd = ("readings", "by_enhancer", "enh_zerodce")
    for q, pred in (("Q1", "beats"), ("Q2a", "level"), ("Q2b", "level"), ("Q3", "carries")):
        add(id="A4 " + q, cls=X, claim=A4_CLAIM[q], comp="Zero-DCE target, anchored (deterministic)",
            metric="bm PSNR gap" + (", chair" if q == "Q3" else ", pooled"), src="enhfit/summary", eff=lambda: None,
            verdict=at("enhfit/summary", *zd, "verdict", q), vtext=f"-> **{at('enhfit/summary', *zd, 'verdict', q)}**",
            claude=f"{q} **{at('enhfit/summary', *zd, 'verdict', q)}**", pred=pred,
            prereg="log 2026-12-06 (A4/E10 step 0)",
            note=(lambda q=q: fnd(at("enhfit/summary", *zd, "gaps", q, "chair" if q == "Q3" else "pooled"), 2)
                  + " dB"))
    for rid, cl in (("R0", "R0 (`r2idfix` − `rung2id`) **hurts**"), ("R1", "R1 (`enhfit` − `rung2id`) **mixed**"),
                    ("R1b", "R1b (`enhfit` − `r2idfix`) **mixed**"), ("R2", "R2 (`enhfit` − `enhraw`) **hurts**"),
                    ("R3", "R3 (`enhfitrgb` − `enhfit`) **no effect**")):
        add(id="E10 " + rid, cls=X, claim=E10_CLAIM[rid],
            comp=at("enhfit/summary_e10", "readings", rid, "comparison") + ", LOM", metric="bm PSNR, pooled",
            src="enhfit/summary_e10",
            eff=(lambda rid=rid: norm(at("enhfit/summary_e10", "effects", rid, *lom_bm))),
            verdict=at("enhfit/summary_e10", "readings", rid, "verdict"), vtext=None, claude=cl,
            pred=guess("enhfit/summary_e10", rid), prereg="log 2026-12-06 (A4/E10 step 0)",
            note=(lambda rid=rid: "harm: " + "; ".join(at("enhfit/summary_e10", "readings", rid, "harm"))
                  .replace("-", "−") if at("enhfit/summary_e10", "readings", rid, "harm") else ""))
    add(id="A4+ S1", cls=X, claim="LOM's other enhancers beat Zero-DCE as a target",
        comp="O-R2(T_a, e) − O-R2(T_a, Zero-DCE), e = IAT, LLVE, RetinexNet", metric="bm PSNR, pooled",
        src="enhfit/summary_more", eff=lambda: None, verdict=s1_verdict(), vtext=None,
        claude=None, pred="worse", prereg="log 2026-12-07 (A4+ step 1 readings)", note=lambda: s1_note())
    # ---- post hoc
    add(id="head start", cls=P, claim="Initialising F at the identity (rung2id) beats the cdf init on LOM",
        comp="rung2id − rung2, LOM, seeds 0–2", metric="bm PSNR, pooled", src="rung2/summary_headstart_seeds012",
        eff=lambda: headstart(), verdict="init effect confirmed", vtext=None, claude="exploratory (post hoc)",
        prereg="M2_rung2_plan.md 5.3; judged post hoc (2026-11-16)", nd=3,
        note=lambda: "not adopted: F never converges to the cdf one (A1: early stopping)")
    add(id="R2-PH", cls=P, claim="The H1 rule at 50k with the one diverged detach run left out",
        comp="rung2 − detach at 50k, buu on 2 seeds", metric="bm PSNR, pooled (four decision scenes)",
        src="long50k/summary", eff=lambda: norm(at("long50k/summary", "R2_posthoc", "rung2", "pooled_bm")),
        expect=lambda e: eff_ascii(e, 3), verdict=f"{at('long50k/summary', 'R2_posthoc', 'rung2', 'n_pass')} of 12",
        vtext="meets 11 of 12 checks", claude="R2-PH", nd=3, prereg="added 2026-12-04, not pre-registered",
        note=lambda: "rung2id: " + eff_disp(norm(at("long50k/summary", "R2_posthoc", "rung2id", "pooled_bm")), 3))
    add(id="A4+ D", cls=P, claim="Where one enhancer's per-view outputs drift most, one shared curve beats per-view "
        "curves against the GT", comp="drift index D against Q2b, 5 enhancer × scene cells", metric="—",
        src="enhfit/summary_more", eff=lambda: None, verdict="observed (post hoc)", vtext=None, claude=None,
        prereg="log 2026-12-07 (A4+ step 1 results)", note=lambda: "pattern read after the results; see the log")
    return S


A3_CLAIM = {"P1": "Per-view curves beat one curve + exposure by < 0.5 dB with perfect targets",
            "P2": "Two zone curves gain < 0.5 dB pooled with perfect targets",
            "P3": "The target costs more than locality could gain, in every decision scene",
            "P4": "A luminance-only curve fits worse than RGB, in every decision scene",
            "P5": "Per-channel curves gain < 0.5 dB, in every decision scene"}
A3_CLAUDE = {"P1": "P1 holds", "P2": "P2 holds", "P3": "P3 holds", "P4": "P4 and P5 fail", "P5": "P4 and P5 fail"}
E10_CLAIM = {"R0": "Freezing rung2id's own target (r2idfix) changes nothing against the evolving one",
             "R1": "Training on the shared-curve fit of the Zero-DCE target improves on rung2id",
             "R1b": "The shared-curve Zero-DCE target improves on rung2id's own target, both fixed",
             "R2": "The shared-curve projection improves on the raw Zero-DCE output",
             "R3": "Per-channel curves on the Zero-DCE target improve on the shared curve"}
A4_CLAIM = {"Q1":"The shared-curve fit of the anchored enhancer target beats rung2id's own target",
            "Q2a": "The shared-curve projection keeps the target's quality (net)",
            "Q2b": "One shared curve loses little against per-view curves on the same target",
            "Q3": "Per-channel curves carry chair's colour gain"}


def rung05_share(key):
    for x in J("rung0/summary_rung05")["shares"]:
        if x["scene"] == "pooled" and x["metric"] == "psnr_gtmean":
            return float(x[key])
    raise Fail("rung0/summary_rung05: no pooled bm share")


def mech_count(rel):
    line = [x for x in decisions_text(rel).splitlines() if "**Mechanism check" in x][0]
    n_hold = len(re.findall(r": holds", line))
    m = re.search(r"(\d+) of (\d+)", line)
    return f"{m.group(1)} of {m.group(2)} scenes" if m else f"{n_hold} of {n_hold} scenes with a prediction"


def a3_note(p):
    g = at("oracle/summary", "gaps_bm")
    dec = ["buu", "chair", "sofa", "bike"]
    if p == "P1":
        sc = max(dec, key=lambda s: g["O-view − O-R2"][s])
        return f"largest {fnd(g['O-view − O-R2'][sc], 2)} dB ({sc})"
    if p == "P2":
        return f"pooled {fnd(g['O-R3 − O-R2']['pooled'], 2)} dB"
    if p == "P3":
        sc = min(dec, key=lambda s: g["O-R2 − actual"][s] - g["O-R3 − O-R2"][s])
        return f"tightest {sc}: {fnd(g['O-R2 − actual'][sc], 2)} against {fnd(g['O-R3 − O-R2'][sc], 2)} dB"
    if p == "P4":
        bad = [s for s in dec if g["O-lum − O-R2"][s] >= 0]
        return "O-lum − O-R2 ≥ 0 in " + ", ".join(f"{s} {fnd(g['O-lum − O-R2'][s], 2)}" for s in bad)
    bad = [s for s in dec if g["O-RGB − O-R2"][s] >= 0.5]
    return "O-RGB − O-R2 ≥ 0.5 in " + ", ".join(f"{s} {fnd(g['O-RGB − O-R2'][s], 2)}" for s in bad)


S1_NAMES = {"enh_IAT": "IAT", "enh_LLVE": "LLVE", "enh_RetiNexNet": "RetinexNet"}


def s1_verdict():
    vs = {at("enhfit/summary_more", "S1", k, "verdict") for k in S1_NAMES}
    return f"{vs.pop()} (all three)" if len(vs) == 1 else "mixed"


def s1_note():
    return ", ".join(f"{n} {fnd(at('enhfit/summary_more', 'S1', k, 'gaps', 'pooled'), 2)}" for k, n in S1_NAMES.items()) \
        + " dB"


def headstart():
    d, noise, x = J("rung2/summary_headstart_seeds012")["decisions"]["pooled"]["bm"]
    return {"diff": d, "noise": noise, "x_noise": x, "real": abs(d) > 2 * noise}


def build_t2(problems):
    claude = CLAUDE_MD.read_text(encoding="utf-8")
    rows, data = [], []
    for s in source_map():
        e = s["eff"]()
        if s["expect"] is not None and e is not None:
            want = s["expect"](e)
            if want not in decisions_text(s["src"]):
                problems.append(f"T2 {s['id']}: {want!r} not in {s['src']}'s decision text")
        if s["vtext"] is not None and s["vtext"] not in decisions_text(s["src"]):
            problems.append(f"T2 {s['id']}: verdict text {s['vtext']!r} not in {s['src']}")
        if s["vdoc"] is not None and s["vdoc"][1] not in s["vdoc"][0].read_text(encoding="utf-8"):
            problems.append(f"T2 {s['id']}: {s['vdoc'][1]!r} not in {s['vdoc'][0].name}")
        if s["claude"] is not None and s["claude"] not in claude:
            problems.append(f"T2 {s['id']}: {s['claude']!r} not in CLAUDE.md")
        pred = s["pred"]
        matched = "—" if pred is None else ("yes" if pred == s["verdict"].split(" (")[0] else "no")
        if s["id"].startswith("A3 "):
            matched = "yes" if s["verdict"] == "holds" else "no"
        nd = s["nd"]
        row = {"ID": s["id"], "Class": s["cls"], "Claim": s["claim"], "Comparison": s["comp"], "Metric": s["metric"],
               "Effect": fnd(e["diff"], nd) if e else "—", "Noise": f"{e['noise']:.{nd}f}" if e else "—",
               "× noise": fx(e["x_noise"]) if e else "—", "Verdict": s["verdict"],
               "Logged prediction": pred or "none logged", "Matched": matched, "Note": s["note"](),
               "Pre-registered": s["prereg"], "Source": f"results/{s['src']}/numbers.json"}
        rows.append(row)
        data.append({**row, "effect": e})
    return rows, data


# ------------------------------------------------------------------ T3
T3 = {
    "T3a": ("Ablations on the rung2 (cdf-init) base", [
        ("rung2/summary_noprior", "rung2noprior − rung2", "LOM", "no shape prior (E4)", "reported only"),
        ("rung2/summary_h3", "LOM: rung2att − rung2", "LOM", "s_k attached to the image loss (E2, H3)", "no effect"),
        ("rung2/summary_h3", "varying: rung2att − rung2", "±1", "s_k attached to the image loss (E2, H3)",
         "no effect")]),
    "T3b": ("Ablations on the rung2id (identity-init) base", [
        ("rung2/summary_e5", "LOM: rung2idlum − rung2id", "LOM", "F on luminance (E5)", "fixes at a cost"),
        ("rung2/summary_e5", "varying: rung2idlum − rung2id", "±1", "F on luminance (E5)", "fixes at a cost"),
        ("rung2/summary_e5", "over_exp: rung2idlum − rung2id (exploratory)", "over_exp", "F on luminance (E5)",
         "exploratory"),
        ("rung2/summary_e7", "LOM: rung2idmix − rung2id", "LOM", "½ RGB + ½ luminance (E7)", "mixed"),
        ("rung2/summary_e7", "varying: rung2idmix − rung2id", "±1", "½ RGB + ½ luminance (E7)", "mixed"),
        ("rung3/summary", "LOM: rung3 − rung2id", "LOM", "Rung 3: two zone curves (M6, H4)", "hurts"),
        ("rung3/summary", "varying: rung3 − rung2id", "±1", "Rung 3: two zone curves (M6, H4)", "hurts"),
        ("rung3/summary", "over_exp: rung3 − rung2id (exploratory)", "over_exp", "Rung 3: two zone curves (M6)",
         "exploratory"),
        ("rung3b/summary", "LOM: A = rung3bt − rung2id", "LOM", "anchored targets, tied curves (M6b, A)", "reported"),
        ("rung3b/summary", "LOM: L_a = rung3b − rung3bt (H4b)", "LOM", "curves free vs tied (M6b, H4b)", "mixed"),
        ("rung3b/summary", "LOM: rung3b − rung2id", "LOM", "Rung 3b against the base (M6b)", "reported"),
        ("rung3b/summary", "varying: A = rung3bt − rung2id", "±1", "anchored targets, tied curves (M6b, A)",
         "reported"),
        ("rung3b/summary", "varying: L_a = rung3b − rung3bt (H4b)", "±1", "curves free vs tied (M6b, H4b)", "mixed"),
        ("rung3b/summary", "varying: rung3b − rung2id", "±1", "Rung 3b against the base (M6b)", "reported")]),
    "T3c": ("Budget: 50k steps (E8; pooled = the four decision scenes, as logged)", [
        ("long50k/summary", "rung2id − rung2 @50k (R1)", "LOM", "rung2id − rung2 at 50k (R1, Δ50)", "closes"),
        ("long50k/summary", "rung2id − rung2 @10k (Δ10)", "LOM", "rung2id − rung2 at 10k (Δ10)", "reference"),
        ("long50k/summary", "rung2 − detach @50k (R2)", "LOM", "rung2 − detach at 50k (R2)", "11 of 12"),
        ("long50k/summary", "rung2id − detach @50k (R2)", "LOM", "rung2id − detach at 50k (R2)", "11 of 12"),
        ("long50k/summary", "rung2 − detach @50k (R2-PH, diverged runs left out)", "LOM",
         "rung2 − detach at 50k, diverged run left out (R2-PH, post hoc)", "11 of 12"),
        ("long50k/summary", "rung2id − detach @50k (R2-PH, diverged runs left out)", "LOM",
         "rung2id − detach at 50k, diverged run left out (R2-PH, post hoc)", "11 of 12"),
        ("long50k/summary", "rung2: 50k − 10k", "LOM", "rung2: 50k − 10k (R3)", "reported"),
        ("long50k/summary", "rung2id: 50k − 10k", "LOM", "rung2id: 50k − 10k (R3)", "reported"),
        ("long50k/summary", "detach: 50k − 10k", "LOM", "detach: 50k − 10k (R3)", "reported")]),
}


def build_t3(problems):
    out, data = {}, {}
    for key, (title, rows_in) in T3.items():
        rows = []
        for rel, lab, st, what, reading in rows_in:
            eff = J(rel)["effects"][lab]
            g = "pooled"
            cells = [eff_disp(norm(eff[g][m]), MND[m]) if m in eff[g] else "n/a" for m in VAL]
            if key == "T3c":  # E8 pooled = the four decision scenes already
                rows.append([what, st] + cells + [reading])
            else:
                ns = eff["pooled_no_shrub"]["psnr_gtmean"]
                rows.append([what, st] + cells + [eff_disp(norm(ns), 2), reading])
            data.setdefault(key, []).append({"source": rel, "label": lab, "set": st, "reading": reading,
                                             **{m: eff[g].get(m) for m in VAL}})
        head = ["Change", "Data"] + [MNAME[m] for m in VAL] + ([] if key == "T3c" else ["bm PSNR w/o shrub"]) \
            + ["Reading"]
        out[key] = (title, head, rows)
    return out, data


# ------------------------------------------------------------------ T4
ORACLE = ["O-R2", "O-view", "O-R3", "O-RGB", "O-lum", "actual"]
ORACLE_NOTE = {"O-R2": "one shared curve + exposure (Rung 2's class)", "O-view": "one curve per view",
               "O-R3": "two zone curves (Rung 3's class)", "O-RGB": "per-channel curves",
               "O-lum": "curve on luminance", "actual": "rung2id's own pseudo-targets"}
ENH = [("enhfit/summary", "enh_zerodce", "Zero-DCE", "2020"), ("enhfit/summary", "enh_SCI", "SCI", "2022"),
       ("enhfit/summary", "enh_MBLLEN", "MBLLEN", "2018"), ("enhfit/summary_more", "enh_IAT", "IAT", "2022"),
       ("enhfit/summary_more", "enh_LLVE", "LLVE", "2021"), ("enhfit/summary_more", "enh_RetiNexNet", "RetinexNet",
                                                             "2018")]
HUE_ARMS = [("official", "official"), ("detach", "detach"), ("rung2", "rung2"), ("rung2id", "rung2id"),
            ("rung2idlum", "rung2idlum (E5)"), ("rung2idmix", "rung2idmix (E7)"), ("rung3", "rung3 (M6)"),
            ("rung3b", "rung3b (M6b)"), ("enhfit", "enhfit (E10)")]


def build_t4(runs):
    out, data = {}, {}
    bm = J("oracle/summary")["bm"]
    rows = [[k, ORACLE_NOTE[k]] + [f"{bm[k][s]:.2f}" for s in SCENES + ["pooled", "pooled_no_shrub"]] for k in ORACLE]
    out["T4a"] = ("A3: oracle error budget (pseudo-target bm PSNR against the GT; deterministic least-squares fits)",
                  ["Class", "What"] + list(SCENES) + ["pooled", "w/o shrub"], rows)
    data["T4a"] = {k: bm[k] for k in ORACLE}
    rows = []
    for rel, key, name, year in ENH:
        e = at(rel, "readings", "by_enhancer", key)
        s1 = at("enhfit/summary_more", "S1", key) if key in S1_NAMES else None
        rows.append([name, year] + [f"{fnd(e['gaps'][q]['pooled'], 2)} {e['verdict'][q]}" for q in ("Q1", "Q2a", "Q2b")]
                    + [f"{fnd(e['gaps']['Q3']['chair'], 2)} {e['verdict']['Q3']}",
                       f"{fnd(s1['gaps']['pooled'], 2)} {s1['verdict']}" if s1 else "—",
                       "A4" if rel.endswith("summary") else "A4+ step 1"])
        data.setdefault("T4b", {})[name] = {"gaps": e["gaps"], "verdict": e["verdict"], "S1": s1}
    out["T4b"] = ("A4 and A4+: LOM's 2D-enhancer outputs as targets through our curve classes (bm PSNR gaps in dB, "
                  "deterministic; ±0.5 dB decides)", ["Enhancer", "Year", "Q1 (pooled)", "Q2a (pooled)", "Q2b (pooled)",
                                                     "Q3 (chair)", "S1 vs Zero-DCE", "Source"], rows)
    rows = []
    for rid in ("R0", "R1", "R1b", "R2", "R3"):
        rd, eff = at("enhfit/summary_e10", "readings", rid), at("enhfit/summary_e10", "effects", rid)
        rows.append([rid, rd["comparison"]] + [eff_disp(norm(eff["pooled"][m]), MND[m]) for m in VAL]
                    + [rd["verdict"], guess("enhfit/summary_e10", rid)])
    out["T4c"] = ("E10: fixed targets trained into 3DGS (LOM, pooled over five scenes)",
                  ["Reading", "Comparison"] + [MNAME[m] for m in VAL] + ["Verdict", "Guess"], rows)
    rows, hd = [], {}
    for model, label in HUE_ARMS:
        cells = []
        for st in ("LOM", "±1"):
            if (st, model) not in runs:
                cells.append("not run")
                continue
            x = per_seed(runs, (st, model), "hue_err_sat_deg", "bike")
            hd.setdefault(model, {})[st] = {"mean": float(x.mean()), "sd": float(x.std(ddof=1)), "per_seed": x.tolist()}
            cells.append(pm(x.mean(), x.std(ddof=1), 1))
        rows.append([label] + cells)
    out["T4d"] = ("Bike's hue error (degrees, saturated pixels; mean ± sd over seeds 0–2)", ["Model", "LOM", "±1"],
                  rows)
    data["T4d"] = hd
    return out, data


# ------------------------------------------------------------------ experiment index
def build_index(problems):
    all_rows = {}
    for root in ("rung0", "vexp", "rung2", "h1b", "overexp", "rung3", "rung3b", "long50k", "vexp2", "enhfit"):
        p = RESULTS / root / "runs.csv"
        INPUTS[p] = None
        for r in read_csv(p):
            all_rows[(root, r["run"], r["finished"])] = r
    used = {}
    rows, data = [], []
    for eid, q, parts, doc in EXPERIMENTS:
        n, mins, slept = 0, 0.0, 0
        for root, variants in parts:
            for k, r in all_rows.items():
                if k[0] == root and r["variant"] in variants and not k[1].startswith("_"):
                    if root == "enhfit" and r.get("stage", "train") != "train":
                        continue
                    if k in used:
                        problems.append(f"index: {k} in {used[k]} and {eid}")
                    used[k] = eid
                    n += 1
                    if (root, r["run"]) in SLEPT:
                        slept += 1
                    else:
                        mins += float(r["minutes"])
        rows.append([eid, q, str(n), f"{mins / 60:.1f}" + (f" (+{slept} slept)" if slept else ""), doc])
        data.append({"id": eid, "runs": n, "gpu_h": mins / 60, "slept": slept, "doc": doc})
    left = [k for k, r in all_rows.items() if k not in used and not (k[0] == "enhfit" and r.get("stage", "train")
                                                                     != "train")]
    if left:
        problems.append(f"index: {len(left)} runs.csv rows not assigned, e.g. {left[:3]}")
    total_n = sum(d["runs"] for d in data)
    total_all = sum(float(r["minutes"]) for k, r in all_rows.items() if k in used) / 60
    for eid, q, doc in CPU_ONLY:
        rows.append([eid, q, "CPU", "—", doc])
    return rows, data, total_n, total_all


# ------------------------------------------------------------------ writers
def tex_escape(s: str) -> str:
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
           "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    s = "".join(rep.get(c, c) for c in str(s))
    uni = {"−": "$-$", "±": "$\\pm$", "×": "$\\times$", "≥": "$\\geq$", "≤": "$\\leq$", "→": "$\\rightarrow$",
           "Δ": "$\\Delta$", "′": "$'$", "°": "$^\\circ$", "½": "$\\frac{1}{2}$", "–": "--", "—": "---",
           "γ": "$\\gamma$", "`": ""}
    return "".join(uni.get(c, c) for c in s)


def md_cell(s):
    return str(s).replace("|", "\\|")


class Table:
    def __init__(self, name, title, head, rows, notes=(), source=""):
        self.name, self.title, self.head, self.rows, self.notes, self.source = name, title, head, rows, list(notes), source

    def md(self):
        out = [f"### {self.name}: {self.title}", "", "| " + " | ".join(md_cell(h) for h in self.head) + " |",
               "|" + "---|" * len(self.head)]
        out += ["| " + " | ".join(md_cell(c) for c in r) + " |" for r in self.rows]
        if self.notes or self.source:
            out.append("")
            out += [f"- {n}" for n in self.notes]
            if self.source:
                out.append(f"- Source: {self.source}")
        return "\n".join(out) + "\n"

    def html(self):
        h = [f"<table><caption><b>{html.escape(self.name)}.</b> {html.escape(self.title)}</caption>",
             "<thead><tr>" + "".join(f"<th>{html.escape(str(c))}</th>" for c in self.head) + "</tr></thead><tbody>"]
        h += ["<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in self.rows]
        h.append("</tbody></table>")
        notes = self.notes + ([f"Source: {self.source}"] if self.source else [])
        if notes:
            h.append("<p class='note'>" + "<br>".join(html.escape(n) for n in notes) + "</p>")
        return "\n".join(h)

    def tex(self, cols=None):
        idx = list(range(len(self.head))) if cols is None else [self.head.index(c) for c in cols]
        spec = "l" * len(idx)
        out = [f"% {self.name}: {tex_escape(self.title)}", "% Generated by Luminance-GS/examples/final_tables.py; "
               "\\usepackage{booktabs}.", f"\\begin{{tabular}}{{{spec}}}", "\\toprule",
               " & ".join(tex_escape(self.head[i]) for i in idx) + " \\\\", "\\midrule"]
        out += [" & ".join(tex_escape(r[i]) for i in idx) + " \\\\" for r in self.rows]
        out += ["\\bottomrule", "\\end{tabular}"]
        notes = self.notes + ([f"Source: {self.source}"] if self.source else [])
        out += [f"% {tex_escape(n)}" for n in notes]
        return "\n".join(out) + "\n"

    def write(self, out_dir, tex_cols=None):
        def w(ext, text, enc="utf-8"):
            with open(out_dir / f"{self.name}.{ext}", "w", encoding=enc, newline="\n") as f:
                f.write(text)
        w("md", self.md())
        w("tex", self.tex(tex_cols))
        w("html", HTML_HEAD.format(title=html.escape(self.name)) + self.html() + "\n</body></html>\n")
        with open(out_dir / f"{self.name}.csv", "w", encoding="utf-8-sig", newline="") as f:
            cw = csv.writer(f)
            cw.writerow(self.head)
            cw.writerows(self.rows)


HTML_HEAD = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<style>
body {{ font-family: "Times New Roman", serif; font-size: 10pt; margin: 2em; }}
table {{ border-collapse: collapse; margin: 1.5em 0 0.4em 0; }}
caption {{ caption-side: top; text-align: left; padding-bottom: 0.4em; }}
thead tr {{ border-top: 1.5pt solid #000; border-bottom: 0.75pt solid #000; }}
tbody tr:last-child {{ border-bottom: 1.5pt solid #000; }}
th, td {{ padding: 2pt 6pt; text-align: left; vertical-align: top; }}
p.note {{ font-size: 9pt; color: #333; margin-top: 0.2em; }}
</style></head><body>
"""

NOTES_EFFECT = ["Effects are paired by seed (seeds 0–2): mean difference (× seed noise); * = beyond 2× noise (real). "
                "Noise = sqrt(mean of the two arms' seed variances). Pooled = per seed, the mean over the five scenes.",
                "bm PSNR = brightness-matched PSNR (the render scaled to the GT's mean before scoring)."]


# ------------------------------------------------------------------ README blocks
def block(name, text):
    return f"<!-- final_tables:BEGIN {name} -->\n{text.rstrip()}\n<!-- final_tables:END {name} -->\n"


BLOCK_RE = re.compile(r"<!-- final_tables:BEGIN (\S+) -->\n(.*?)\n<!-- final_tables:END \1 -->", re.S)


def readme_blocks(t1data, t2rows, index_rows, totals):
    # scorecard: the confirmatory readings plus the exploratory ones with a logged prediction
    sc = ["| Reading | Claim | Metric | Effect (× noise) | Verdict | Predicted |", "|---|---|---|---|---|---|"]
    for r in t2rows:
        if r["Class"] != C:
            continue
        eff = f"{r['Effect']} ({r['× noise']})" if r["Effect"] != "—" else r["Note"]
        pred = "—" if r["Logged prediction"] == "none logged" else \
            f"{r['Logged prediction']} ({'✓' if r['Matched'] == 'yes' else '✗'})"
        sc.append(f"| {r['ID']} | {md_cell(r['Claim'])} | {md_cell(r['Metric'])} | {md_cell(eff)} | "
                  f"**{r['Verdict']}** | {pred} |")
    head = ["| Data | Model | bm PSNR ↑ | LPIPS ↓ | Curve params |", "|---|---|---|---|---|"]
    for label in ("LOM", "±1", "±2"):
        for m in MODELS:
            c = t1data.get(label, {}).get(m, {}).get("pooled")
            if c is None:
                head.append(f"| {label} | {m} | not run | not run | — |")
                continue
            p = c["params"]
            pt = f"{min(p):,}" if min(p) == max(p) else f"{min(p):,}–{max(p):,}"
            head.append(f"| {label} | {m} | {pm(c['psnr_gtmean']['mean'], c['psnr_gtmean']['sd'], 2)} | "
                        f"{pm(c['lpips']['mean'], c['lpips']['sd'], 4)} | {pt} |")
    idx = ["| ID | Question | Runs | GPU-h | Results |", "|---|---|---|---|---|"]
    idx += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in index_rows]
    idx.append(f"| **all** | | **{totals[0]}** | **{totals[1]:.1f}** as logged | |")
    return block("scorecard", "\n".join(sc)) + "\n" + block("headline", "\n".join(head)) + "\n" + \
        block("index", "\n".join(idx))


def check_readme():
    have = dict(BLOCK_RE.findall((OUT / "readme_blocks.md").read_text(encoding="utf-8")))
    got = dict(BLOCK_RE.findall(README.read_text(encoding="utf-8"))) if README.exists() else {}
    bad = [k for k in have if got.get(k) != have[k]]
    print(f"[final_tables] README blocks: {len(have) - len(bad)} of {len(have)} equal readme_blocks.md"
          + (f"; differing or missing: {bad}" if bad else ""))
    return not bad


# ------------------------------------------------------------------ figures (dataviz reference palette, light)
INK, INK2, GRID, AXIS, SURF = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
S1, S2 = "#257de0", "#f47230"  # categorical slots 1 and 2, in the palette's validated order
BAND = "#efefef"               # the neutral gray (the ±2× noise band)
FIG_RC = {"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"], "font.size": 9,
          "axes.labelsize": 8.5, "xtick.labelsize": 8, "ytick.labelsize": 8,
          "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK, "axes.titlesize": 10,
          "axes.titleweight": "bold", "axes.titlelocation": "left", "xtick.color": INK2, "ytick.color": INK2,
          "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "figure.facecolor": SURF,
          "axes.facecolor": SURF, "savefig.facecolor": SURF, "legend.frameon": False, "pdf.fonttype": 42}
FIG_NAMES = ["F_score", "F_hue", "F_params"]


def save(fig, out, name):
    fig.savefig(out / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(out / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None, "ModDate": None})


def fig_score(out, t2data, plt):
    rows = [r for r in t2data if r["effect"] is not None]
    order = [C, X, P]
    rows = sorted(rows, key=lambda r: order.index(r["Class"]))  # stable: the scorecard's own order within a class
    n_gap = len(order) - 1
    h = 0.24 * (len(rows) + 2 * n_gap) + 0.9
    fig, ax = plt.subplots(figsize=(7.2, h))
    lin = 5.0
    ax.set_xscale("symlog", linthresh=lin, linscale=1.6)
    lim = 60
    ax.set_xlim(-lim, lim)
    ax.axvspan(-2, 2, color=BAND, zorder=0, lw=0)
    ax.axvline(0, color=AXIS, lw=0.8, zorder=1)
    y, ticks, labels, yi = 0, [], [], {}
    prev = None
    for r in rows:
        if prev is not None and r["Class"] != prev:
            y += 2
        if r["Class"] != prev:
            ax.text(-lim, -(y - 0.05), r["Class"].upper(), color=INK2, fontsize=7.5, fontweight="bold",
                    va="bottom", ha="left", transform=ax.transData)
            y += 1
        prev = r["Class"]
        x = r["effect"]["x_noise"]
        xc = float(np.clip(x, -lim * 0.97, lim * 0.97))
        real = abs(x) > 2
        ax.plot([xc], [-y], marker="o", ms=6.5, mfc=S1 if real else SURF, mec=S1, mew=1.6, zorder=3)
        ticks.append(-y)
        labels.append(f"{r['ID']}  ·  {r['Metric']}")
        ax.text(lim * 1.07, -y, r["Verdict"], color=INK, fontsize=8, va="center", ha="left", clip_on=False)
        y += 1
    ax.set_yticks(ticks)
    ax.set_yticklabels(labels, fontsize=7.5, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(-(y - 0.3), 1.2)
    ax.set_xticks([-40, -20, -10, -5, -2, 0, 2, 5, 10, 20, 40])
    ax.set_xticklabels([uminus(str(t)) for t in [-40, -20, -10, -5, -2, 0, 2, 5, 10, 20, 40]])
    ax.xaxis.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("effect ÷ seed noise (symmetric log scale). Gray band: within ±2×, not real; filled dot: beyond "
                  "it.\nSign as in T2 (first arm minus second); for hue error, negative is better.", fontsize=7.5)
    ax.set_title("Every reading with a seed-noise test, effect in units of noise")
    ax.text(lim * 1.07, 1.0, "verdict", color=INK2, fontsize=7.5, fontweight="bold", va="bottom", ha="left")
    save(fig, out, "F_score")
    plt.close(fig)


def fig_hue(out, t4data, plt):
    d = t4data["T4d"]
    labels = dict(HUE_ARMS)
    models = sorted(d, key=lambda m: d[m]["LOM"]["mean"])
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    for i, m in enumerate(models):
        for st, col, dy in (("LOM", S1, 0.13), ("±1", S2, -0.13)):
            if st in d[m]:
                c = d[m][st]
                ax.errorbar(c["mean"], i + dy, xerr=c["sd"], fmt="o", ms=6, color=col, mec=SURF, mew=1.2,
                            elinewidth=1.4, capsize=0, zorder=3)
        ax.text(max(v["mean"] + v["sd"] for v in d[m].values()) + 1.0, i, f"{d[m]['LOM']['mean']:.1f}°",
                color=INK, fontsize=7.5, va="center")
    ax.set_yticks(range(len(models)))
    ax.set_yticklabels([labels[m] for m in models], color=INK)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.xaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_xlim(0, max(v["mean"] + v["sd"] for m in d for v in d[m].values()) + 8)
    ax.set_xlabel("hue error on saturated pixels (°), mean ± sd over seeds 0–2; lower is better")
    ax.set_title("Bike's hue error by model")
    h1 = ax.errorbar([], [], fmt="o", color=S1, label="LOM (value printed)")
    h2 = ax.errorbar([], [], fmt="o", color=S2, label="±1 stop")
    ax.legend(handles=[h1, h2], loc="lower right", fontsize=7.5, labelcolor=INK2)
    save(fig, out, "F_hue")
    plt.close(fig)


def fig_params(out, runs, plt):
    """The four core models: pooled bm PSNR against curve parameters, LOM and ±1. Two models share each parameter
    count (official/detach, rung2/rung2id), so each pair is drawn side by side (×0.7 and ×1.43 of the mean count),
    and within a model the two data sets sit at ×0.88 and ×1.13; the printed counts are exact."""
    dodge = {"official": 0.7, "detach": 1.43, "rung2": 0.7, "rung2id": 1.43}
    set_dodge = {"LOM": 0.88, "±1": 1.13}
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    data = {}
    for m in MODELS:
        p_all = [run_value(runs[("LOM", m)][(sc, 0)], "params") for sc in SCENES]
        p = float(np.mean(p_all))
        pts, xs = {}, {}
        for st, col in (("LOM", S1), ("±1", S2)):
            bm = per_seed(runs, (st, m), "psnr_gtmean", "pooled")
            pts[st] = (float(bm.mean()), float(bm.std(ddof=1)))
            xs[st] = p * dodge[m] * set_dodge[st]
            ax.errorbar(xs[st], pts[st][0], yerr=pts[st][1], fmt="o", ms=6.5, color=col, mec=SURF, mew=1.2,
                        elinewidth=1.4, capsize=0, zorder=3)
        ax.plot([xs["LOM"], xs["±1"]], [pts["LOM"][0], pts["±1"][0]], color=AXIS, lw=1.0, zorder=2)
        left = dodge[m] < 1
        top = max(v[0] + v[1] for v in pts.values())
        ax.annotate(m, (xs["LOM"] if left else xs["±1"], top), xytext=(-4 if left else 4, 6),
                    textcoords="offset points", fontsize=8, color=INK, ha="right" if left else "left",
                    va="bottom", fontweight="bold")
        data[m] = {"params": [int(x) for x in p_all], "bm": pts}
    ax.text(24, 17.95, "55–76 parameters\n(one curve F + one exposure per view)", color=INK2, fontsize=7,
            ha="left", va="top")
    ax.text(255_400, 17.95, "255,343–255,448 parameters\n(two networks + a 255-value curve)", color=INK2,
            fontsize=7, ha="center", va="top")
    ax.set_xscale("log")
    ax.set_xlim(20, 2e6)
    ax.set_ylim(17.0, 24.6)
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_xlabel("curve parameters (log scale; models with the same count are drawn side by side)")
    ax.set_ylabel("bm PSNR, pooled over 5 scenes (dB)")
    ax.set_title("Quality against curve parameters (mean ± sd over seeds 0–2)")
    h1 = ax.errorbar([], [], fmt="o", color=S1, label="LOM low-light")
    h2 = ax.errorbar([], [], fmt="o", color=S2, label="varying exposure, ±1 stop")
    ax.legend(handles=[h1, h2], loc="center", fontsize=7.5, labelcolor=INK2, ncol=1, bbox_to_anchor=(0.5, 0.5))
    save(fig, out, "F_params")
    plt.close(fig)
    return data


def make_figures(out, t2data, t4data, runs):
    import logging
    logging.getLogger("fontTools").setLevel(logging.ERROR)  # PDF font subsetting notes ("MERG NOT subset")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fdir = out / "figures"
    fdir.mkdir(exist_ok=True)
    with plt.rc_context(FIG_RC):
        fig_score(fdir, t2data, plt)
        fig_hue(fdir, t4data, plt)
        params = fig_params(fdir, runs, plt)
    return params


# ------------------------------------------------------------------ main
def run(selftest=False, out_dir=OUT):
    t0 = time.time()
    problems = []
    runs = load_t1(problems)
    if problems:
        raise SystemExit("[final_tables] check 1 (coverage and run checks) failed:\n  " + "\n  ".join(problems))
    if selftest:
        r = runs[("LOM", "rung2id")][("bike", 1)]
        r["val"] = {**r["val"], "psnr_gtmean": fnum(r["val"]["psnr_gtmean"]) + 1e-6}
    cross = cross_checks(runs)
    worst = max(x["abs_diff"] for x in cross)
    bad = [x for x in cross if not x["abs_diff"] <= TOL]
    print(f"[final_tables] check 2: {len(cross)} comparisons against {len({x['source'] for x in cross})} summaries, "
          f"max |Δ| {worst:.1e}, {len(bad)} above {TOL:g}")
    if selftest:
        ok = len(bad) > 0
        print(f"[final_tables] --selftest: one value moved by 1e-6 -> check 2 "
              f"{'fails, as it must' if ok else 'still passes: the check is broken'}")
        return 0 if ok else 1
    if bad:
        raise SystemExit("[final_tables] check 2 failed:\n  " + "\n  ".join(
            f"{x['source']} {x['label']} {x['group']} {x['metric']} {x['q']}: {x['abs_diff']:.2e}" for x in bad[:20]))
    t1data, t1tables = build_t1(runs)
    t2rows, t2data = build_t2(problems)
    t3, t3data = build_t3(problems)
    t4, t4data = build_t4(runs)
    index_rows, index_data, n_runs, gpu_h = build_index(problems)
    if problems:
        raise SystemExit("[final_tables] check 3 (source map, verdicts, index) failed:\n  " + "\n  ".join(problems))
    print(f"[final_tables] check 3: {len(t2rows)} readings, every number and verdict found; index {n_runs} runs, "
          f"{gpu_h:.2f} GPU-h as logged")

    out = refuse_finished(out_dir, "final_tables")
    if not (out.parent == RESULTS.resolve() and out.name.startswith("final_tables")):
        raise SystemExit(f"[final_tables] refusing to write to {out}: only results/final_tables*/")
    out.mkdir(parents=True, exist_ok=True)
    src_t1 = "per-run rescore/val_summary.json (seeds 0–2), via rung2_ablation.load_arm; checked against the summaries"
    tables = [
        Table("T1", "Main results, pooled over five scenes (mean ± sd over seeds 0–2)", *t1tables["pooled"],
              notes=["Curve params: official and detach 255,233 + 5 per training view; Rung 2 K + N + 1 (from each "
                     "run's rung2_state.json). Min/run: mean wall time per run (two sleep-interrupted runs left out).",
                     "±2 has no official runs (E9 ran detach, rung2 and rung2id)."], source=src_t1),
        Table("T1_no_shrub", "Main results, pooled over the four decision scenes (buu, chair, sofa, bike)",
              *t1tables["no_shrub"], source=src_t1),
        Table("T1_scenes", "Main results per scene (mean ± sd over seeds 0–2)", *t1tables["scenes"], source=src_t1),
        Table("T2", "Scorecard: every reading, by class", list(t2rows[0].keys()), [list(r.values()) for r in t2rows],
              notes=["Effect and noise in the metric's units (dB, °, or SSIM/LPIPS units); × noise = effect / seed "
                     "noise; real beyond 2×. A3, A4 and A4+ are deterministic fits (no seed noise).",
                     "Logged prediction: only where a direction or outcome was logged before the run; otherwise "
                     "'none logged' (hypotheses state their claim, not a prediction)."],
              source="each row's numbers.json (Source column)"),
    ]
    for key, (title, head, rows) in t3.items():
        tables.append(Table(key, title, head, rows, notes=NOTES_EFFECT, source="the summaries named in the plan"))
    for key, (title, head, rows) in t4.items():
        tables.append(Table(key, title, head, rows,
                            notes=NOTES_EFFECT if key == "T4c" else [],
                            source={"T4a": "results/oracle/summary/numbers.json",
                                    "T4b": "results/enhfit/summary/ and summary_more/numbers.json",
                                    "T4c": "results/enhfit/summary_e10/numbers.json",
                                    "T4d": "per-run rescore/val_summary.json, bike, seeds 0–2"}[key]))
    tables.append(Table("index", "Experiments: runs and GPU-hours (from each root's runs.csv)",
                        ["ID", "Question", "Runs", "GPU-h", "Results"], index_rows,
                        notes=[f"{n_runs} training runs; {gpu_h:.2f} GPU-hours as logged, including two "
                               "sleep-interrupted runs (shown as '+n slept', left out of the GPU-h column)."]))
    tex_cols = {"T2": ["ID", "Class", "Claim", "Effect", "× noise", "Verdict", "Logged prediction", "Matched"]}
    for t in tables:
        t.write(out, tex_cols.get(t.name))
    with open(out / "tables.md", "w", encoding="utf-8", newline="\n") as f:
        f.write("# Final tables (M7 step 4)\n\nGenerated by `Luminance-GS/examples/final_tables.py`. "
                "Every number is read from the protected summaries or recomputed from the runs and checked against "
                "them.\n\n" + "\n".join(t.md() for t in tables))
    with open(out / "tables.html", "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML_HEAD.format(title="Final tables") + "\n".join(t.html() for t in tables) + "\n</body></html>\n")
    with open(out / "readme_blocks.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(readme_blocks(t1data, t2rows, index_rows, (n_runs, gpu_h)))
    with open(out / "cross_checks.csv", "w", encoding="utf-8", newline="\n") as f:
        cw = csv.DictWriter(f, fieldnames=list(cross[0].keys()))
        cw.writeheader()
        cw.writerows(cross)
    script = Path(__file__).resolve()
    with open(out / "inputs_sha256.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("path,sha256\n")
        for p in sorted(INPUTS, key=str):
            f.write(f"{Path(p).resolve().relative_to(REPO).as_posix()},{sha256(p)}\n")
    numbers = {"meta": {"script": "Luminance-GS/examples/final_tables.py", "script_sha256": sha256(script),
                        "inputs": len(INPUTS), "seeds": SEEDS, "scenes": SCENES,
                        "checks": {"coverage": "pass", "cross_summary": {"n": len(cross), "max_abs_diff": worst,
                                                                         "tol": TOL},
                                   "source_map": {"readings": len(t2rows)}}},
               "T1": t1data, "T2": t2data, "T3": t3data, "T4": t4data, "index": index_data,
               "index_totals": {"runs": n_runs, "gpu_h_as_logged": gpu_h}}
    with open(out / "numbers.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(numbers, f, indent=1, ensure_ascii=False, default=float)
    numbers["F_params"] = make_figures(out, t2data, t4data, runs)
    with open(out / "numbers.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(numbers, f, indent=1, ensure_ascii=False, default=float)
    with open(out / "run_info.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0, 1)}, f, indent=1)
    print(f"[final_tables] wrote {len(tables)} tables (md, csv, html, tex), tables.md, tables.html, readme_blocks.md, "
          f"numbers.json to {out.relative_to(REPO)} in {time.time() - t0:.0f} s")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--check_readme", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT,
                    help="output folder (default results/final_tables/, protected since 2026-12-09, so a rebuild "
                         "goes to a new results/final_tables_*/ folder, e.g. to compare it with the protected one)")
    a = ap.parse_args()
    if a.check_readme:
        return 0 if check_readme() else 1
    return run(selftest=a.selftest, out_dir=a.out)


if __name__ == "__main__":
    sys.exit(main())
