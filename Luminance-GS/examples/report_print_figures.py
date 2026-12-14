"""M8 (Implementation_guides/M8_figures_plan.md; section 12 wins where it differs): the report's print-ready
figures, their captions and talking points. CPU only; reads finished runs and summaries, and writes only
results/final_figures/print/ (a new subfolder; protected.py refuses the finished ones).

    FIGURES       the body order: a figure's number is its place in this list, so a rerun renumbers files,
                  captions.md, figures.tex and every "Fig. N" (placeholders [[fig:key]], [[tab:key]])
    builders      one function per figure: reads its data, checks it against the summaries (C2), registers every
                  number the words print (report_style.Numbers), and draws at the final size
    words         report_captions.FIG_CAPTIONS (no number typed there)

Outputs (results/final_figures/print/):
    body/NN_key.pdf, .png   vector PDF (TrueType fonts, no dates) and PNG (600 dpi charts, 300 dpi photos)
    parts/key.json          one built figure's words, numbers, sources, inputs and checks (assembled below)
    captions.md             for Bart: per figure, the caption, what it does, what to say, numbers and sources, limits
    figures.tex             one LaTeX figure block per built figure
    contact_sheet.pdf       every built figure at print size on Letter pages
    manifest.json           sha256 of every input, output and script; the settings
    checks.json             C1-C10 (plan section 9). If a check fails, nothing is written.

Run from Luminance-GS/examples:
    python report_print_figures.py --list
    python report_print_figures.py --only dose
    python report_print_figures.py --batch A
"""

import argparse
import csv
import io
import json
import re
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np  # noqa: E402

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

import final_tables as ft  # noqa: E402  (read-only: load_t1, per_seed, the protected T1 numbers)
import report_captions as rc  # noqa: E402
import report_style as rs  # noqa: E402
import rung2_ablation as ab  # noqa: E402  (read-only: effect, dose_interaction)
from protected import refuse_finished  # noqa: E402

RESULTS, REPO = rs.RESULTS, rs.REPO
OUT = RESULTS / "final_figures" / "print"
TOL = 1e-9

# ------------------------------------------------------------------ the figure order (plan 6; Bart 12.1: all 24)
# key, section, batch, width
FIGURES = [
    ("teaser", "I", "D", "full"),
    ("background", "II", "D", "2/3"),
    ("method_overview", "IV-A", "C", "full"),
    ("official_curves", "IV-D", "C", "full"),
    ("pc1_brightness", "IV-D", "C", "full"),
    ("rung05_effects", "IV-E", "C", "full"),
    ("hue_flip", "IV-E", "C", "full"),
    ("m1_varying", "IV-F", "C", "full"),
    ("training_step", "V", "B", "full"),
    ("curves_bike", "V-A", "B", "full"),
    ("vexp_examples", "VI-B", "B", "full"),
    ("roadmap", "VI-G", "B", "full"),
    ("params_quality", "VII-A", "A", "2/3"),
    ("h1_lom", "VII-B", "A", "full"),
    ("h2_2x2", "VII-C", "A", "full"),
    ("dose", "VII-C", "A", "full"),
    ("hue_bike", "VII-E", "A", "2/3"),
    ("rung3_decomp", "VII-F", "A", "full"),
    ("rung3_contrast", "VII-F", "A", "2/3"),
    ("stills_bike", "VII-H", "A", "full"),
    ("gaussians", "VII-H", "A", "full"),
    ("scorecard", "VII-I", "A", "full"),
    ("oracle", "VIII", "D", "full"),
    ("enhancer_pilot", "X", "D", "full"),
    # the appendix (batch E): IEEE numbers it on from the body
    ("rung05_all", "App. D", "E", "full"),
    ("leak_scenes", "App. D", "E", "full"),
    ("s_recovery", "App. D", "E", "full"),
    ("sofa_curves", "App. D", "E", "full"),
    ("dose_scenes", "App. D", "E", "full"),
    ("zone_curves", "App. D", "E", "full"),
    ("stills_all_buu", "App. E", "E", "full"),
    ("stills_all_chair", "App. E", "E", "full"),
    ("stills_all_sofa", "App. E", "E", "full"),
    ("stills_all_bike", "App. E", "E", "full"),
    ("stills_all_shrub", "App. E", "E", "full"),
    ("keyframes_rung2id", "App. E", "E", "full"),
    ("keyframes_compare", "App. E", "E", "full"),
]
WIDTH_KEY = {k: w for k, _, _, w in FIGURES}
NUMBER = {k: i + 1 for i, (k, *_) in enumerate(FIGURES)}
FIG_BATCH = {k: b for k, _, b, _ in FIGURES}

# the existing scripts this one imports: their sha256 goes into the manifest (they must stay unchanged)
REUSED = ["final_tables.py", "rung2_ablation.py", "protected.py", "rung0_analyze.py", "rung2_analyze.py",
          "vexp_analyze.py", "paths.py", "final_figures.py", "render_3d.py", "diagnostics.py", "build_vexp.py",
          "rung2.py", "simple_trainer_ours.py", "readme_media.py", "rung05_analyze.py", "utils.py"]


# ------------------------------------------------------------------ shared data, read once, every input recorded
# arms that final_tables.load_t1 does not load: (set label, model) -> (rung2_ablation set, root)
EXTRA_ARMS = {("±1", "detachexp"): ("vexp", ft.VEXP), ("±1", "rung2exp"): ("vexp", ft.VEXP),
              ("LOM", "rung3bt"): ("lom", ft.RUNG3B), ("±1", "rung3bt"): ("vexp", ft.VEXP)}


class Ctx:
    def __init__(self):
        self.inputs = set()
        self.c2 = []          # check C2: (figure, what, mine, theirs, |Δ|) for numbers; (…, ok) for printed strings
        self._runs = None
        self._extra = {}
        self._j = {}
        self._t2 = None
        self._memo = {}

    def runs(self):
        """final_tables' T1 runs (its check 1 runs inside rung2_ablation.load_arm: flags, data, seed, steps)."""
        if self._runs is None:
            problems = []
            self._runs = ft.load_t1(problems)
            if problems:
                raise SystemExit("[report_print_figures] run checks failed:\n  " + "\n  ".join(problems))
            self.inputs |= {Path(p) for p in ft.INPUTS}
        return self._runs

    def cells(self, label, model):
        """A runs dict that holds (label, model): T1's, or an extra arm loaded (and checked) by rung2_ablation."""
        runs = self.runs()
        if (label, model) in runs:
            return runs
        if (label, model) not in self._extra:
            set_, root = EXTRA_ARMS[(label, model)]
            problems = []
            got = ab.load_arm(ab.arm(model, model, [root], set_=set_), ft.SCENES, ft.SEEDS, problems)
            if problems or len(got) != len(ft.SCENES) * len(ft.SEEDS):
                raise SystemExit(f"[report_print_figures] {label} {model}: run checks failed:\n  " + "\n  ".join(problems))
            for r in got.values():
                for f in ("cfg.json", "rescore/val_summary.json", "diagnostics/rung2_state.json"):
                    if (r["dir"] / f).exists():
                        self.inputs.add(r["dir"] / f)
            self._extra[(label, model)] = got
        return self._extra

    def J(self, rel):
        if rel not in self._j:
            p = RESULTS / rel / "numbers.json"
            self._j[rel] = json.loads(p.read_text(encoding="utf-8"))
            self.inputs.add(p)
        return self._j[rel]

    def csv(self, rel):
        p = RESULTS / rel
        self.inputs.add(p)
        with open(p, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def t2(self, rid=None):
        if self._t2 is None:
            self._t2 = {r["ID"]: r for r in self.csv("final_tables/T2.csv")}
        return self._t2 if rid is None else self._t2[rid]

    def memo(self, key, fn):
        """Heavy inputs (checkpoints, photos) are read once, though each figure is built twice (check C7)."""
        if key not in self._memo:
            self._memo[key] = fn()
        return self._memo[key]

    def cmp(self, fig, what, mine, theirs):
        if isinstance(mine, str) or isinstance(theirs, str):
            self.c2.append({"figure": fig, "what": what, "mine": mine, "theirs": theirs, "abs_diff": None,
                            "ok": mine == theirs})
            return
        d = abs(float(mine) - float(theirs))
        self.c2.append({"figure": fig, "what": what, "mine": float(mine), "theirs": float(theirs), "abs_diff": d,
                        "ok": d <= TOL})


def per_seed(ctx, label, model, key="psnr_gtmean", g="pooled"):
    return ft.per_seed(ctx.cells(label, model), (label, model), key, g)


def t2_words(ctx, n, names, rid, prefix, fields=("Effect", "× noise", "Verdict", "Class")):
    """Register T2's printed fields for one reading (verdicts and classes are copied, never retyped: check C13)."""
    row = ctx.t2(rid)
    short = {"Effect": "eff", "× noise": "x", "Verdict": "verdict", "Class": "class", "Logged prediction": "pred",
             "Matched": "matched", "Note": "note", "Noise": "noise"}
    for f in fields:
        txt = row[f].lstrip("+") if f == "× noise" else row[f]
        names[f"{prefix}_{short[f]}"] = n.add(txt, None, "results/final_tables/T2.csv", f"{rid}/{f}")
    return row


def check_t2_effect(fig, row, e, nd):
    """T2 prints the same effect the figure computes (diff and × noise, as T2 formats them)."""
    for want, got, what in ((row["Effect"], ft.fnd(e["diff"], nd), "Effect"), (row["× noise"], ft.fx(e["x_noise"]),
                                                                              "× noise")):
        if want != got:
            raise SystemExit(f"[{fig}] T2 {row['ID']} {what}: T2 prints {want}, the figure computes {got}")


class _Book:
    """The one method rung2_ablation.dose_interaction needs from its Book: per-seed group means of an arm."""

    def __init__(self, ctx):
        self.ctx = ctx

    def vals(self, name, k, g):
        label, model = name.split(" ")
        return per_seed(self.ctx, label, model, k, g)


# ------------------------------------------------------------------ Fig. 16: dose
def fig_dose(ctx, plt, widths):
    """E9's dose response: pooled bm PSNR per arm on LOM, ±1 and ±2 (a); the paired advantage over detach with
    ±2× noise whiskers (b). Data: the runs through final_tables.load_t1; checked against final_tables' T1 and
    vexp2/summary (C2)."""
    key, k, n = "dose", "psnr_gtmean", rs.Numbers()
    sets, arms = ["LOM", "±1", "±2"], ["detach", "rung2", "rung2id"]
    ftj, vx = ctx.J("final_tables"), ctx.J("vexp2/summary")
    src_t1, src_vx, src_t2 = "results/final_tables/numbers.json", "results/vexp2/summary/numbers.json", \
        "results/final_tables/T2.csv"

    ps = {(s, a): per_seed(ctx, s, a) for s in sets for a in arms}
    for (s, a), x in ps.items():
        cell = ftj["T1"][s][a]["pooled"][k]
        ctx.cmp(key, f"T1 {s} {a} mean", x.mean(), cell["mean"])
        ctx.cmp(key, f"T1 {s} {a} sd", x.std(ddof=1), cell["sd"])
        for i, v in enumerate(vx["three_point_bm"]["pooled"][a][s]):
            ctx.cmp(key, f"vexp2 three_point {s} {a} seed {i}", x[i], v)
        n.add(f"{x.mean():.2f}", x.mean(), src_t1, f"T1/{s}/{a}/pooled/{k}/mean")
    names = {f"{a}_{s}": f"{ps[(s, a)].mean():.2f}" for s in sets for a in arms}

    eff = {}
    for s in sets:
        for a in ("rung2", "rung2id"):
            e = ab.effect(ps[(s, a)], ps[(s, "detach")])
            ref = vx["effects"][f"{s}: {a} − detach"]["pooled"][k]
            ctx.cmp(key, f"effect {s} {a} − detach diff", e["diff"], ref["diff"])
            ctx.cmp(key, f"effect {s} {a} − detach noise", e["noise"], ref["noise"])
            eff[(s, a)] = e
    book = _Book(ctx)
    lab = "I[rung2]: (rung2 − detach)@±2 − (rung2 − detach)@±1"
    inter = {}
    for g, m in (("pooled", k), ("pooled", "psnr"), ("pooled", "ssim"), ("pooled", "lpips"), ("buu", k),
                 ("sofa", k)):
        e = ab.dose_interaction(book, "rung2", m, g)
        ref = vx["interactions"][lab][g][m]
        ctx.cmp(key, f"I {g} {m} diff", e["diff"], ref["diff"])
        ctx.cmp(key, f"I {g} {m} noise", e["noise"], ref["noise"])
        inter[(g, m)] = e
    e_i = inter[("pooled", k)]
    if not all(x > 0 for x in e_i["per_seed"]):
        raise SystemExit("[dose] the caption says all three seeds are positive; they are not")
    for m in ("ssim", "lpips"):
        if not inter[("pooled", m)]["real"]:
            raise SystemExit(f"[dose] the caveat says {m}'s interaction is beyond 2×; it is not")

    def reg(name, x, nd, src, path, sign=True):
        names[name] = n.add(rs.f_num(x, nd, sign), x, src, path)

    def regx(name, x, src, path):
        names[name] = n.add(rs.f_mult(x), x, src, path)

    reg("I", e_i["diff"], 2, src_vx, f"interactions/{lab}/pooled/{k}/diff")
    regx("I_x", e_i["x_noise"], src_vx, f"interactions/{lab}/pooled/{k}/x_noise")
    for g in ("buu", "sofa"):
        reg(f"I_{g}", inter[(g, k)]["diff"], 2, src_vx, f"interactions/{lab}/{g}/{k}/diff")
        regx(f"I_{g}_x", inter[(g, k)]["x_noise"], src_vx, f"interactions/{lab}/{g}/{k}/x_noise")
    for m, nd in (("psnr", 2), ("ssim", 4), ("lpips", 4)):
        nm = "raw" if m == "psnr" else m
        reg(f"I_{nm}", inter[("pooled", m)]["diff"], nd, src_vx, f"interactions/{lab}/pooled/{m}/diff")
        regx(f"I_{nm}_x", inter[("pooled", m)]["x_noise"], src_vx, f"interactions/{lab}/pooled/{m}/x_noise")
    for s in sets:
        reg(f"lead_{s}", eff[(s, "rung2")]["diff"], 2, src_vx, f"effects/{s}: rung2 − detach/pooled/{k}/diff")
    reg("H2_2", eff[("±2", "rung2")]["diff"], 2, src_vx, f"effects/±2: rung2 − detach/pooled/{k}/diff")
    regx("H2_2_x", eff[("±2", "rung2")]["x_noise"], src_vx, f"effects/±2: rung2 − detach/pooled/{k}/x_noise")

    # verdicts, classes and the logged prediction: copied from T2 (C13), and T2's printed effects must agree (C3)
    r9, r2 = ctx.t2("E9 I"), ctx.t2("H2 ±2")
    for want, got, what in ((r9["Effect"], rs.f_num(e_i["diff"], 2, True), "E9 I effect"),
                            (r9["× noise"], rs.uminus(f"{e_i['x_noise']:+.1f}×"), "E9 I × noise"),
                            (r2["Effect"], names["H2_2"], "H2 ±2 effect"),
                            (r2["× noise"], rs.uminus(f"{eff[('±2', 'rung2')]['x_noise']:+.1f}×"), "H2 ±2 × noise")):
        if want != got:
            raise SystemExit(f"[dose] {what}: T2 prints {want}, the figure computes {got}")
    for name, row, field in (("E9_pred", r9, "Logged prediction"), ("E9_verdict", r9, "Verdict"),
                             ("E9_class", r9, "Class"), ("H2_2_verdict", r2, "Verdict"), ("H2_2_class", r2, "Class")):
        names[name] = n.add(row[field], None, src_t2, f"{row['ID']}/{field}")
    if r9["Matched"] != "yes":
        raise SystemExit("[dose] the talking point says the logged prediction came true; T2 says it did not")

    # ---- draw
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(widths["full"], 2.7))
    x = np.arange(len(sets))
    ticks = ["LOM (0)", "±1", "±2"]
    off = {"detach": -0.11, "rung2": 0.0, "rung2id": 0.11}
    handles = []
    for a in arms:
        st = rs.model_style(a)
        m = np.array([ps[(s, a)].mean() for s in sets])
        sd = np.array([ps[(s, a)].std(ddof=1) for s in sets])
        a1.errorbar(x + off[a], m, yerr=sd, fmt="none", ecolor=st["color"], elinewidth=0.8, capsize=2.5,
                    capthick=0.8, zorder=2)
        h, = a1.plot(x + off[a], m, label=rs.legend_name(a), zorder=3, **st)
        handles.append(h)
    a1.set_xticks(x, ticks)
    a1.set_xlim(-0.4, 2.4)
    a1.set_xlabel("gain range of the training views (stops)")
    a1.set_ylabel("bm PSNR (dB)")
    rs.panel_letter(a1, "a")

    off2 = {"rung2": -0.08, "rung2id": 0.08}
    a2.axhline(0, color=rs.NEUTRAL, lw=0.75, zorder=1)
    a2.text(2.38, 0, "detach", ha="right", va="bottom", fontsize=rs.TICK_PT, color=rs.INK2)
    for a in ("rung2", "rung2id"):
        st = rs.model_style(a)
        d = np.array([eff[(s, a)]["diff"] for s in sets])
        w = np.array([2 * eff[(s, a)]["noise"] for s in sets])
        a2.errorbar(x + off2[a], d, yerr=w, fmt="none", ecolor=st["color"], elinewidth=0.8, capsize=2.5,
                    capthick=0.8, zorder=2)
        a2.plot(x + off2[a], d, zorder=3, **st)
    a2.set_xticks(x, ticks)
    a2.set_xlim(-0.4, 2.4)
    a2.set_xlabel("gain range of the training views (stops)")
    a2.set_ylabel("bm PSNR gain over detach (dB)")
    rs.panel_letter(a2, "b")
    fig.legend(handles=handles, loc="outside upper center", ncols=3)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ batch A helpers
# Legends whose handles are markers only: RC's handlelength (2.6) leaves room for a dash pattern, which spreads a
# marker-only legend's entries too far apart (C10, 2026-12-13).
MARKER_LEGEND = {"handlelength": 1.0, "handletextpad": 0.5, "columnspacing": 1.4}


def fixed_figure(plt, size):
    """A figure laid out by hand. layout="none" is not enough under RC's constrained layout: savefig restores an
    engine of None by re-reading the RC, so the next save would run constrained layout. A placeholder engine stays."""
    from matplotlib.layout_engine import PlaceHolderLayoutEngine
    fig = plt.figure(figsize=size, layout="none")
    fig.set_layout_engine(PlaceHolderLayoutEngine(adjust_compatible=True, colorbar_gridspec=True))
    return fig


def legend_handle(style, label, hollow=False):
    from matplotlib.lines import Line2D
    st = {**style, "linestyle": "none"}
    if hollow:
        st.update(markerfacecolor=rs.WHITE, markeredgewidth=0.9)
    return Line2D([], [], label=label, **st)


def hollow(style):
    return {**style, "markerfacecolor": rs.WHITE, "markeredgewidth": 0.9}


def dots(style, scale=1.0):
    """A style for markers only (no line)."""
    return {**style, "linestyle": "none", "markersize": style["markersize"] * scale}


def rng(values, nd, sep="–"):
    lo, hi = min(values), max(values)
    return f"{lo:.{nd}f}{sep}{hi:.{nd}f}"


def steps_k(steps):
    return f"{steps // 1000}k"


# ------------------------------------------------------------------ Fig. 13: params_quality
def fig_params_quality(ctx, plt, widths):
    """F21 redrawn: pooled bm PSNR (mean ± sd over seeds) against curve parameters (log x) for the four core models,
    LOM filled and ±1 hollow, an arrow from each LOM point to its ±1 point. The two models of a family share a
    parameter count and are drawn side by side (×0.78, ×1.28 of the mean count; ±1 at ×1.09 of its LOM point)."""
    key, k, n, names = "params_quality", "psnr_gtmean", rs.Numbers(), {}
    ftj, runs = ctx.J("final_tables"), ctx.runs()
    src_t1 = "results/final_tables/numbers.json"
    sets = ["LOM", "±1"]
    params, ps = {}, {}
    for m in ft.MODELS:
        params[m] = [int(ft.run_value(runs[("LOM", m)][(sc, 0)], "params")) for sc in ft.SCENES]
        for s in sets:
            for i, (a, b) in enumerate(zip(params[m], ftj["T1"][s][m]["pooled"]["params"])):
                ctx.cmp(key, f"T1 {s} {m} params {ft.SCENES[i]}", a, b)
            x = per_seed(ctx, s, m)
            cell = ftj["T1"][s][m]["pooled"][k]
            ctx.cmp(key, f"T1 {s} {m} mean", x.mean(), cell["mean"])
            ctx.cmp(key, f"T1 {s} {m} sd", x.std(ddof=1), cell["sd"])
            ps[(s, m)] = x
            names[f"{m}_{s}"] = n.add(f"{x.mean():.2f}", x.mean(), src_t1, f"T1/{s}/{m}/pooled/{k}/mean")
        mins = ftj["T1"]["LOM"][m]["pooled"]["minutes_mean"]
        names[f"{m}_min"] = n.add(f"{mins:.1f}", mins, src_t1, f"T1/LOM/{m}/pooled/minutes_mean")
    if params["rung2"] != params["rung2id"] or params["official"] != params["detach"]:
        raise SystemExit("[params_quality] the two models of a family should have the same counts")
    one, lum = params["rung2"], params["official"]
    names["one_params"] = n.add(f"{min(one):,}–{max(one):,}", one, src_t1, "T1/LOM/rung2, rung2id/pooled/params")
    names["lum_params"] = n.add(f"{min(lum):,}–{max(lum):,}", lum, src_t1, "T1/LOM/official, detach/pooled/params")
    ratio = [a / b for a, b in zip(lum, one)]
    names["ratio"] = n.add(f"{round(min(ratio), -2):,.0f}–{round(max(ratio), -2):,.0f}", ratio, src_t1,
                           "T1/LOM params per scene: official / rung2, rounded to hundreds")
    for rid, p in (("H2", "H2"), ("H1", "H1")):
        t2_words(ctx, n, names, rid, p, fields=("Verdict", "Class"))

    fig, ax = plt.subplots(figsize=(widths["2/3"], 3.0))
    dodge = {"official": 0.78, "detach": 1.28, "rung2": 0.78, "rung2id": 1.28}
    handles, pos = [], {}
    for m in ft.MODELS:
        st = rs.model_style(m)
        x0 = float(np.mean(params[m])) * dodge[m]
        xs = {"LOM": x0, "±1": x0 * 1.09}
        mu = {s: float(ps[(s, m)].mean()) for s in sets}
        for s in sets:
            ax.errorbar(xs[s], mu[s], yerr=ps[(s, m)].std(ddof=1), fmt="none", ecolor=st["color"], elinewidth=0.8,
                        capsize=2, capthick=0.8, zorder=2)
            ax.plot([xs[s]], [mu[s]], zorder=3, **dots(st if s == "LOM" else hollow(st)))
        ax.annotate("", xy=(xs["±1"], mu["±1"]), xytext=(xs["LOM"], mu["LOM"]), zorder=1,
                    arrowprops={"arrowstyle": "-|>", "color": st["color"], "lw": 0.75, "shrinkA": 3.5,
                                "shrinkB": 3.5, "mutation_scale": 6})
        handles.append(legend_handle(st, rs.legend_name(m)))
        pos[m] = (xs, mu)
    xs, mu = pos["official"]
    for s, txt in (("LOM", "LOM"), ("±1", "±1 stop")):
        ax.annotate(txt, (xs[s], mu[s]), xytext=(-7, 0), textcoords="offset points", ha="right", va="center",
                    fontsize=rs.TICK_PT, color=rs.INK2)
    import matplotlib.transforms as mtrans
    tr = mtrans.blended_transform_factory(ax.transData, ax.transAxes)
    ax.text(float(np.mean(one)), 0.04, f"{names['one_params']} parameters", transform=tr, ha="center", va="bottom",
            fontsize=rs.TICK_PT, color=rs.INK2)
    ax.text(float(np.mean(lum)), 0.04, f"{names['lum_params']} parameters", transform=tr, ha="center", va="bottom",
            fontsize=rs.TICK_PT, color=rs.INK2)
    lo = min(float(ps[(s, m)].mean() - ps[(s, m)].std(ddof=1)) for s in sets for m in ft.MODELS)
    hi = max(float(ps[(s, m)].mean() + ps[(s, m)].std(ddof=1)) for s in sets for m in ft.MODELS)
    ax.set_ylim(lo - 0.25 * (hi - lo), hi + 0.08 * (hi - lo))
    ax.set_xscale("log")
    ax.set_xlim(12, 3e6)
    ax.set_xlabel("curve parameters (log scale)")
    ax.set_ylabel("bm PSNR (dB)")
    fig.legend(handles=handles, loc="outside upper center", ncols=4, **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 14: h1_lom
def h1_fails(eff):
    """M2 plan 6.5: a decision scene fails if bm PSNR is below −2× noise, or SSIM worse (lower) or LPIPS worse
    (higher) beyond 2× noise. eff: metric -> effect dict (a − b)."""
    out = []
    if eff["psnr_gtmean"]["diff"] < 0 and eff["psnr_gtmean"]["real"]:
        out.append("bm PSNR")
    if eff["ssim"]["diff"] < 0 and eff["ssim"]["real"]:
        out.append("SSIM")
    if eff["lpips"]["diff"] > 0 and eff["lpips"]["real"]:
        out.append("LPIPS")
    return out


def fig_h1_lom(ctx, plt, widths):
    """F03 and F04 merged: LOM per scene, the four core models, seed dots and a bar at the mean; rows bm PSNR, raw PSNR,
    LPIPS. Means checked against T1's scene cells; the paired effects against rung2/summary's R1 (C2)."""
    from matplotlib.ticker import MaxNLocator
    key, n, names = "h1_lom", rs.Numbers(), {}
    ftj = ctx.J("final_tables")
    src_r1 = "results/rung2/summary/numbers.json"
    r1 = ctx.J("rung2/summary")["R1_rung2_minus_detach"]
    r1id = ctx.J("rung2/summary_rung2id")["R1_rung2_minus_detach"]
    metrics = [("psnr_gtmean", "bm PSNR (dB)"), ("psnr", "PSNR (dB)"), ("lpips", "LPIPS (↓ better)")]
    vals = {}
    for k in ab.VAL:
        for sc in ft.SCENES:
            for m in ft.MODELS:
                x = per_seed(ctx, "LOM", m, k, sc)
                c = ftj["T1"]["LOM"][m][sc][k]
                ctx.cmp(key, f"T1 LOM {sc} {m} {k} mean", x.mean(), c["mean"])
                ctx.cmp(key, f"T1 LOM {sc} {m} {k} sd", x.std(ddof=1), c["sd"])
                vals[(k, sc, m)] = x
        for g in ft.GROUPS:
            for a, ref in (("rung2", r1), ("rung2id", r1id)):
                e = ab.effect(per_seed(ctx, "LOM", a, k, g), per_seed(ctx, "LOM", "detach", k, g))
                ctx.cmp(key, f"R1 {a} − detach {g} {k} diff", e["diff"], ref[g][k]["diff"])
                ctx.cmp(key, f"R1 {a} − detach {g} {k} noise", e["noise"], ref[g][k]["noise"])
    # the rule, recomputed, against the summary's decision line (H1) and h1b's per-scene result (H1b)
    dec = " ".join(ctx.J("rung2/summary")["decisions"])
    fails = {sc: h1_fails(r1[sc]) for sc in ab.H1_SCENES}
    for sc, f in fails.items():
        want = f"{sc}: fails: {', '.join(f)}" if f else f"{sc}: meets"
        if want not in dec:
            raise SystemExit(f"[h1_lom] the H1 rule gives {want!r}; rung2/summary's decision line does not")
    if [sc for sc, f in fails.items() if f] != ["bike"] or fails["bike"] != ["bm PSNR"]:
        raise SystemExit(f"[h1_lom] the caption says only bike's bm PSNR fails; the rule gives {fails}")
    eb, ep = r1["bike"]["psnr_gtmean"], r1["pooled"]["psnr_gtmean"]
    names["bike_eff"] = n.add(rs.f_num(eb["diff"], 2, True), eb["diff"], src_r1,
                              "R1_rung2_minus_detach/bike/psnr_gtmean/diff")
    names["bike_x"] = n.add(rs.f_mult(eb["x_noise"]), eb["x_noise"], src_r1,
                            "R1_rung2_minus_detach/bike/psnr_gtmean/x_noise")
    names["bike_noise"] = n.add(f"{eb['noise']:.2f}", eb["noise"], src_r1, "R1_rung2_minus_detach/bike/psnr_gtmean/noise")
    names["pooled_eff"] = n.add(rs.f_num(ep["diff"], 2, True), ep["diff"], src_r1,
                                "R1_rung2_minus_detach/pooled/psnr_gtmean/diff")
    names["pooled_x"] = n.add(rs.f_mult(ep["x_noise"]), ep["x_noise"], src_r1,
                              "R1_rung2_minus_detach/pooled/psnr_gtmean/x_noise")
    check_t2_effect(key, t2_words(ctx, n, names, "H1", "H1"), eb, 2)
    d, noise, x = ctx.J("rung2/summary_headstart_seeds012")["decisions"]["pooled"]["bm"]  # as final_tables.headstart
    hs = {"diff": d, "noise": noise, "x_noise": x, "real": abs(d) > 2 * noise}
    check_t2_effect(key, t2_words(ctx, n, names, "head start", "hs"), hs, 3)
    h1b = ctx.J("h1b/summary")
    check_t2_effect(key, t2_words(ctx, n, names, "H1b", "H1b"),
                    ft.norm(h1b["effects"]["rung2id − detach"]["pooled"]["psnr_gtmean"]), 2)
    n_checks = len(ab.H1_SCENES) * 3
    names["H1b_n"] = n.add(f"{h1b['h1']['n_pass']} of {n_checks}", h1b["h1"]["n_pass"],
                           "results/h1b/summary/numbers.json", "h1/n_pass (of 4 scenes × 3 metrics)")
    long = ctx.J("long50k/summary")
    check_t2_effect(key, t2_words(ctx, n, names, "E8 R1", "E8", fields=("Effect", "× noise", "Verdict", "Class",
                                                                        "Logged prediction")),
                    ft.norm(long["R1"]["delta50"]), 3)
    cfg50 = RESULTS / "long50k" / "bike_rung2id_seed0" / "cfg.json"
    ctx.inputs.add(cfg50)
    s50 = int(json.loads(cfg50.read_text(encoding="utf-8"))["max_steps"])
    names["k50"] = n.add(steps_k(s50), s50, rel(cfg50), "max_steps")
    names["k10"] = n.add(steps_k(ab.STEPS), ab.STEPS, "Luminance-GS/examples/rung2_ablation.py", "STEPS")

    fig, axs = plt.subplots(3, 5, figsize=(widths["full"], 5.4))
    jit = np.array([-0.15, 0.0, 0.15])
    for i, (k, lab) in enumerate(metrics):
        for j, sc in enumerate(ft.SCENES):
            ax = axs[i, j]
            if sc == "shrub":
                ax.set_facecolor(rs.SHADE)
            for xi, m in enumerate(ft.MODELS):
                st = rs.model_style(m)
                x = vals[(k, sc, m)]
                ax.plot(xi + jit, x, zorder=3, **dots(st, 0.75))
                ax.plot([xi - 0.34, xi + 0.34], [x.mean()] * 2, color=st["color"], lw=1.5, solid_capstyle="butt",
                        zorder=2)
            ax.set_xlim(-0.6, 3.6)
            ax.set_xticks([])
            ax.yaxis.set_major_locator(MaxNLocator(4))
            if j == 0:
                ax.set_ylabel(lab)
            heading = sc if i == 0 else None
            if j == 0:
                rs.panel_letter(ax, "abc"[i], heading)
            elif heading:
                ax.set_title(heading, loc="center", fontsize=rs.LABEL_PT, pad=4)
            if sc == "shrub" and i == len(metrics) - 1:
                ax.set_xlabel("does not decide", fontsize=rs.TICK_PT, color=rs.INK2)
    fig.legend(handles=[legend_handle(rs.model_style(m), rs.legend_name(m)) for m in ft.MODELS],
               loc="outside upper center", ncols=4, **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 15: h2_2x2
def fig_h2_2x2(ctx, plt, widths):
    """F05 redrawn: ±1, per scene and pooled, bm PSNR (mean ± sd) of detach and rung2 with the shared (x = 0) and the
    exposure-aware dark branch (x = 1). Cells checked against R3_2x2_cells.csv; the main effects against R4 (C2)."""
    key, k, n, names = "h2_2x2", "psnr_gtmean", rs.Numbers(), {}
    r2 = ctx.J("rung2/summary")
    src_r2 = "results/rung2/summary/numbers.json"
    cells = ["detach", "detachexp", "rung2", "rung2exp"]
    csvc = {(r["scene"], r["cell"]): r for r in ctx.csv("rung2/summary/R3_2x2_cells.csv")}
    r4 = {(row["effect"].split(":")[0].split(" (")[0], row["scene"], row["metric"]): row for row in r2["R4"]}
    groups = list(ft.SCENES) + ["pooled"]
    vals = {}
    for g in groups + ["pooled_no_shrub"]:
        for kk in ab.VAL:
            for c in cells:
                x = per_seed(ctx, "±1", c, kk, g)
                for i, s in enumerate(ft.SEEDS):
                    ctx.cmp(key, f"R3 cells {g} {c} {kk} seed {s}", x[i], float(csvc[(g, c)][f"{kk}_seed{s}"]))
                vals[(g, c, kk)] = x
            d, de, r, rx = (vals[(g, c, kk)] for c in cells)
            for lab, x in (("curve model", 0.5 * ((r - d) + (rx - de))), ("dark branch", 0.5 * ((de - d) + (rx - r)))):
                if (lab, g, kk) in r4:
                    ctx.cmp(key, f"R4 {lab} {g} {kk}", x.mean(), r4[(lab, g, kk)]["mean"])
    for lab, nm in (("curve model", "curve"), ("dark branch", "dark")):
        row = r4[(lab, "pooled", k)]
        names[f"{nm}_eff"] = n.add(rs.f_num(row["mean"], 2, True), row["mean"], src_r2, f"R4/{row['effect']}/pooled/{k}")
        names[f"{nm}_x"] = n.add(rs.f_mult(row["x_noise"]), row["x_noise"], src_r2,
                                 f"R4/{row['effect']}/pooled/{k}/x_noise")
    check_t2_effect(key, t2_words(ctx, n, names, "H2", "H2"), ft.norm(r4[("curve model", "pooled", k)]), 2)
    # the pseudo-target leak (pooled, paired; R5a): rung2 against detach, and the photo itself
    leak = {r["row"]: np.array([float(r[f"seed{s}"]) for s in ft.SEEDS]) for r in ctx.csv("rung2/summary/R5a_leak.csv")
            if r["scene"] == "pooled" and r["metric"] == "pseudo_leak_paired"}
    inp = [np.array([float(r[f"seed{s}"]) for s in ft.SEEDS]) for r in ctx.csv("rung2/summary/R5a_leak.csv")
           if r["scene"] == "pooled" and r["metric"] == "input_leak_paired" and r["row"] == "rung2"][0]
    ref = r2["R5a_leak_rung2_minus_detach"]["pooled"]
    ctx.cmp(key, "R5a pooled leak rung2 − detach", leak["rung2"].mean() - leak["detach"].mean(), ref["diff"])
    src_leak = "results/rung2/summary/R5a_leak.csv"
    for m in ("rung2", "detach"):
        names[f"leak_{m}"] = n.add(f"{leak[m].mean():.3f}", leak[m].mean(), src_leak,
                                   f"pooled/{m}/pseudo_leak_paired (mean of seeds)")
    names["leak_photo"] = n.add(f"{inp.mean():.2f}", inp.mean(), src_leak, "pooled/rung2/input_leak_paired")
    for m in ("detach", "rung2"):
        names[f"{m}_pooled"] = n.add(f"{vals[('pooled', m, k)].mean():.2f}", vals[("pooled", m, k)].mean(),
                                     "results/rung2/summary/R3_2x2_cells.csv", f"pooled/{m}/{k} (mean of seeds)")

    fig, axs = plt.subplots(2, 3, figsize=(widths["full"], 4.3))
    off = {"detach": -0.04, "rung2": 0.04}
    for idx, (ax, g) in enumerate(zip(axs.flat, groups)):
        for base, exp in (("detach", "detachexp"), ("rung2", "rung2exp")):
            sb, se = rs.model_style(base), rs.model_style(exp)
            mb, me = vals[(g, base, k)].mean(), vals[(g, exp, k)].mean()
            ax.plot([off[base], 1 + off[base]], [mb, me], color=sb["color"], linestyle=sb["linestyle"], lw=1.0,
                    zorder=2)
            for xi, c, st in ((0, base, sb), (1, exp, se)):
                x = vals[(g, c, k)]
                ax.errorbar(xi + off[base], x.mean(), yerr=x.std(ddof=1), fmt="none", ecolor=st["color"],
                            elinewidth=0.8, capsize=2.5, capthick=0.8, zorder=3)
                ax.plot([xi + off[base]], [x.mean()], zorder=4, **dots(st))
        ax.set_xticks([0, 1], ["shared", "exposure-aware"])
        ax.set_xlim(-0.45, 1.45)
        rs.panel_letter(ax, "abcdef"[idx], "pooled (five scenes)" if g == "pooled" else g)
        if idx % 3 == 0:
            ax.set_ylabel("bm PSNR (dB)")
    for ax in axs[1]:
        ax.set_xlabel("dark branch")
    fig.legend(handles=[legend_handle(rs.model_style(c), rs.legend_name(c)) for c in cells],
               loc="outside upper center", ncols=4, **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 17: hue_bike
def fig_hue_bike(ctx, plt, widths):
    """F20 redrawn: bike's hue error per model (mean ± sd over seeds), LOM filled and ±1 hollow. The core four in their
    styles; the other variants in the non-model black, named on the axis (no legend mixes the groups)."""
    from diagnostics import HUE_GT_SAT_MIN, HUE_GT_VAL_MIN, HUE_PRED_SAT_MIN
    key, n, names = "hue_bike", rs.Numbers(), {}
    ftj, runs = ctx.J("final_tables"), ctx.runs()
    t4, t4csv = ftj["T4"]["T4d"], {r["Model"]: r for r in ctx.csv("final_tables/T4d.csv")}
    src = "results/final_tables/numbers.json"
    data = {}
    for m, label in ft.HUE_ARMS:
        for s in ("LOM", "±1"):
            if (s, m) not in runs:
                ctx.cmp(key, f"T4d.csv {label} {s}", "not run", t4csv[label][s])
                continue
            x = ft.per_seed(runs, (s, m), "hue_err_sat_deg", "bike")
            ctx.cmp(key, f"T4d {m} {s} mean", x.mean(), t4[m][s]["mean"])
            ctx.cmp(key, f"T4d {m} {s} sd", x.std(ddof=1), t4[m][s]["sd"])
            ctx.cmp(key, f"T4d.csv {label} {s}", ft.pm(x.mean(), x.std(ddof=1), 1), t4csv[label][s])
            data[(m, s)] = x
            names[f"{m}_{s}"] = n.add(f"{x.mean():.1f}", x.mean(), src, f"T4/T4d/{m}/{s}/mean")
    src_d = "Luminance-GS/examples/diagnostics.py"
    names["sat"] = n.add(f"{HUE_GT_SAT_MIN:g}", HUE_GT_SAT_MIN, src_d, "HUE_GT_SAT_MIN")
    names["val"] = n.add(f"{HUE_GT_VAL_MIN:g}", HUE_GT_VAL_MIN, src_d, "HUE_GT_VAL_MIN")
    names["pred_sat"] = n.add(f"{HUE_PRED_SAT_MIN:g}", HUE_PRED_SAT_MIN, src_d, "HUE_PRED_SAT_MIN")
    for rid, p in (("E5", "E5"), ("E7 hue", "E7"), ("M6 4.2", "M6"), ("M6b 4.3", "M6b")):
        t2_words(ctx, n, names, rid, p, fields=("Verdict", "Class"))

    fig, ax = plt.subplots(figsize=(widths["2/3"], 3.2))
    n_core = sum(m in ft.MODELS for m, _ in ft.HUE_ARMS)
    ys = [i if i < n_core else i + 0.6 for i in range(len(ft.HUE_ARMS))]
    for (m, label), y in zip(ft.HUE_ARMS, ys):
        st = rs.model_style(m) if m in ft.MODELS else rs.nonmodel_style(0, m)
        for s, dy in (("LOM", -0.16), ("±1", 0.16)):
            if (m, s) not in data:
                continue
            x = data[(m, s)]
            ax.errorbar(x.mean(), y + dy, xerr=x.std(ddof=1), fmt="none", ecolor=st["color"], elinewidth=0.8,
                        capsize=2, capthick=0.8, zorder=2)
            ax.plot([x.mean()], [y + dy], zorder=3, **dots(st if s == "LOM" else hollow(st)))
    ax.set_yticks(ys, [label for _, label in ft.HUE_ARMS])
    ax.set_ylim(max(ys) + 0.6, -0.6)
    ax.tick_params(axis="y", length=0)
    ax.yaxis.grid(False)
    ax.xaxis.grid(True, color=rs.GRID, lw=0.4)
    ax.set_xlim(0, None)
    ax.set_xlabel("hue error on bike's saturated pixels (°)")
    base = rs.nonmodel_style(0, "LOM/±1 key")
    fig.legend(handles=[legend_handle({**base, "marker": "o", "markersize": 4.5}, "LOM"),
                        legend_handle({**base, "marker": "o", "markersize": 4.5}, "±1 stop", hollow=True)],
               loc="outside upper center", ncols=2, **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 18: rung3_decomp
M6B_EFFS = [("L_z", "rung3", "rung2id", "L_z = rung3 − rung2id (M6)", r"$L_z$ = rung3 − rung2id"),
            ("A", "rung3bt", "rung2id", "A = rung3bt − rung2id", r"$A$ = rung3bt − rung2id"),
            ("L_a", "rung3b", "rung3bt", "L_a = rung3b − rung3bt (H4b)", r"$L_a$ = rung3b − rung3bt")]
M6B_SETS = [("LOM", "LOM"), ("±1", "varying")]  # (final_tables' set label, the summary's tag)


class _TagBook:
    """rung2_ablation.interaction's Book: 'LOM rung3b' or 'varying rung3b' -> per-seed group means from the runs."""

    def __init__(self, ctx):
        self.ctx, self.label = ctx, {tag: lab for lab, tag in M6B_SETS}

    def vals(self, name, k, g):
        tag, v = name.split(" ")
        return per_seed(self.ctx, self.label[tag], v, k, g)


def m6b_effects(ctx, key, k="psnr_gtmean"):
    """L_z, A, L_a and the interaction per set and group, from the runs with rung2_ablation's own effect and
    interaction; checked against rung3b/summary (effects, interaction) and its cells.csv (per seed)."""
    b = ctx.J("rung3b/summary")
    cells = {(r["scene"], r["arm"], r["metric"]): np.array([float(r[f"seed{s}"]) for s in ft.SEEDS])
             for r in ctx.csv("rung3b/summary/cells.csv")}
    book, out = _TagBook(ctx), {}
    for lab, tag in M6B_SETS:
        for g in ft.GROUPS:
            for v in ab.M6B_ARMS:
                x = per_seed(ctx, lab, v, k, g)
                for i, s in enumerate(ft.SEEDS):
                    ctx.cmp(key, f"cells {tag} {v} {g} seed {s}", x[i], cells[(g, f"{tag} {v}", k)][i])
            for nm, a, bb, slab, _ in M6B_EFFS:
                e = ab.effect(per_seed(ctx, lab, a, k, g), per_seed(ctx, lab, bb, k, g))
                ref = b["effects"][f"{tag}: {slab}"][g][k]
                ctx.cmp(key, f"{tag} {nm} {g} diff", e["diff"], ref["diff"])
                ctx.cmp(key, f"{tag} {nm} {g} noise", e["noise"], ref["noise"])
                out[(tag, nm, g)] = e
            e = ab.interaction(book, tag, k, g)
            ref = b["interaction"][tag][g][k]
            ctx.cmp(key, f"{tag} I {g} diff", e["diff"], ref["diff"])
            ctx.cmp(key, f"{tag} I {g} noise", e["noise"], ref["noise"])
            out[(tag, "I", g)] = e
    return out


def fig_rung3_decomp(ctx, plt, widths):
    """F10 redrawn: L_z, A, L_a and I = L_a − L_z (bm PSNR, dB) per scene and pooled, LOM (a) and ±1 (b), whiskers
    ±2× seed noise (four-arm noise for I). Non-model colors."""
    key, k, n, names = "rung3_decomp", "psnr_gtmean", rs.Numbers(), {}
    eff = m6b_effects(ctx, key, k)
    b = ctx.J("rung3b/summary")
    src = "results/rung3b/summary/numbers.json"
    for lab, tag in M6B_SETS:
        for nm in ("L_z", "A", "L_a", "I"):
            e = eff[(tag, nm, "pooled")]
            names[f"{nm}_{lab}"] = n.add(rs.f_num(e["diff"], 2, True), e["diff"], src, f"{tag} {nm}/pooled/{k}/diff")
            names[f"{nm}_{lab}_x"] = n.add(rs.f_mult(e["x_noise"]), e["x_noise"], src,
                                           f"{tag} {nm}/pooled/{k}/x_noise")
        rp = b["ratios"][tag]["pooled"]["R_prime"]
        names[f"Rp_{lab}"] = n.add(f"{rp:.2f}", rp, src, f"ratios/{tag}/pooled/R_prime")
        e = ft.norm(b["effects"][f"{tag}: rung3b − rung2id"]["pooled"][k])
        names[f"b2id_{lab}"] = n.add(rs.f_num(e["diff"], 2, True), e["diff"], src, f"effects/{tag}: rung3b − rung2id")
        names[f"b2id_{lab}_x"] = n.add(rs.f_mult(e["x_noise"]), e["x_noise"], src,
                                       f"effects/{tag}: rung3b − rung2id/x_noise")
    sofa = eff[("varying", "L_a", "sofa")]
    names["sofa"] = n.add(rs.f_num(sofa["diff"], 2, True), sofa["diff"], src, "varying L_a/sofa/psnr_gtmean/diff")
    names["sofa_x"] = n.add(rs.f_mult(sofa["x_noise"]), sofa["x_noise"], src, "varying L_a/sofa/psnr_gtmean/x_noise")
    check_t2_effect(key, t2_words(ctx, n, names, "H4", "H4"), eff[("LOM", "L_z", "pooled")], 2)
    check_t2_effect(key, t2_words(ctx, n, names, "H4b", "H4b"), eff[("LOM", "L_a", "pooled")], 2)
    check_t2_effect(key, t2_words(ctx, n, names, "H4c", "H4c", fields=("Effect", "× noise", "Verdict", "Class",
                                                                        "Logged prediction")),
                    eff[("LOM", "I", "pooled")], 2)

    groups = list(ft.SCENES) + ["pooled"]
    series = [(nm, lab) for nm, *_, lab in M6B_EFFS] + [("I", r"$I = L_a - L_z$")]
    off = [-0.27, -0.09, 0.09, 0.27]
    fig, axs = plt.subplots(1, 2, figsize=(widths["full"], 3.1), sharey=True)
    x = np.arange(len(groups))
    handles = []
    for ax, (lab, tag), letter in zip(axs, M6B_SETS, "ab"):
        ax.axhline(0, color=rs.NEUTRAL, lw=0.75, zorder=1)
        for i, (nm, label) in enumerate(series):
            st = rs.nonmodel_style(i, nm)
            d = np.array([eff[(tag, nm, g)]["diff"] for g in groups])
            w = np.array([2 * eff[(tag, nm, g)]["noise"] for g in groups])
            ax.errorbar(x + off[i], d, yerr=w, fmt="none", ecolor=st["color"], elinewidth=0.8, capsize=2,
                        capthick=0.8, zorder=2)
            h, = ax.plot(x + off[i], d, zorder=3, label=label, **dots(st))
            if letter == "a":
                handles.append(h)
        ax.set_xticks(x, groups)
        ax.set_xlim(-0.55, len(groups) - 0.45)
        rs.panel_letter(ax, letter, "LOM" if lab == "LOM" else "±1 stop")
    axs[0].set_ylabel("bm PSNR effect (dB)")
    fig.legend(handles=handles, loc="outside upper center", ncols=2, **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 19: rung3_contrast
def md_table_after(text, marker):
    """The first Markdown table after the line that contains `marker`: a list of {header: cell}."""
    lines = text.splitlines()
    i = next(j for j, x in enumerate(lines) if marker in x)
    rows = []
    for x in lines[i + 1:]:
        if x.startswith("|"):
            rows.append([c.strip() for c in x.strip().strip("|").split("|")])
        elif rows:
            break
    head = rows[0]
    return [dict(zip(head, r)) for r in rows[2:]]


def fig_rung3_contrast(ctx, plt, widths):
    """F11 redrawn: the lit/shadow brightness ratio per LOM scene of the photos, the GT (M6, post hoc), and the
    photo-only preview pseudo-targets of rung2id, rung3, rung3bt and rung3b. Data: the M6b preview (sha256 as logged,
    rung2_ablation.load_preview_predictions); checked against rung3b/summary's printed table (C2)."""
    key, n, names = "rung3_contrast", rs.Numbers(), {}
    pred = ab.load_preview_predictions(ab.PREVIEW_M6B, ab.PREVIEW_M6B_SHA256, "M6b plan 4.4")
    ctx.inputs.add(ab.PREVIEW_M6B)
    prev = {r["scene"]: r for r in pred["lom"]}
    md_p = RESULTS / "rung3b" / "summary" / "tables.md"
    ctx.inputs.add(md_p)
    table = {r["scene"]: r for r in md_table_after(md_p.read_text(encoding="utf-8"), "Lit/shadow brightness ratio")}
    series = [("photo", "photo", lambda sc: prev[sc]["photo_lit_over_sh"], 3),
              ("GT", "GT (M6)", lambda sc: ab.GT_RATIO_M6[sc], 2),
              ("rung2id", "rung2id", lambda sc: prev[sc]["rung2id_lit_over_sh"], 3),
              ("rung3", "rung3", lambda sc: prev[sc]["rung3_lit_over_sh"], 3),
              ("rung3bt", "rung3bt", lambda sc: prev[sc]["rung3bt_lit_over_sh"], 3),
              ("rung3b", "rung3b", lambda sc: prev[sc]["rung3b_lit_over_sh"], 3)]
    vals = {}
    for nm, col, f, nd in series:
        for sc in ft.SCENES:
            v = float(f(sc))
            ctx.cmp(key, f"rung3b/summary tables.md {sc} {col}", f"{v:.{nd}f}", table[sc][col])
            vals[(nm, sc)] = v
    src_p = rel(ab.PREVIEW_M6B)
    for nm, *_ in series:
        v = [vals[(nm, sc)] for sc in ft.SCENES]
        src = "Luminance-GS/examples/rung2_ablation.py" if nm == "GT" else src_p
        kk = "GT_RATIO_M6 (from M6_results.md section 2)" if nm == "GT" else f"lom/*/{nm}_lit_over_sh"
        names[f"{nm}_rng"] = n.add(rng(v, 2), v, src, kk + " (min–max over scenes)")
    rl = ctx.J("rung3/replay_long")["rows"]
    move = [r["ratio_rung3_long"] - r["ratio_rung3_short"] for r in rl]
    for r in rl:
        ctx.cmp(key, f"A2 {r['scene']} rung3 ratio at 10k = preview", r["ratio_rung3_short"],
                vals[("rung3", r["scene"])])
    src_a2 = "results/rung3/replay_long/numbers.json"
    names["a2_move"] = n.add(rs.f_num(max(move), 2, True), max(move), src_a2,
                             "rows/*: ratio_rung3_long − ratio_rung3_short (max)")
    names["a2_rng"] = n.add(rng([r["ratio_rung3_long"] for r in rl], 2), [r["ratio_rung3_long"] for r in rl],
                            src_a2, "rows/*/ratio_rung3_long (min–max)")
    names["k10"] = n.add(steps_k(ab.STEPS), ab.STEPS, "Luminance-GS/examples/rung2_ablation.py", "STEPS")
    long = int(rl[0]["long"])
    if any(int(r["long"]) != long for r in rl):
        raise SystemExit("[rung3_contrast] A2's long replays differ in length")
    names["k50"] = n.add(steps_k(long), long, src_a2, "rows/*/long")

    sty = {"photo": hollow(rs.nonmodel_style(0, "photo")),
           "GT": {**rs.nonmodel_style(0, "GT"), "marker": "_", "markersize": 9, "markeredgewidth": 1.6},
           "rung2id": rs.model_style("rung2id"), "rung3": rs.nonmodel_style(1, "rung3"),
           "rung3bt": rs.nonmodel_style(2, "rung3bt"), "rung3b": rs.nonmodel_style(3, "rung3b")}
    label = {"photo": "dark photo", "GT": "ground truth (post hoc)", "rung2id": "rung2id", "rung3": "rung3",
             "rung3bt": "rung3bt", "rung3b": "rung3b"}
    fig, ax = plt.subplots(figsize=(widths["2/3"], 3.0))
    x = np.arange(len(ft.SCENES))
    offs = np.linspace(-0.3, 0.3, len(series))
    hs = {}
    for (nm, *_), o in zip(series, offs):
        h, = ax.plot(x + o, [vals[(nm, sc)] for sc in ft.SCENES], label=label[nm], zorder=3, **dots(sty[nm]))
        hs[nm] = h
    ax.set_xticks(x, ft.SCENES)
    ax.set_xlim(-0.55, len(ft.SCENES) - 0.45)
    ax.set_ylabel("lit / shadow brightness ratio")
    leg = fig.legend(handles=[hs[k] for k in ("photo", "GT", "rung3", "rung3bt", "rung3b")],
                     loc="outside right upper", **MARKER_LEGEND)
    # The core model gets its own legend (legend_mix), set right under the first once the layout has placed it.
    fig.canvas.draw()
    bb = leg.get_window_extent().transformed(fig.transFigure.inverted())
    fig.legend(handles=[hs["rung2id"]], loc="upper left", bbox_to_anchor=(bb.x0, bb.y0), borderaxespad=0,
               **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 20: stills_bike
def fig_stills_bike(ctx, plt, widths):
    """F12 recomposed: bike, seed 0, the first test view (V1's fixed rule): input, the four core models and the GT;
    row 1 as rendered, row 2 brightness-matched (the bm PSNR scaling). Data: final_figures.scene_views, which also
    recomputes each render's PSNR from its PNG against the GT (stop if any differs by more than 0.01 dB)."""
    import final_figures as ff
    key, n, names = "stills_bike", rs.Numbers(), {}
    labels, views, checks = ctx.memo("bike_views", lambda: ff.scene_views("bike", ff.MAIN))
    bad = [c for c in checks if not c["pass"]]
    if bad or labels != list(ff.MAIN):
        raise SystemExit(f"[stills_bike] the PNG check failed or a model is missing: {bad or labels}")
    v = views[0]
    if v["i"] != 0:
        raise SystemExit("[stills_bike] not the first test view")
    for m in labels:
        rd = ff.run_dir("bike", m, ff.MAIN)
        ctx.inputs |= {rd / "renders" / "val_0000_enh.png", rd / "rescore" / "val_metrics.csv", rd / "cfg.json"}
        src = rel(rd / "rescore" / "val_metrics.csv")
        p, b = v["labels"][m]
        names[f"{m}_psnr"] = n.add(f"{p:.2f}", p, src, f"view {v['name']}/psnr")
        names[f"{m}_bm"] = n.add(f"{b:.2f}", b, src, f"view {v['name']}/psnr_gtmean")
    worst = max(c["abs_d"] for c in checks)
    out_checks = {"png_check": {"views": len(checks), "max_abs_d_db": worst, "tol_db": ff.PNG_TOL, "result": "pass",
                                "view": v["name"]}}
    names["tol"] = n.add(f"{ff.PNG_TOL:g}", ff.PNG_TOL, "Luminance-GS/examples/final_figures.py", "PNG_TOL")

    h_img, w_img = v["gt"].shape[:2]
    W, left, gap, head, lab, rgap = widths["full"], 0.2, 0.05, 0.22, 0.17, 0.05
    ncol = len(labels) + 2
    pw = (W - left - gap * (ncol - 1)) / ncol
    ph = pw * h_img / w_img
    H = head + 2 * (ph + lab) + rgap + 0.02
    fig = fixed_figure(plt, (W, H))
    cols = [("input", [v["input"], ff.bm(v["input"], v["gt"])], None)]
    cols += [(m, [v["renders"][m], ff.bm(v["renders"][m], v["gt"])], v["labels"][m]) for m in labels]
    cols += [("ground truth", [v["gt"], v["gt"]], None)]
    for j, (title, imgs, lb) in enumerate(cols):
        x0 = left + j * (pw + gap)
        fig.text((x0 + pw / 2) / W, (H - head / 2) / H, title, ha="center", va="center", fontsize=rs.LABEL_PT)
        for i, img in enumerate(imgs):
            top = H - head - i * (ph + lab + rgap)
            ax = fig.add_axes([x0 / W, (top - ph) / H, pw / W, ph / H])
            ax.imshow(img, interpolation="none")
            ax.set_axis_off()
            if lb:
                txt = f"PSNR {names[f'{title}_psnr']}" if i == 0 else f"bm PSNR {names[f'{title}_bm']}"
                fig.text((x0 + pw / 2) / W, (top - ph - 0.025) / H, txt, ha="center", va="top", fontsize=rs.TICK_PT)
    for i, txt in enumerate(("as rendered", "brightness-matched")):
        top = H - head - i * (ph + lab + rgap)
        fig.text(left / 2 / W, (top - ph / 2) / H, txt, rotation=90, ha="center", va="center", fontsize=rs.TICK_PT)
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names, "checks": out_checks}


# ------------------------------------------------------------------ Fig. 21: gaussians
# The panel (C10, 2026-12-13): on white, pale Gaussians (chair's and sofa's walls) vanish; a dark panel (V1c's) would
# hide the black training cameras and dark points and costs ink. A light gray keeps both pale and dark points.
GAUSS_PANEL = "#e3e3e3"


def fig_gaussians(ctx, plt, widths):
    """F14 redrawn: rung2id (seed 0, final step) Gaussian centers with opacity above 0.5 in each scene, oblique view,
    colored by their enhanced base color; training cameras black, test cameras gray. Data: render_3d.gaussian_cloud
    on the CPU (unchanged); its counts and box checked against V1c's gaussians.json (C2)."""
    import final_figures as ff
    import render_3d as r3
    from matplotlib.lines import Line2D
    from mpl_toolkits.mplot3d.art3d import Line3DCollection
    key, n, names = "gaussians", rs.Numbers(), {}
    g_p, p_p = RESULTS / "final_figures" / "v1c" / "gaussians.json", RESULTS / "final_figures" / "v1c" / "paths.json"
    ctx.inputs |= {g_p, p_p}
    g_log = json.loads(g_p.read_text(encoding="utf-8"))["scenes"]
    paths = json.loads(p_p.read_text(encoding="utf-8"))

    def load(sc):
        run = r3.Run(ff.run_dir(sc, "rung2id", ff.MAIN), device="cpu")
        run.load(run.last_step)
        return (run, *r3.gaussian_cloud(run))

    clouds = {sc: ctx.memo(("cloud", sc), lambda sc=sc: load(sc)) for sc in ft.SCENES}
    for sc, (run, pts, rgb, cam_t, cam_R, info) in clouds.items():
        ctx.inputs |= {run.ckpt, run.dir / "cfg.json"}
        for f in ("n_gaussians", "n_opaque", "n_opaque_in_box", "n_drawn"):
            ctx.cmp(key, f"v1c {sc} {f}", info[f], g_log[sc][f])
        for f in ("box_lo", "box_hi"):
            for i, (a, b) in enumerate(zip(info[f], g_log[sc][f])):
                ctx.cmp(key, f"v1c {sc} {f}[{i}]", a, b)
        if not info["check_cameras_face_centre"]:
            raise SystemExit(f"[gaussians] {sc}: a camera does not face the scene center")
    spans = [paths[sc]["P1"]["azimuth_span_deg"] for sc in ft.SCENES]
    names["arc"] = n.add(f"{min(spans):.0f}–{max(spans):.0f}", spans, rel(p_p), "<scene>/P1/azimuth_span_deg")
    src_r3 = "Luminance-GS/examples/render_3d.py"
    names["opacity"] = n.add(f"{r3.SCATTER_OPACITY:g}", r3.SCATTER_OPACITY, src_r3, "SCATTER_OPACITY")
    lo, hi = r3.SCATTER_PCT
    names["pct"] = n.add(f"{lo:.0f}st–{hi:.0f}th", r3.SCATTER_PCT, src_r3, "SCATTER_PCT")
    names["max_pts"] = n.add(f"{r3.SCATTER_MAX_POINTS:,}", r3.SCATTER_MAX_POINTS, src_r3, "SCATTER_MAX_POINTS")
    drawn = [clouds[sc][-1]["n_drawn"] for sc in ft.SCENES]
    opaque = [clouds[sc][-1]["n_opaque"] for sc in ft.SCENES]
    names["opaque_rng"] = n.add(f"{min(opaque):,}–{max(opaque):,}", opaque, rel(g_p), "scenes/*/n_opaque")
    ntr = [clouds[sc][0].parser.lentrain for sc in ft.SCENES]
    names["ntrain_rng"] = n.add(f"{min(ntr)}–{max(ntr)}", ntr, "each run's Parser", "lentrain")
    view = r3.SCATTER_VIEWS[0]

    W, H = widths["full"], 4.5
    fig = fixed_figure(plt, (W, H))
    cw, ch, head = W / 3, (H - 0.05) / 2, 0.22
    for idx, sc in enumerate(ft.SCENES):
        run, pts, rgb, cam_t, cam_R, info = clouds[sc]
        r, c = divmod(idx, 3)
        y0 = H - (r + 1) * ch
        ax = fig.add_axes([c * cw / W, y0 / H, cw / W, (ch - head) / H], projection="3d")
        p = run.parser
        depth = r3.FRUSTUM_DEPTH * float(np.median(np.linalg.norm(cam_t, axis=1)))
        ax.computed_zorder = False
        ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], c=rgb, s=0.5, linewidths=0, depthshade=False, rasterized=True,
                   zorder=1)
        for z, (ids, col, lw) in enumerate(((range(p.lentrain), rs.INK, 0.5),
                                            (range(p.lentrain, p.lentrain + p.lenval), rs.NEUTRAL, 0.9)), start=2):
            ax.add_collection3d(Line3DCollection(r3.frustum_segments(run, cam_t, cam_R, ids, depth), colors=col,
                                                 linewidths=lw, zorder=z))
        blo, bhi = np.array(info["box_lo"]), np.array(info["box_hi"])
        ax.set_xlim(blo[0], bhi[0])
        ax.set_ylim(blo[1], bhi[1])
        ax.set_zlim(blo[2], bhi[2])
        ax.set_box_aspect(tuple(bhi - blo), zoom=1.15)
        ax.view_init(elev=view[1], azim=view[2])
        ax.set_axis_off()
        ax.set_facecolor(GAUSS_PANEL)
        fig.text((c * cw + 0.08) / W, (y0 + ch - head / 2) / H, f"({'abcde'[idx]})", ha="left", va="center",
                 fontsize=rs.LETTER_PT, fontweight="bold")
        fig.text((c * cw + cw / 2) / W, (y0 + ch - head / 2) / H, sc, ha="center", va="center", fontsize=rs.LABEL_PT)
    fig.legend(handles=[Line2D([], [], color=rs.INK, lw=1.0, label="training cameras"),
                        Line2D([], [], color=rs.NEUTRAL, lw=1.2, label="test cameras")],
               loc="center", bbox_to_anchor=((2 * cw + cw / 2) / W, ch / 2 / H), frameon=False)
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names,
            "checks": {"gaussians": {sc: {f: clouds[sc][-1][f] for f in ("n_gaussians", "n_opaque", "n_drawn")}
                                     for sc in ft.SCENES}, "panel": GAUSS_PANEL}}


# ------------------------------------------------------------------ Fig. 22: scorecard
SCORE_METRIC_CUT = (" (the check that fails)", " (four decision scenes)", " (four-arm noise)")


def fig_scorecard(ctx, plt, widths):
    """F19 redrawn: every T2 reading with a seed-noise test as effect ÷ noise (symmetric log x), grouped by class,
    the ±2× band, filled = beyond it; at the right, each verdict and how it compares with the logged prediction.
    Data: final_tables' numbers.json T2 (its effects), checked against T2.csv's printed fields (C2, C13)."""
    key, n, names = "scorecard", rs.Numbers(), {}
    ftj, t2 = ctx.J("final_tables"), ctx.t2()
    src_t2 = "results/final_tables/T2.csv"
    for r in ftj["T2"]:
        for f in ("Class", "Effect", "× noise", "Verdict", "Logged prediction", "Matched"):
            ctx.cmp(key, f"T2 {r['ID']} {f}", r[f], t2[r["ID"]][f])
        if r["effect"] is not None:
            ctx.cmp(key, f"T2 {r['ID']} × noise printed", ft.fx(r["effect"]["x_noise"]), t2[r["ID"]]["× noise"])
    rows = [r for r in ftj["T2"] if r["effect"] is not None]
    order = [ft.C, ft.X, ft.P]
    rows = sorted(rows, key=lambda r: order.index(r["Class"]))
    allr = ftj["T2"]
    n_pred = sum(r["Logged prediction"] != "none logged" for r in allr)
    n_match = sum(r["Matched"] == "yes" for r in allr)
    misses = [r["ID"] for r in allr if r["Matched"] == "no"]
    if n_pred != sum(r["Matched"] in ("yes", "no") for r in allr):
        raise SystemExit("[scorecard] every logged prediction should be marked matched or not")
    names["n_all"] = n.add(str(len(allr)), len(allr), src_t2, "rows")
    names["n_plot"] = n.add(str(len(rows)), len(rows), src_t2, "rows with an effect and a seed noise")
    names["n_none"] = n.add(str(len(allr) - len(rows)), len(allr) - len(rows), src_t2, "rows without a seed-noise test")
    names["n_pred"] = n.add(str(n_pred), n_pred, src_t2, "rows with a logged prediction")
    names["n_match"] = n.add(str(n_match), n_match, src_t2, "Matched = yes")
    names["misses"] = ", ".join(misses)
    for c in order:
        names[f"n_{c.split()[0]}"] = n.add(str(sum(r["Class"] == c for r in allr)), None, src_t2, f"Class = {c}")
    for rid in ("H1", "E10 R0", "E10 R2"):
        t2_words(ctx, n, names, rid, rid.replace(" ", ""), fields=("Verdict", "× noise"))
    if names["E10R0_verdict"] != names["E10R2_verdict"]:
        raise SystemExit("[scorecard] the caption gives E10 R0 and R2 one verdict; T2 gives two")
    conf = [r for r in rows if r["Class"] == ft.C]
    out = [r for r in conf if abs(r["effect"]["x_noise"]) > 2]
    names["conf_plot"] = n.add(str(len(conf)), len(conf), src_t2, "confirmatory rows with a seed-noise test")
    names["conf_out"] = n.add(str(len(out)), len(out), src_t2, "of those, |× noise| > 2")
    if not (any(r["effect"]["x_noise"] > 2 for r in conf) and any(r["effect"]["x_noise"] < -2 for r in conf)):
        raise SystemExit("[scorecard] the talking point says beyond the band in both directions")

    def metric(r):
        m = r["Metric"]
        for cut in SCORE_METRIC_CUT:
            m = m.replace(cut, "")
        return m

    def verdict(r):
        if r["Matched"] == "yes":
            return f"{r['Verdict']} (as predicted)"
        if r["Matched"] == "no":
            return f"{r['Verdict']} (predicted: {r['Logged prediction']})"
        return r["Verdict"]

    slot = 0.19
    n_slots = len(rows) + 2 * (len(order) - 1) + len(order)
    fig, ax = plt.subplots(figsize=(widths["full"], slot * n_slots + 0.75))
    lin, lim = 5.0, 60
    ax.set_xscale("symlog", linthresh=lin, linscale=1.6)
    ax.set_xlim(-lim, lim)
    ax.axvspan(-2, 2, color=rs.BAND, lw=0, zorder=0)
    ax.axvline(0, color=rs.NEUTRAL, lw=0.75, zorder=1)
    y, ticks, left, right, prev = 0, [], [], [], None
    for r in rows:
        if r["Class"] != prev:
            if prev is not None:
                y += 2
            ax.text(-lim * 0.97, -y, r["Class"], ha="left", va="center", fontsize=rs.TICK_PT, fontweight="bold",
                    color=rs.INK2)
            y += 1
            prev = r["Class"]
        xv = r["effect"]["x_noise"]
        xc = float(np.clip(xv, -lim * 0.97, lim * 0.97))
        real = abs(xv) > 2
        ax.plot([xc], [-y], marker="o", markersize=4.5, linestyle="none", color=rs.INK, markeredgecolor=rs.INK,
                markerfacecolor=rs.INK if real else rs.WHITE, markeredgewidth=0.9, zorder=3)
        ticks.append(-y)
        left.append(f"{r['ID']} · {metric(r)}")
        right.append(verdict(r))
        y += 1
    ax.set_ylim(-(y - 0.4), 0.6)
    ax.set_yticks(ticks, left)
    ax.tick_params(axis="y", length=0)
    ax.yaxis.grid(False)
    ax.xaxis.grid(True, color=rs.GRID, lw=0.4)
    ax.spines["left"].set_visible(False)
    xt = [-40, -20, -10, -5, -2, 0, 2, 5, 10, 20, 40]
    shown = {-40, -10, -2, 0, 2, 10, 40}  # ±5 and ±20 keep a tick and grid line; their labels crowd on the left
    ax.set_xticks(xt, [rs.uminus(str(t)) if t in shown else "" for t in xt])
    ax.minorticks_off()
    ax.set_xlabel("effect ÷ seed noise (symmetric log scale)")
    ax2 = ax.twinx()
    ax2.set_ylim(ax.get_ylim())
    ax2.set_yticks(ticks, right)
    ax2.tick_params(axis="y", length=0)
    ax2.grid(False)
    for s in ("left", "right", "top"):
        ax2.spines[s].set_visible(False)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ batch B helpers: diagrams
TRAINER = EXAMPLES / "simple_trainer_ours.py"
LOG = REPO / "docs" / "RESEARCH_LOG.md"
GRAY_EDGE, GRAY_FILL = "#7f7f7f", "#f2f2f2"          # the 3DGS part (unchanged from Luminance-GS)
ORANGE_EDGE, ORANGE_FILL = "#d35400", "#fdf0e6"      # OneCurve-GS's curve branch (the rung2id hue)
STOP_RED = "#b2182b"                                 # the stop-gradient (the non-model dark red)


def source_value(ctx, path, pattern, what):
    """One value parsed from a source file (never typed): the pattern must match exactly once."""
    text = Path(path).read_text(encoding="utf-8")
    ctx.inputs.add(Path(path))
    hits = re.findall(pattern, text, re.M)
    if len(hits) != 1:
        raise SystemExit(f"[report_print_figures] {what}: {len(hits)} matches of {pattern!r} in {Path(path).name}")
    return hits[0]


def diagram_box(ax, x, y, w, h, lines, edge, fill, ls="-", bold_first=True, size=None, lw=0.9):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05", lw=lw, ec=edge, fc=fill,
                                ls=ls))
    size = size or rs.TICK_PT
    step = size * 1.32 / 72
    y0 = y + h / 2 + step * (len(lines) - 1) / 2
    for i, t in enumerate(lines):
        ax.text(x + w / 2, y0 - i * step, t, ha="center", va="center", fontsize=size,
                fontweight="bold" if (bold_first and i == 0) else "normal")


def diagram_arrow(ax, p0, p1, color=rs.INK, ls="-", lw=0.9, cs="arc3"):
    from matplotlib.patches import FancyArrowPatch
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=7, lw=lw, color=color, ls=ls,
                                 shrinkA=0, shrinkB=0, connectionstyle=cs))


def diagram_axes(plt, W, H):
    fig = fixed_figure(plt, (W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_axis_off()
    return fig, ax


def rung2_state(run_dir):
    p = Path(run_dir) / "diagnostics" / "rung2_state.json"
    return p, json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ Fig. 9: training_step
def fig_training_step(ctx, plt, widths):
    """One training step of OneCurve-GS for view k, drawn from the code (section 12 findings 1-3): the loss line and
    the Config defaults are parsed from simple_trainer_ours.py, the curve loss's constants from rung2.py, and K + N + 1
    from bike's rung2id run (checked against T1)."""
    import rung2
    key, n, names = "training_step", rs.Numbers(), {}
    src_tr, src_r2 = "Luminance-GS/examples/simple_trainer_ours.py", "Luminance-GS/examples/rung2.py"
    w_enh, w_curve = source_value(ctx, TRAINER, r"^\s*loss = loss_regress_low \+ ([\d.]+)\*loss_regress_enh \+ "
                                                r"loss_co \+ ([\d.]+) \* hist_loss\s*$", "the training loss")
    cfg = {}
    for name, typ in (("ssim_lambda", "float"), ("rung2_knots", "int"), ("rung2_smooth_lambda", "float"),
                      ("rung2_lr_F", "float"), ("rung2_lr_s", "float")):
        cfg[name] = source_value(ctx, TRAINER, rf"^\s*{name}: {typ} = ([^\s#]+)", f"Config.{name}")
    for name, want in (("rung2_attach", "none"), ("dark_branch", "shared"), ("rung2_knot_spacing", "quadratic"),
                       ("rung2_s_init", "measured")):
        got = source_value(ctx, TRAINER, rf"^\s*{name}: [^=]+= \"(\w+)\"", f"Config.{name}")
        if got != want:
            raise SystemExit(f"[training_step] Config.{name} defaults to {got!r}; the diagram draws {want!r}")
    step_w = source_value(ctx, EXAMPLES / "rung2.py", r"^\s*if step < (\d+):", "curve_weight's step")
    w0, w1 = rung2.curve_weight(0), rung2.curve_weight(int(step_w))
    names["w_enh"] = n.add(w_enh, float(w_enh), src_tr, "train(): loss = … line")
    names["w_curve"] = n.add(w_curve, float(w_curve), src_tr, "train(): loss = … line")
    names["ssim"] = n.add(cfg["ssim_lambda"], float(cfg["ssim_lambda"]), src_tr, "Config.ssim_lambda")
    names["K"] = n.add(cfg["rung2_knots"], int(cfg["rung2_knots"]), src_tr, "Config.rung2_knots")
    names["K1"] = n.add(str(int(cfg["rung2_knots"]) + 1), int(cfg["rung2_knots"]) + 1, src_tr,
                        "Config.rung2_knots + 1 (knot positions)")
    names["smooth"] = n.add(cfg["rung2_smooth_lambda"], float(cfg["rung2_smooth_lambda"]), src_tr,
                            "Config.rung2_smooth_lambda")
    names["lr_F"] = n.add(cfg["rung2_lr_F"], float(cfg["rung2_lr_F"]), src_tr, "Config.rung2_lr_F")
    names["lr_s"] = n.add(cfg["rung2_lr_s"], float(cfg["rung2_lr_s"]), src_tr, "Config.rung2_lr_s")
    names["prior_w"] = n.add(f"{rung2.PRIOR_WEIGHT:g}", rung2.PRIOR_WEIGHT, src_r2, "PRIOR_WEIGHT")
    names["prior_t"] = n.add(f"{rung2.PRIOR_TARGET_WEIGHT:g}", rung2.PRIOR_TARGET_WEIGHT, src_r2,
                             "PRIOR_TARGET_WEIGHT")
    names["step_w"] = n.add(step_w, int(step_w), src_r2, "curve_weight: the step where w drops")
    names["w0"] = n.add(f"{w0:g}", w0, src_r2, "curve_weight(0)")
    names["w1"] = n.add(f"{w1:g}", w1, src_r2, f"curve_weight({step_w}), low light")
    # K + N + 1 on bike, from the run (rung2_state.json), checked against T1
    run = ctx.runs()[("LOM", "rung2id")][("bike", 0)]
    p, st = rung2_state(run["dir"])
    ctx.inputs.add(p)
    if st["K"] != int(cfg["rung2_knots"]) or st["n_params"] != st["K"] + st["N"] + 1 or st["prior"] != "F":
        raise SystemExit(f"[training_step] bike's rung2_state.json: K {st['K']}, N {st['N']}, n_params "
                         f"{st['n_params']}, prior {st['prior']}")
    t1p = ctx.J("final_tables")["T1"]["LOM"]["rung2id"]["pooled"]["params"][ft.SCENES.index("bike")]
    ctx.cmp(key, "bike rung2id params vs T1", st["n_params"], t1p)
    if len(st["knots"]) != st["K"] + 1 or st["knot_spacing"] != "quadratic":
        raise SystemExit("[training_step] the knots are not K + 1 quadratic positions")
    src_st = rel(p)
    names["N_bike"] = n.add(str(st["N"]), st["N"], src_st, "N")
    names["P_bike"] = n.add(str(st["n_params"]), st["n_params"], src_st, "n_params")
    t2_words(ctx, n, names, "H3", "H3", fields=("Verdict", "Class"))

    W, H = widths["full"], 3.75
    fig, ax = diagram_axes(plt, W, H)
    # lane titles
    ax.text(0.05, 3.62, "3DGS (Luminance-GS's renderer, unchanged)", fontsize=rs.LABEL_PT, fontweight="bold",
            color=GRAY_EDGE, va="center")
    ax.text(0.3, 1.27, "OneCurve-GS's curve branch", fontsize=rs.LABEL_PT, fontweight="bold", color=ORANGE_EDGE,
            va="center")
    # the 3DGS lane
    y3, h3 = 2.72, 0.66
    diagram_box(ax, 0.05, y3, 1.0, h3, [r"photo $I_k$", "and its pose"], GRAY_EDGE, GRAY_FILL)
    diagram_box(ax, 1.3, y3, 1.45, h3, ["3D Gaussians", "geometry, SH color c,", "per-Gaussian k, b"], GRAY_EDGE,
                GRAY_FILL)
    diagram_box(ax, 3.0, y3, 0.95, h3, ["dual", "rasterizer"], GRAY_EDGE, GRAY_FILL, bold_first=False)
    diagram_box(ax, 4.2, 3.12, 1.15, 0.4, ["dark render", "color c·k + b"], GRAY_EDGE, GRAY_FILL)
    diagram_box(ax, 4.2, 2.6, 1.15, 0.4, ["enhanced render", "color c"], GRAY_EDGE, GRAY_FILL)
    diagram_box(ax, 5.55, 3.05, 0.9, 0.55, [r"× $2^{-s_k}$", "dark-branch", "variants only"], GRAY_EDGE, rs.WHITE,
                ls=(0, (3, 2)), bold_first=False)
    for a, b in (((1.05, y3 + h3 / 2), (1.3, y3 + h3 / 2)), ((2.75, y3 + h3 / 2), (3.0, y3 + h3 / 2)),
                 ((3.95, 3.18), (4.2, 3.32)), ((3.95, 2.92), (4.2, 2.8)), ((5.35, 3.32), (5.55, 3.32))):
        diagram_arrow(ax, a, b)
    # the losses
    diagram_box(ax, 5.55, 2.2, 0.9, 0.55, [r"$L_\mathrm{low}$", "dark render", r"vs $I_k$"], rs.INK, rs.WHITE)
    diagram_box(ax, 3.2, 1.62, 1.15, 0.55, [r"$L_\mathrm{spa}$", "local contrast", r"vs $I_k$'s"], rs.INK, rs.WHITE)
    diagram_box(ax, 4.55, 1.62, 1.15, 0.55, [rf"{w_enh} · $L_\mathrm{{enh}}$", "enhanced render", r"vs $P_k$"],
                rs.INK, rs.WHITE)
    diagram_arrow(ax, (6.0, 3.05), (6.0, 2.75))
    diagram_arrow(ax, (4.5, 2.6), (3.95, 2.17))
    diagram_arrow(ax, (4.95, 2.6), (5.05, 2.17))
    # the curve lane
    yc, hc = 0.42, 0.66
    diagram_box(ax, 0.05, yc, 1.3, hc, [r"histogram of $I_k$", "HE-CDF shifted", r"one bin: $T_k$"], ORANGE_EDGE,
                ORANGE_FILL, bold_first=False)
    diagram_box(ax, 1.6, yc, 1.75, hc, [rf"{w_curve} · $L_\mathrm{{curve}}$", rf"$w$·fit to $T_k$ + {cfg['rung2_smooth_lambda']}·smoothness",
                                        f"+ {names['prior_w']}·γ prior"], ORANGE_EDGE, ORANGE_FILL)
    diagram_box(ax, 3.8, yc, 1.1, hc, [f"θ: K = {cfg['rung2_knots']} (F)", r"$s_k$: one per view",
                                       "γ: one exponent"], ORANGE_EDGE, ORANGE_FILL, bold_first=False)
    diagram_box(ax, 5.1, yc, 1.35, hc, [r"pseudo-target", r"$P_k = F(\min(1,\,2^{s_k} I_k))$", "per channel"],
                ORANGE_EDGE, ORANGE_FILL)
    diagram_arrow(ax, (0.17, y3), (0.17, yc + hc), color=ORANGE_EDGE)
    diagram_arrow(ax, (1.35, yc + hc / 2), (1.6, yc + hc / 2), color=ORANGE_EDGE)
    diagram_arrow(ax, (3.35, yc + hc / 2), (3.8, yc + hc / 2), color=ORANGE_EDGE)
    diagram_arrow(ax, (4.9, yc + hc / 2), (5.1, yc + hc / 2), color=ORANGE_EDGE)
    ax.text(3.575, yc + hc / 2 + 0.04, "trains", ha="center", va="bottom", fontsize=rs.TICK_PT, color=ORANGE_EDGE)
    diagram_arrow(ax, (5.78, yc + hc), (5.4, 1.62), color=STOP_RED, ls=(0, (3, 2)))
    ax.text(5.5, 1.35, "stop-gradient", ha="right", va="center", fontsize=rs.TICK_PT, color=STOP_RED)
    # which loss trains what (finding 2), and the total
    tx, ty, dy = 0.3, 2.42, 0.17
    ax.text(tx, ty, rf"loss = $L_\mathrm{{low}}$ + {w_enh}·$L_\mathrm{{enh}}$ + $L_\mathrm{{spa}}$ + "
                    rf"{w_curve}·$L_\mathrm{{curve}}$", fontsize=rs.TICK_PT, va="center")
    for i, t in enumerate((r"$L_\mathrm{low}$ trains geometry, c, k, b",
                           r"$L_\mathrm{enh}$, $L_\mathrm{spa}$ train geometry, c",
                           r"$L_\mathrm{curve}$ alone trains θ, $s_k$, γ",
                           f"K + N + 1 = {st['n_params']} curve parameters on bike")):
        ax.text(tx, ty - (i + 1) * dy, t, fontsize=rs.TICK_PT, va="center")
    # legend
    ly = 0.16
    diagram_arrow(ax, (0.05, ly), (0.4, ly))
    ax.text(0.47, ly, "data", fontsize=rs.TICK_PT, va="center")
    diagram_arrow(ax, (0.95, ly), (1.3, ly), color=STOP_RED, ls=(0, (3, 2)))
    ax.text(1.37, ly, "no gradient", fontsize=rs.TICK_PT, va="center")
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((2.2, ly - 0.07), 0.3, 0.14, fc=rs.WHITE, ec=GRAY_EDGE, lw=0.9, ls=(0, (3, 2))))
    ax.text(2.57, ly, "some variants only", fontsize=rs.TICK_PT, va="center")
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names,
            "checks": {"code": {"loss_line": f"L_low + {w_enh}*L_enh + L_spa + {w_curve}*L_curve", **cfg,
                                "curve_weight": [w0, w1], "bike_rung2_state": st["n_params"]}}}


# ------------------------------------------------------------------ Fig. 10: curves_bike
DIVERGING = ("#257de0", "#9a9a9a", "#ec4647")  # readme_media.DIVERGING["light"] (the dataviz pair)


def fig_curves_bike(ctx, plt, widths):
    """The README's curves_bike in print style: bike, ±1 set, seed 0, every training view's curve at step 10k, colored
    by its applied gain u_k; official's per-view curves (a) against rung2id's one F slid by s_k (b). Counts computed
    (rung2_analyze.OFFICIAL_CURVE_PARAMS + 5 N; rung2_state.json) and checked against T1; the leak from R5a."""
    import matplotlib.colors as mcolors
    import rung2_analyze as ra
    key, n, names = "curves_bike", rs.Numbers(), {}
    g_p = RESULTS / "vexp" / "dataset" / "gains.json"
    ctx.inputs.add(g_p)
    gains = {r["view"]: r["u"] for r in json.loads(g_p.read_text(encoding="utf-8"))["rows"] if r["scene"] == "bike"}
    runs = {m: ctx.runs()[("±1", m)][("bike", 0)]["dir"] for m in ("official", "rung2id")}
    z = {}
    for m, d in runs.items():
        p = d / "diagnostics" / "curves_step10000.npz"
        ctx.inputs.add(p)
        zz = np.load(p)
        z[m] = {k: zz[k] for k in zz.files}
        if [str(v) for v in z[m]["view_names"]] != list(gains) and sorted(map(str, z[m]["view_names"])) != sorted(gains):
            raise SystemExit(f"[curves_bike] {m}: the npz views do not match gains.json")
    N = len(gains)
    steps = {int(z[m]["step"]) for m in z}
    if len(steps) != 1:
        raise SystemExit(f"[curves_bike] the two npz files are at different steps: {steps}")
    step = steps.pop()
    names["step"] = n.add(f"{step // 1000}k", step, "diagnostics/curves_step10000.npz", "step")
    names["xmax"] = n.add("0.35", 0.35, "Luminance-GS/examples/readme_media.py", "curves_figure: panel (b)'s x limit")
    st_p, st = rung2_state(runs["rung2id"])
    ctx.inputs.add(st_p)
    p_off = ra.OFFICIAL_CURVE_PARAMS + 5 * N
    t1 = ctx.J("final_tables")["T1"]["±1"]
    ib = ft.SCENES.index("bike")
    ctx.cmp(key, "official params vs T1 ±1 bike", p_off, t1["official"]["pooled"]["params"][ib])
    ctx.cmp(key, "rung2id params vs T1 ±1 bike", st["n_params"], t1["rung2id"]["pooled"]["params"][ib])
    names["p_off"] = n.add(f"{p_off:,}", p_off, "Luminance-GS/examples/rung2_analyze.py",
                           f"OFFICIAL_CURVE_PARAMS + 5 × {N} views")
    names["p_r2"] = n.add(str(st["n_params"]), st["n_params"], rel(st_p), "n_params")
    names["N"] = n.add(str(N), N, rel(g_p), "rows of bike")
    # what the panels show, measured on the same arrays
    u = np.array([gains[str(v)] for v in z["official"]["view_names"]])
    r_off = float(np.corrcoef(u, z["official"]["curve_adj"].mean(axis=1))[0, 1])
    if r_off <= 0:
        raise SystemExit("[curves_bike] the talking point says official's curves rise with the gain; r <= 0")
    names["r_off"] = n.add(f"{r_off:.2f}", r_off, rel(runs["official"] / "diagnostics" / "curves_step10000.npz"),
                           "corr(u_k, mean of curve_adj_k)")
    s_fin = dict(zip(st["view_names"], st["s_final"]))
    us = np.array([gains[v] for v in st["view_names"]])
    slope = float(np.polyfit(us, np.array([s_fin[v] for v in st["view_names"]]), 1)[0])
    names["s_slope"] = n.add(rs.f_num(slope, 2), slope, rel(st_p), "slope of s_final on u_k")
    # the leak (R5a): official, detach, rung2 from rung2/summary; rung2id from summary_rung2id
    leak = {}
    for rel_p, rows in (("rung2/summary/R5a_leak.csv", ("official", "detach", "rung2")),
                        ("rung2/summary_rung2id/R5a_leak.csv", ("rung2id",))):
        for r in ctx.csv(rel_p):
            if r["metric"] == "pseudo_leak_paired" and r["row"] in rows and r["scene"] in ("pooled", "bike"):
                v = np.array([float(r[f"seed{s}"]) for s in (0, 1, 2)])
                leak[(r["row"], r["scene"])] = v
                txt = f"{v.mean():.3f}" if r["scene"] == "pooled" else f"{v[0]:.3f}"
                names[f"leak_{r['row']}_{r['scene']}"] = n.add(
                    txt, float(v.mean() if r["scene"] == "pooled" else v[0]), f"Luminance-GS/results/{rel_p}",
                    f"{r['scene']}/{r['row']}/pseudo_leak_paired/" + ("mean of seeds 0–2" if r["scene"] == "pooled"
                                                                      else "seed0"))
    if len(leak) != 8:
        raise SystemExit(f"[curves_bike] leak rows found: {sorted(leak)}")
    r5 = ctx.J("rung2/summary")["R5a_leak_rung2_minus_detach"]["pooled"]
    ctx.cmp(key, "R5a pooled rung2 − detach", leak[("rung2", "pooled")].mean() - leak[("detach", "pooled")].mean(),
            r5["diff"])

    cmap = mcolors.LinearSegmentedColormap.from_list("div", DIVERGING)
    norm = mcolors.Normalize(-1, 1)
    fig, axes = plt.subplots(1, 2, figsize=(widths["full"], 2.75))
    x = np.arange(255) / 254.0
    panels = (("official", "a", "official: one curve per view", 1.0,
               "curve input: the view's color-basis\nchannel, min–max encoded", f"{names['p_off']} curve parameters"),
              ("rung2id", "b", r"rung2id: one F, $F(\min(1,\,2^{s_k}x))$", float(names["xmax"]),
               "curve input x: the RGB value",
               f"{names['p_r2']} curve parameters"))
    from matplotlib.lines import Line2D
    for ax, (m, letter, head, xmax, xlabel, note) in zip(axes, panels):
        vn = [str(v) for v in z[m]["view_names"]]
        for name, c in sorted(zip(vn, z[m]["curve_adj"]), key=lambda nc: abs(gains[nc[0]])):
            ax.plot(x, c, color=cmap(norm(gains[name])), lw=0.8)
        if m == "rung2id":
            ax.plot(x, z[m]["curve_global"], color=rs.INK, lw=1.8)
            ax.legend(handles=[Line2D([], [], color=rs.INK, lw=1.8, label="shared F")], loc="center right",
                      handlelength=1.6)
        ax.set_xlim(0, xmax)
        ax.set_ylim(0, 1.02)
        ax.set_xlabel(xlabel)
        ax.text(0.98, 0.04, note, transform=ax.transAxes, ha="right", va="bottom", fontsize=rs.TICK_PT,
                color=rs.INK2)
        rs.panel_letter(ax, letter, head)
        ax.grid(True, axis="both", color=rs.GRID, lw=0.4)
    axes[0].set_ylabel("curve output")
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=list(axes), fraction=0.03, pad=0.02)
    cb.set_label("applied gain $u_k$ (stops)")
    cb.outline.set_visible(False)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 11: vexp_examples
def fig_vexp_examples(ctx, plt, widths):
    """bike's training photos on LOM, ±1 and ±2: the six views build_vexp.save_preview picks (sorted by u_k, six evenly
    spaced), all at the preview's display gain. Checks: ±2's u_k = 2 × ±1's for every view; build_vexp.draw_gains
    reproduces each manifest; high/ and the test views are byte-identical to LOM's; the realized errors are under the
    verify tolerances (0.1 stops: verify_scene's default; 0.15: the log's ±2 re-verify)."""
    import inspect
    import build_vexp as bv
    key, n, names = "vexp_examples", rs.Numbers(), {}
    sets = {"±1": ("vexp", "LOM_vexp"), "±2": ("vexp2", "LOM_vexp2")}
    man, rows = {}, {}
    for s, (root, _) in sets.items():
        p = RESULTS / root / "dataset" / "gains.json"
        ctx.inputs.add(p)
        man[s] = json.loads(p.read_text(encoding="utf-8"))
        rows[s] = man[s]["rows"]
    # ±2's gains are exactly twice ±1's (the same draw), view by view, in every scene
    u1 = {(r["scene"], r["view"]): r["u"] for r in rows["±1"]}
    u2 = {(r["scene"], r["view"]): r["u"] for r in rows["±2"]}
    if u1.keys() != u2.keys() or max(abs(u2[k] - 2 * u1[k]) for k in u1) > 1e-12:
        raise SystemExit("[vexp_examples] ±2's u_k is not twice ±1's")
    for s in sets:
        m = man[s]["meta"]
        for sc in ft.SCENES:
            scene_rows = sorted((r for r in rows[s] if r["scene"] == sc), key=lambda r: r["train_index"])
            g = bv.draw_gains(sc, len(scene_rows), m["seed"], m["u_max"], m["sampling"])
            if max(abs(a - r["u"]) for a, r in zip(g, scene_rows)) > 1e-12:
                raise SystemExit(f"[vexp_examples] {s} {sc}: draw_gains does not reproduce the manifest")
    meta = man["±1"]["meta"]
    if {k: man["±2"]["meta"][k] for k in ("seed", "sampling", "jpeg")} != {k: meta[k] for k in
                                                                         ("seed", "sampling", "jpeg")}:
        raise SystemExit("[vexp_examples] the two sets were built with different settings")
    src1 = "Luminance-GS/results/vexp/dataset/gains.json"
    names["seed"] = n.add(str(meta["seed"]), meta["seed"], src1, "meta/seed")
    names["q"] = n.add(str(meta["jpeg"]["quality"]), meta["jpeg"]["quality"], src1, "meta/jpeg/quality")
    if meta["jpeg"]["subsampling"] != 0 or meta["sampling"] != "stratified":
        raise SystemExit("[vexp_examples] the caption says stratified sampling and no chroma subsampling")
    names["sub"] = n.add("4:4:4", 0, src1, "meta/jpeg/subsampling = 0")
    # realized errors |log2(mean out / mean in) − u_k| and the verify tolerances
    tol = {"±1": inspect.signature(bv.verify_scene).parameters["ratio_tol"].default,
           "±2": float(source_value(ctx, LOG, r"`--verify_only --ratio_tol (0\.\d+)`, which passed",
                                    "the ±2 re-verify tolerance"))}
    for s, (root, _) in sets.items():
        errs = [(abs(r["log2_ratio"] - r["u"]), r["scene"]) for r in rows[s]]
        e, sc = max(errs)
        if e >= tol[s]:
            raise SystemExit(f"[vexp_examples] {s}: realized error {e} not under {tol[s]}")
        src = f"Luminance-GS/results/{root}/dataset/gains.json"
        names[f"err_{s}"] = n.add(f"{e:.3f}", e, src, "max |log2_ratio − u| over all rows")
        names[f"err_{s}_scene"] = sc
        names[f"tol_{s}"] = n.add(f"{tol[s]:g}", tol[s], "Luminance-GS/examples/build_vexp.py" if s == "±1" else
                                  "docs/RESEARCH_LOG.md", "verify_scene(ratio_tol=…) default" if s == "±1" else
                                  "E7/E8/E9/V1 step 3, part 1: --verify_only --ratio_tol")
    names["gain"] = n.add(f"{bv.PREVIEW_DISPLAY_GAIN:g}", bv.PREVIEW_DISPLAY_GAIN,
                          "Luminance-GS/examples/build_vexp.py", "PREVIEW_DISPLAY_GAIN")
    # the six views: save_preview's rule on ±1 (the same order at ±2)
    bike = sorted((r for r in rows["±1"] if r["scene"] == "bike"), key=lambda r: r["u"])
    idx = np.unique(np.linspace(0, len(bike) - 1, min(6, len(bike))).round().astype(int))
    pick = [bike[i] for i in idx]
    data = REPO / "Luminance-GS" / "data"
    lom = data / "LOM_full" / "bike"
    # high/ and the test views are copied byte for byte
    tests = bv.test_view_names(lom)
    same = 0
    for s, (_, folder) in sets.items():
        d = data / folder / "bike"
        for f in sorted((lom / "high").iterdir()):
            if f.is_file() and rs.sha256_file(f) != rs.sha256_file(d / "high" / f.name):
                raise SystemExit(f"[vexp_examples] {folder}/bike/high/{f.name} differs from LOM's")
            same += f.is_file()
        for t in tests:
            if rs.sha256_file(lom / "low" / t) != rs.sha256_file(d / "low" / t):
                raise SystemExit(f"[vexp_examples] {folder}/bike/low/{t} (a test view) differs from LOM's")
            same += 1
    names["n_test"] = n.add(str(len(tests)), len(tests), "data/LOM_full/bike/transforms_test.json", "frames")
    names["n_same"] = n.add(str(same), same, "data/LOM_full, LOM_vexp, LOM_vexp2 (bike)",
                            "files in high/ and test views in low/, sha256 equal")

    def load(folder, view):
        p = data / folder / "bike" / "low" / view
        ctx.inputs.add(p)
        img = bv.read_rgb(p).astype(np.float64) * bv.PREVIEW_DISPLAY_GAIN
        return np.clip(img, 0, 255).astype(np.uint8)

    imgs = ctx.memo("vexp_imgs", lambda: {(f, r["view"]): load(f, r["view"]) for f in ("LOM_full", "LOM_vexp",
                                                                                        "LOM_vexp2")
                                          for r in pick})
    us = {}
    for r in pick:
        us[("±1", r["view"])] = u1[("bike", r["view"])]
        us[("±2", r["view"])] = u2[("bike", r["view"])]
        ctx.cmp(key, f"±1 u {r['view']}", us[("±1", r["view"])], r["u"])
    names["u_lo"] = n.add(rs.f_num(pick[0]["u"], 2, True), pick[0]["u"], src1, f"bike/{pick[0]['view']}/u")
    names["u_hi"] = n.add(rs.f_num(pick[-1]["u"], 2, True), pick[-1]["u"], src1, f"bike/{pick[-1]['view']}/u")
    names["n_views"] = n.add(str(len(bike)), len(bike), src1, "bike rows")

    h_img, w_img = imgs[("LOM_full", pick[0]["view"])].shape[:2]
    W, left, gap, head, lab, rgap = widths["full"], 0.62, 0.04, 0.2, 0.17, 0.04
    pw = (W - left - gap * (len(pick) - 1)) / len(pick)
    ph = pw * h_img / w_img
    H = head + 3 * (ph + lab) + 2 * rgap
    fig = fixed_figure(plt, (W, H))
    row_lab = [("LOM_full", "LOM", None), ("LOM_vexp", "±1 stop", "±1"), ("LOM_vexp2", "±2 stops", "±2")]
    for j, r in enumerate(pick):
        x0 = left + j * (pw + gap)
        fig.text((x0 + pw / 2) / W, (H - head / 2) / H, f"view {r['view'].split('.')[0]}", ha="center",
                 va="center", fontsize=rs.TICK_PT)
        for i, (folder, title, s) in enumerate(row_lab):
            top = H - head - i * (ph + lab + rgap)
            ax = fig.add_axes([x0 / W, (top - ph) / H, pw / W, ph / H])
            ax.imshow(imgs[(folder, r["view"])], interpolation="none")
            ax.set_axis_off()
            txt = "u = 0 (original)" if s is None else f"u = {rs.f_num(us[(s, r['view'])], 2, True)}"
            fig.text((x0 + pw / 2) / W, (top - ph - 0.02) / H, txt, ha="center", va="top", fontsize=rs.TICK_PT)
    for i, (_, title, _) in enumerate(row_lab):
        top = H - head - i * (ph + lab + rgap)
        fig.text(0.02 / W, (top - ph / 2) / H, title, ha="left", va="center", fontsize=rs.LABEL_PT)
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names,
            "checks": {"vexp": {"views": [r["view"] for r in pick], "u2_is_2u1": "pass", "draw_gains": "pass",
                                "unchanged_files": same, "tol": tol,
                                "max_err": {s: float(names[f"err_{s}"]) for s in sets}}}}


# ------------------------------------------------------------------ Fig. 12: roadmap
# One node per experiment, in time order. The question (at most 8 words) is the only typed text; dates come from the
# log's headings (first match of start, last match of end), runs from index.csv (the reproduction from its folder),
# chips from T2 (every reading on exactly one node).
ROADMAP = [
    # node, question, index IDs, log start, log end, T2 readings
    ("reproduction", "Reproduce the official LOM results", [], r"Reproduced the LOM", r"Reproduced the LOM", []),
    ("Rung 0", "What does the official curve learn?", ["Rung 0"], r"Rung 0, diagnostics", r"Rung 0, diagnostics", []),
    ("Rung 0.5", "Curve or color basis: what explains detach?", ["Rung 0.5"], r"^Rung 0\.5, untangling",
     r"^Rung 0\.5 results", ["old H3"]),
    ("M1", "Varying exposure: the bar for H2", ["M1"], r"^M1 plan", r"^M1 done", []),
    ("M2", "Exposure-aware dark branch; OneCurve-GS built", ["M2"], r"^M2 start", r"^M2 part C", []),
    ("M3", "Does one curve match (H1), win (H2)?", ["M3"], r"^M3 batch|M3 batch launched", r"^M3 results", ["H1", "H2"]),
    ("M3 5.3", "Head start: F initialized at the identity", ["M3 5.3"], r"^Head-start check", r"^Identity init confirmed",
     ["head start"]),
    ("M5", "Replication, ablations, overexposure (with A1)", ["M5", "A1"], r"^M5 decisions", r"^M5 E6",
     ["H1b", "H1-over", "H2b(a)", "H2b(b)", "H3"]),
    ("E5", "Apply the curve to luminance only?", ["E5"], r"^E5 plan", r"^E5 results", ["E5", "E5 adopt"]),
    ("M6", "Rung 3: two local zone curves", ["M6"], r"^M6 step 0", r"^M6 results", ["H4", "M6 4.2", "M6 4.3"]),
    ("A2", "Is Rung 3's loss a budget effect?", ["A2"], r"^M6 A2:", r"^M6 A2 result", []),
    ("M6b", "Why did the zone curves hurt?", ["M6b"], r"^M6b step 0", r"^M6b results", ["H4b", "H4c", "M6b 4.3",
                                                                                        "M6b 4.4"]),
    ("A3", "Oracle error budget of each curve class", ["A3"], r"^A3 predictions", r"^A3 results",
     ["A3 P1", "A3 P2", "A3 P3", "A3 P4", "A3 P5"]),
    ("E7", "A fixed half-blend of color modes", ["E7"], r"^E7/E8/V1 step 0", r"^E7 results", ["E7", "E7 hue", "E7 mech"]),
    ("E8", "Do the gaps survive 50k steps?", ["E8"], r"^E7/E8/V1 step 0", r"E8 tier 3", ["E8 R1", "E8 R1b", "R2-PH"]),
    ("E9", "Does H2's gain grow at ±2 stops?", ["E9"], r"^E7/E8/E9/V1 step 1", r"^E9 results", ["H2 ±2", "E9 I"]),
    ("A4", "2D-enhancer outputs through the shared curve", ["A4"], r"^A4/E10 step 0", r"^A4 results",
     ["A4 Q1", "A4 Q2a", "A4 Q2b", "A4 Q3"]),
    ("E10", "Enhancer targets trained into 3DGS", ["E10"], r"^A4/E10 step 0", r"^E10 results",
     ["E10 R0", "E10 R1", "E10 R1b", "E10 R2", "E10 R3"]),
    ("A4+", "LOM's other enhancers through A4", ["A4+"], r"^A4\+ step 1:", r"^A4\+ step 1 results",
     ["A4+ S1", "A4+ D"]),
]
ROADMAP_ARROWS = [("Rung 0", "Rung 0.5", 5), ("Rung 0.5", "M2", 13), ("M3 5.3", "M5", 5), ("M6", "M6b", 5),
                  ("M6", "A3", 13), ("A3", "A4", 20), ("A4", "E10", 5)]
MONTHS = {10: "Oct", 11: "Nov", 12: "Dec"}


def log_headings(ctx):
    ctx.inputs.add(LOG)
    out = []
    for line in LOG.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^### (\d{4})-(\d{2})-(\d{2})(?: to (\d{4})-(\d{2})-(\d{2}))?: (.*)$", line)
        if m:
            d0 = (int(m.group(2)), int(m.group(3)))
            d1 = (int(m.group(5)), int(m.group(6))) if m.group(4) else d0
            out.append((d0, d1, m.group(7)))
    return out


def date_span(d0, d1):
    if d0 == d1:
        return f"{MONTHS[d0[0]]} {d0[1]}"
    if d0[0] == d1[0]:
        return f"{MONTHS[d0[0]]} {d0[1]}–{d1[1]}"
    return f"{MONTHS[d0[0]]} {d0[1]}–{MONTHS[d1[0]]} {d1[1]}"


def text_width_in(s, size):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    return TextPath((0, 0), s, size=size, prop=FontProperties(family=rs.FONT)).get_extents().width / 72


def fig_roadmap(ctx, plt, widths):
    """Every experiment in time order: dates (log headings), question, runs (index.csv; the reproduction from its
    folder), and one chip per T2 reading (verdict printed; the border gives the class). Arrows: what led to what.
    Totals from index.csv and final_tables' index_totals."""
    import textwrap
    from matplotlib.lines import Line2D
    from matplotlib.patches import FancyBboxPatch
    key, n, names = "roadmap", rs.Numbers(), {}
    heads = log_headings(ctx)
    index = {r["ID"]: r for r in ctx.csv("final_tables/index.csv")}
    t2 = ctx.t2()
    used = [rid for node in ROADMAP for rid in node[5]]
    if sorted(used) != sorted(t2) or len(used) != len(set(used)):
        raise SystemExit(f"[roadmap] T2 readings not placed once each: missing {set(t2) - set(used)}, "
                         f"extra {set(used) - set(t2)}")
    in_nodes = [i for node in ROADMAP for i in node[2]]
    if sorted(in_nodes) != sorted(index):
        raise SystemExit(f"[roadmap] index rows not placed once each: {set(index) ^ set(in_nodes)}")
    rep = RESULTS / "reproduction"
    rep_runs = sorted(p.name for p in rep.glob("run*_val_step*.json"))
    ctx.inputs |= {rep / f for f in rep_runs}
    nodes = []
    for node, q, ids, s_re, e_re, chips in ROADMAP:
        if len(q.split()) > 8:
            raise SystemExit(f"[roadmap] {node}: question over 8 words")
        starts = [h for h in heads if re.search(s_re, h[2])]
        ends = [h for h in heads if re.search(e_re, h[2])]
        if not starts or not ends:
            raise SystemExit(f"[roadmap] {node}: no log heading for {s_re!r} or {e_re!r}")
        d0, d1 = starts[0][0], ends[-1][1]
        if d1 < d0:
            raise SystemExit(f"[roadmap] {node}: ends before it starts")
        runs = str(len(rep_runs)) if node == "reproduction" else index[ids[0]]["Runs"]
        nodes.append({"node": node, "q": q, "dates": date_span(d0, d1), "d0": d0, "runs": runs,
                      "chips": [(rid, t2[rid]["Verdict"], t2[rid]["Class"]) for rid in chips]})
    if [x["d0"] for x in nodes] != sorted(x["d0"] for x in nodes):
        raise SystemExit("[roadmap] the nodes are not in time order of their start dates")
    freeze = [h for h in heads if re.search(r"^Experiments frozen", h[2])]
    if len(freeze) != 1:
        raise SystemExit("[roadmap] the freeze heading")
    names["freeze"] = n.add(date_span(freeze[0][0], freeze[0][0]), None, "docs/RESEARCH_LOG.md",
                            "### heading 'Experiments frozen'")
    names["first"] = n.add(nodes[0]["dates"], None, "docs/RESEARCH_LOG.md", "reproduction heading")
    names["n_rep"] = n.add(str(len(rep_runs)), len(rep_runs), "Luminance-GS/results/reproduction/",
                           "run*_val_step*.json")
    tot = ctx.J("final_tables")["index_totals"]
    gpu = [float(re.match(r"[\d.]+", r["GPU-h"]).group(0)) for r in index.values() if r["GPU-h"] != "—"]
    slept = sum(int(x) for r in index.values() for x in re.findall(r"\+(\d+) slept", r["GPU-h"]))
    runs_sum = sum(int(r["Runs"]) for r in index.values() if r["Runs"] != "CPU")
    ctx.cmp(key, "index runs vs index_totals", runs_sum, tot["runs"])
    src_i = "Luminance-GS/results/final_tables/index.csv"
    names["runs"] = n.add(f"{runs_sum}", runs_sum, src_i, "sum of Runs")
    names["gpu"] = n.add(f"{sum(gpu):.1f}", sum(gpu), src_i, "sum of GPU-h (sleep-interrupted runs left out)")
    names["gpu_log"] = n.add(f"{tot['gpu_h_as_logged']:.1f}", tot["gpu_h_as_logged"],
                             "Luminance-GS/results/final_tables/numbers.json", "index_totals/gpu_h_as_logged")
    names["slept"] = n.add({1: "one", 2: "two", 3: "three"}.get(slept, str(slept)), slept, src_i,
                           "the '(+N slept)' notes")
    names["n_nodes"] = n.add(str(len(nodes)), len(nodes), "report_print_figures.ROADMAP", "nodes")
    names["n_chips"] = n.add(str(len(used)), len(used), "results/final_tables/T2.csv", "rows")
    cls = {ft.C: "-", ft.X: (0, (3, 1.6)), ft.P: (0, (1, 1.2))}
    names["cls_c"], names["cls_x"], names["cls_p"] = ft.C, ft.X, ft.P

    W = widths["full"]
    chip_pt, line_h, pad = 7.5, 0.142, 0.06
    x_date, x_id, x_q, x_runs, x_chip = 0.0, 1.0, 1.82, 3.6, 3.72
    q_w = x_runs - 0.3 - x_q
    chip_w_max = W - x_chip
    layout = []
    for nd in nodes:
        q_lines = textwrap.wrap(nd["q"], 27)
        if max(text_width_in(s, rs.TICK_PT) for s in q_lines) > q_w:
            raise SystemExit(f"[roadmap] {nd['node']}: question too wide")
        rows_c, cur, cx = [], [], 0.0
        for rid, verdict, c in nd["chips"]:
            t = f"{rid}: {verdict}"
            w = text_width_in(t, chip_pt) + 0.1
            if cur and cx + w > chip_w_max:
                rows_c.append(cur)
                cur, cx = [], 0.0
            cur.append((t, w, c))
            cx += w + 0.05
        if cur:
            rows_c.append(cur)
        nl = max(len(q_lines), len(rows_c), 1)
        layout.append((nd, q_lines, rows_c, nl * line_h + pad))
    head_h, foot_h = 0.3, 0.62
    H = head_h + sum(h for *_, h in layout) + foot_h
    if H > rs.MAX_HEIGHT_IN:
        raise SystemExit(f"[roadmap] {H:.2f} in tall")
    fig, ax = diagram_axes(plt, W, H)
    y = H - 0.05
    for x, t, ha in ((x_date, "dates (2026)", "left"), (x_id, "experiment", "left"), (x_q, "question", "left"),
                     (x_runs, "runs", "right"), (x_chip, "readings: the verdict of each", "left")):
        ax.text(x, y - 0.1, t, ha=ha, va="center", fontsize=rs.TICK_PT, fontweight="bold")
    y -= head_h
    ax.plot([0, W], [y + 0.04, y + 0.04], color=rs.INK, lw=0.6)
    ymid = {}
    for i, (nd, q_lines, rows_c, h) in enumerate(layout):
        yc = y - h / 2
        ymid[nd["node"]] = yc
        if i % 2 == 0:
            ax.add_patch(FancyBboxPatch((0, y - h), W, h, boxstyle="square,pad=0", fc=rs.SHADE, ec="none"))
        ax.text(x_date, yc, nd["dates"], ha="left", va="center", fontsize=rs.TICK_PT)
        ax.text(x_id, yc, nd["node"], ha="left", va="center", fontsize=rs.TICK_PT, fontweight="bold")
        ax.text(x_q, yc, "\n".join(q_lines), ha="left", va="center", fontsize=rs.TICK_PT, linespacing=1.15)
        ax.text(x_runs, yc, nd["runs"], ha="right", va="center", fontsize=rs.TICK_PT)
        cy = yc + (len(rows_c) - 1) * line_h / 2
        for row in rows_c:
            cx = x_chip
            for t, w, c in row:
                ax.add_patch(FancyBboxPatch((cx, cy - 0.055), w, 0.11, boxstyle="round,pad=0,rounding_size=0.03",
                                            fc=rs.WHITE, ec=rs.INK, lw=0.7, ls=cls[c]))
                ax.text(cx + w / 2, cy, t, ha="center", va="center", fontsize=chip_pt)
                cx += w + 0.05
            cy -= line_h
        y -= h
    ax.plot([0, W], [y, y], color=rs.INK, lw=0.6)
    # arrows: what led to what, in the gutter left of the experiment names
    for a, b, arm in ROADMAP_ARROWS:  # an elbow: left by arm points, down, then right into the experiment's name
        x1, gx = x_id - 0.03, x_id - 0.03 - arm / 72
        ax.plot([x1, gx, gx, x1 - 0.06], [ymid[a], ymid[a], ymid[b], ymid[b]], color=rs.INK2, lw=0.7,
                solid_joinstyle="miter")
        diagram_arrow(ax, (x1 - 0.07, ymid[b]), (x1, ymid[b]), color=rs.INK2, lw=0.7)
    # the freeze line and the legend
    y -= 0.08
    ax.plot([0, W], [y, y], color=STOP_RED, lw=1.0, ls=(0, (4, 2)))
    ax.text(0, y - 0.12, f"{names['freeze']}: experiments frozen (tag v2.0)",
            ha="left", va="center", fontsize=rs.TICK_PT, color=STOP_RED)
    ly = y - 0.36
    lx = 0.0
    for c, label in ((ft.C, "confirmatory"), (ft.X, "exploratory, pre-registered"), (ft.P, "post hoc")):
        w = 0.3
        ax.add_patch(FancyBboxPatch((lx, ly - 0.06), w, 0.12, boxstyle="round,pad=0,rounding_size=0.03",
                                    fc=rs.WHITE, ec=rs.INK, lw=0.7, ls=cls[c]))
        ax.text(lx + w + 0.06, ly, label, ha="left", va="center", fontsize=rs.TICK_PT)
        lx += w + 0.12 + text_width_in(label, rs.TICK_PT) + 0.2
    ax.add_line(Line2D([lx, lx + 0.3], [ly, ly], color=rs.INK2, lw=0.7))
    diagram_arrow(ax, (lx + 0.2, ly), (lx + 0.3, ly), color=rs.INK2, lw=0.7)
    ax.text(lx + 0.37, ly, "led to", ha="left", va="center", fontsize=rs.TICK_PT)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names,
            "checks": {"roadmap": {"nodes": len(nodes), "chips": len(used), "height_in": round(H, 3)}}}


# ------------------------------------------------------------------ batch C: the upstream method (section IV)
OFF_TINT = "#9db4d4"   # the official per-view curves in Figs. 4 and 5: a tint of official's blue, outside both sets
R0 = RESULTS / "rung0"


def r0_runs(ctx, variant="baseline"):
    """Rung 0's runs (rung0_analyze.load_run, unchanged), read once; every npz and json recorded as an input."""
    import rung0_analyze as r0

    def load():
        out = {}
        for sc in ft.SCENES:
            for s in ft.SEEDS:
                r = r0.load_run(sc, variant, s)
                ctx.inputs |= set((r["dir"] / "diagnostics").glob("curves_step*.npz"))
                ctx.inputs.add(r["dir"] / "stats" / "val_step9999.json")
                out[(sc, s)] = r
        return out
    return ctx.memo(f"r0_{variant}", load)


def r0_final(run):
    return run["curves"][max(run["curves"])]


def pc1(curves, brightness):
    """rung0_analyze's PCA (lines 384-396) plus the sign and scale of plan 5: the PC1 score oriented so that positive
    means the curve sits higher, as an RMS shift in 1/255; its share; Pearson r with the view's mean input level."""
    X = curves.astype(float)
    Xc = X - X.mean(0)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    sv = S ** 2
    score = U[:, 0] * S[0]
    if Vt[0].sum() < 0:
        score = -score
    rms = score / np.sqrt(X.shape[1]) * 255
    return {"score": rms, "share": float(sv[0] / sv.sum()), "r": float(np.corrcoef(score, brightness)[0, 1]),
            "abs_r": float(abs(np.corrcoef(U[:, 0] * S[0], brightness)[0, 1]))}


# ------------------------------------------------------------------ Fig. 3: method_overview
def fig_method_overview(ctx, plt, widths):
    """readme_media.method_diagram redrawn for print: the same two rows, numbers computed (official: the modules built
    on the CPU, checked against rung2_analyze.OFFICIAL_CURVE_PARAMS; both ranges from T1). One correction to the
    README version: official's pseudo-target is attached (repo_vs_paper.md #13), only OneCurve-GS's is detached."""
    import rung2_analyze as ra
    from utils import CrossAttention, CrossAttention_Curve
    key, n, names = "method_overview", rs.Numbers(), {}
    ctx.inputs.add(EXAMPLES / "utils.py")
    bias = sum(p.numel() for p in CrossAttention().parameters())
    shape = sum(p.numel() for p in CrossAttention_Curve().parameters())
    g = int(source_value(ctx, TRAINER, r"curve = torch\.linspace\(0, 1, (\d+)\)\.unsqueeze\(0\)\.cuda\(\)\s+# Luminance "
                                       r"Curve", "the official global curve"))
    ctx.cmp(key, "global + bias + shape = OFFICIAL_CURVE_PARAMS", g + bias + shape, ra.OFFICIAL_CURVE_PARAMS)
    K = int(source_value(ctx, TRAINER, r"^\s*rung2_knots: int = (\d+)", "Config.rung2_knots"))
    t1 = ctx.J("final_tables")["T1"]["LOM"]
    p_off, p_one = t1["official"]["pooled"]["params"], t1["rung2id"]["pooled"]["params"]
    src_t1 = "results/final_tables/numbers.json"
    names["off"] = n.add(f"{min(p_off):,}–{max(p_off):,}", p_off, src_t1, "T1/LOM/official/pooled/params (five scenes)")
    names["one"] = n.add(f"{min(p_one)}–{max(p_one)}", p_one, src_t1, "T1/LOM/rung2id/pooled/params (five scenes)")
    names["bias"] = n.add(f"{bias:,}", bias, "Luminance-GS/examples/utils.py", "CrossAttention, numel")
    names["shape"] = n.add(f"{shape:,}", shape, "Luminance-GS/examples/utils.py", "CrossAttention_Curve, numel")
    names["g"] = n.add(str(g), g, "Luminance-GS/examples/simple_trainer_ours.py", "the global curve's length")
    names["K"] = n.add(str(K), K, "Luminance-GS/examples/simple_trainer_ours.py", "Config.rung2_knots")
    blue, blue_fill = rs.MODEL_STYLE["official"]["color"], "#e8eef7"

    W, H = widths["full"], 2.72
    y1, y2 = 1.78, 0.45
    fig, ax = diagram_axes(plt, W, H)
    rows = [(y1, "Luminance-GS (official code)", blue, blue_fill,
             [([r"dark photo $I_k$", "and its pose"], False),
              (["two networks", f"bias {names['bias']}", f"shape {names['shape']}"], True),
              ([r"per-view curve $L_k$", f"{g} values on a", "learned color basis"], True)],
             f"{names['off']} curve parameters",
             "pseudo-target attached: the image loss also trains the networks, curve and basis"),
            (y2, "OneCurve-GS (ours)", ORANGE_EDGE, ORANGE_FILL,
             [([r"dark photo $I_k$", r"mean level $\to s_k$ init"], False),
              ([r"exposure $\times 2^{s_k}$", "one number per view"], True),
              (["shared curve F", f"monotone, K = {K},", "F(0) = 0"], True)],
             f"{names['one']} curve parameters (K + N + 1)",
             r"pseudo-target $\mathrm{F}(\min(1,\,2^{s_k} I_k))$, detached: only the curve loss trains F, $s_k$, γ")]
    xs, bw, bh = [0.05, 1.3, 2.75], 1.05, 0.66
    bws = [1.05, 1.2, 1.35]
    for y, title, edge, fill, boxes, pnote, gnote in rows:
        ax.text(0.05, y + bh + 0.14, title, fontsize=rs.LABEL_PT, fontweight="bold", color=edge, va="center")
        ax.text(5.35, y + bh + 0.14, pnote, fontsize=rs.TICK_PT, ha="right", va="center")
        x = 0.05
        ends = []
        for (lines, bold), w in zip(boxes, bws):
            diagram_box(ax, x, y, w, bh, lines, edge, fill, bold_first=bold)
            ends.append((x, x + w))
            x += w + 0.22
        diagram_box(ax, x, y, 0.95, bh, ["pseudo-target", r"$P_k$"], edge, fill)
        ends.append((x, x + 0.95))
        for (a0, a1), (b0, _) in zip(ends[:-1], ends[1:]):
            diagram_arrow(ax, (a1, y + bh / 2), (b0, y + bh / 2), color=edge)
        diagram_arrow(ax, (ends[-1][1], y + bh / 2), (5.55, y + bh / 2), color=edge)
        ax.text(0.05, y - 0.13, gnote, fontsize=rs.TICK_PT, va="center", color=rs.INK)
    diagram_box(ax, 5.55, y2, 0.9, y1 + bh - y2, ["3D Gaussians", "", "enhanced", "render", r"vs $P_k$",
                                                   r"($L_\mathrm{enh}$)", "", "dark render", r"vs $I_k$",
                                                   r"($L_\mathrm{low}$)"], GRAY_EDGE, GRAY_FILL)
    ax.text(5.55 + 0.45, y2 - 0.13, "the same for both", fontsize=rs.TICK_PT, ha="center", va="center", color=rs.INK2)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 4: official_curves
def fig_official_curves(ctx, plt, widths):
    """F01 in print style: official (runs named baseline), seed 0, step 10k, one panel per scene. Checked against
    rung0/summary's per-run CSVs (C2): the decreasing steps, the negative mass and the levels used."""
    key, n, names = "official_curves", rs.Numbers(), {}
    runs = r0_runs(ctx)
    mono = {(r["scene"], int(r["seed"])): r for r in ctx.csv("rung0/summary/monotonicity_per_run_step.csv")
            if r["variant"] == "baseline" and r["step"] == "10000"}
    cover = {(r["scene"], int(r["seed"])): r for r in ctx.csv("rung0/summary/bin_coverage.csv")
             if r["variant"] == "baseline"}
    import rung0_analyze as r0
    step = {int(r0_final(r)["step"]) for r in runs.values()}
    if step != {10000}:
        raise SystemExit(f"[official_curves] final steps {step}")
    names["step"] = n.add(steps_k(step.pop()), 10000, "rung0/<scene>_baseline_seed<s>/diagnostics/curves_step10000.npz",
                          "step")
    L = {r0_final(r)["curve_adj"].shape[1] for r in runs.values()}
    names["levels"] = n.add(str(L.pop()), 255, "curves_step10000.npz", "curve_adj's length")
    for (sc, s), r in runs.items():
        c = r0_final(r)
        m = [r0.monotonicity(c["curve_adj"][i]) for i in range(len(c["view_names"]))]
        ctx.cmp(key, f"{sc} seed {s} n_dec_max", max(a for a, _ in m), float(mono[(sc, s)]["n_dec_max"]))
        ctx.cmp(key, f"{sc} seed {s} neg_mass_max", max(b for _, b in m), float(mono[(sc, s)]["neg_mass_max"]))
        ctx.cmp(key, f"{sc} seed {s} bins_hit", float((c["bin_hist"] > 0).mean()),
                float(cover[(sc, s)]["bins_hit_frac_mean"]))
    src_m, src_c = "results/rung0/summary/monotonicity_per_run_step.csv", "results/rung0/summary/bin_coverage.csv"
    neg = {k: float(v["neg_mass_max"]) for k, v in mono.items()}
    worst = max(neg, key=neg.get)
    if worst[0] != "shrub":
        raise SystemExit(f"[official_curves] the caption names shrub as the exception; the worst run is {worst}")
    names["neg"] = n.add(f"{neg[worst] * 255:.0f}/255", neg[worst] * 255, src_m,
                         f"{worst[0]} seed {worst[1]}, step 10000, neg_mass_max × 255")
    nd = {k: int(float(v["n_dec_max"])) for k, v in mono.items()}
    names["n_dec_shrub"] = n.add(str(max(v for k, v in nd.items() if k[0] == "shrub")), None, src_m,
                                 "shrub, max n_dec_max over seeds")
    other = {k: v for k, v in nd.items() if k[0] != "shrub" and v > 0}
    names["other"] = n.add(", ".join(f"{k[0]} seed {k[1]}" for k in sorted(other)), None, src_m,
                           "the other runs with any decreasing step")
    names["other_n"] = n.add(", ".join(str(v) for _, v in sorted(other.items())), None, src_m,
                             "n_dec_max of the other runs with any decreasing step")
    names["other_mass"] = n.add(", ".join(f"{neg[k] * 255:.2f}/255" for k in sorted(other)), None, src_m,
                                "neg_mass_max × 255 of those runs")
    glob = [r0.monotonicity(r0_final(runs[(sc, 0)])["curve_global"])[0] for sc in ft.SCENES]
    if min(glob) == 0:
        raise SystemExit("[official_curves] the limits say every global curve has decreasing steps; one has none")
    hits = [float(v["bins_hit_frac_mean"]) for v in cover.values()]
    names["used"] = n.add(f"{min(hits) * 100:.0f}–{max(hits) * 100:.0f}%", hits, src_c,
                          "bins_hit_frac_mean, min-max over 15 runs")

    fig, axes = plt.subplots(2, 3, figsize=(widths["full"], 4.3), sharex=True, sharey=True)
    x = np.arange(255) / 254.0
    st_g, st_c, st_p = rs.nonmodel_style(0, "global curve"), rs.nonmodel_style(1, "HE-CDF target"), \
        rs.nonmodel_style(2, "shape-prior curve")
    for ax, sc, letter in zip(axes.flat, ft.SCENES, "abcde"):
        c = r0_final(runs[(sc, 0)])
        top = max(np.nonzero(h)[0].max() for h in c["bin_hist"]) / 254.0
        ax.axvspan(0, top, color=rs.BAND, lw=0, zorder=0)
        for y in c["curve_adj"]:
            ax.plot(x, y, color=OFF_TINT, lw=0.5, zorder=1)
        ax.plot(x, x, color=rs.NEUTRAL, lw=0.75, ls=":", zorder=1)
        ax.plot(x, c["cdf_target"].mean(0), color=st_c["color"], ls=st_c["linestyle"], lw=1.1, zorder=2)
        ax.plot(x, c["pesdo_curve"].mean(0), color=st_p["color"], ls=st_p["linestyle"], lw=1.1, zorder=2)
        ax.plot(x, c["curve_global"], color=st_g["color"], lw=1.3, zorder=3)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.02)
        ax.grid(True, axis="both", color=rs.GRID, lw=0.4)
        rs.panel_letter(ax, letter, sc)
    for ax in axes[1, :2]:
        ax.set_xlabel("input level (0–1)")
    axes[0, 2].tick_params(labelbottom=True)
    axes[0, 2].set_xlabel("input level (0–1)")
    for ax in axes[:, 0]:
        ax.set_ylabel("curve output")
    leg = axes[1, 2]
    leg.set_axis_off()
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    hs = [Line2D([], [], color=OFF_TINT, lw=0.8, label="per-view curves"),
          Line2D([], [], color=st_g["color"], lw=1.3, label="global curve"),
          Line2D([], [], color=st_c["color"], ls=st_c["linestyle"], lw=1.1, label="HE-CDF target\n(view mean)"),
          Line2D([], [], color=st_p["color"], ls=st_p["linestyle"], lw=1.1, label="shape-prior curve\n(view mean)"),
          Line2D([], [], color=rs.NEUTRAL, ls=":", lw=0.75, label="identity"),
          Patch(color=rs.BAND, label="levels the pixels use")]
    leg.legend(handles=hs, loc="center left", frameon=False, handlelength=2.2)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 5: pc1_brightness
def fig_pc1_brightness(ctx, plt, widths):
    """(a) sofa's per-view curves over the levels used, colored by the view's mean input level; (b)-(f) each scene's
    PC1 score against the view's mean input level (official, seed 0, step 10k). Every run's share and |r| equal
    rung0/summary/pca_per_run.csv (C2); the plan's stop check: shares 99.2-99.8%, |r| 0.97-1.00, all r > 0."""
    import matplotlib.colors as mcolors
    key, n, names = "pc1_brightness", rs.Numbers(), {}
    runs = r0_runs(ctx)
    pca = {(r["scene"], int(r["seed"])): r for r in ctx.csv("rung0/summary/pca_per_run.csv")
           if r["variant"] == "baseline"}
    res = {}
    for (sc, s), r in runs.items():
        c = r0_final(r)
        res[(sc, s)] = p = pc1(c["curve_adj"], c["mean_brightness"])
        ctx.cmp(key, f"{sc} seed {s} pc1_frac", p["share"], float(pca[(sc, s)]["pc1_frac"]))
        ctx.cmp(key, f"{sc} seed {s} |r|", p["abs_r"], float(pca[(sc, s)]["abs_r_pc1_brightness"]))
    shares = [p["share"] for p in res.values()]
    rr = [p["r"] for p in res.values()]
    if not (0.992 <= min(shares) and max(shares) <= 0.998 and min(rr) >= 0.97):
        raise SystemExit(f"[pc1_brightness] stop check (plan 5): shares {min(shares):.4f}-{max(shares):.4f}, "
                         f"r {min(rr):.3f}-{max(rr):.3f}")
    src = "results/rung0/summary/pca_per_run.csv"
    names["share"] = n.add(f"{min(shares) * 100:.1f}–{max(shares) * 100:.1f}%", shares, src,
                           "pc1_frac, baseline, 15 runs")
    names["r"] = n.add(f"{min(rr):+.2f} to {max(rr):+.2f}".replace("-", "−"), rr, src,
                       "abs_r_pc1_brightness, signed from the npz, 15 runs")
    sofa = r0_final(runs[("sofa", 0)])
    names["step"] = n.add(steps_k(int(sofa["step"])), int(sofa["step"]), "curves_step10000.npz", "step")
    names["levels"] = n.add(str(sofa["curve_adj"].shape[1]), sofa["curve_adj"].shape[1], "curves_step10000.npz",
                            "curve_adj's length")
    names["n_sofa"] = n.add(str(len(sofa["view_names"])), len(sofa["view_names"]), "rung0/sofa_baseline_seed0",
                            "views in the npz")
    span = {sc: float(np.ptp(res[(sc, 0)]["score"])) for sc in ft.SCENES}
    names["span"] = n.add(f"{min(span.values()):.0f}–{max(span.values()):.0f}", list(span.values()),
                          "rung0/<scene>_baseline_seed0/diagnostics/curves_step10000.npz",
                          "range of the PC1 score (RMS shift, 1/255) over views, seed 0")

    fig, axes = plt.subplots(2, 3, figsize=(widths["full"], 4.25))
    ax = axes[0, 0]
    top = max(np.nonzero(h)[0].max() for h in sofa["bin_hist"])
    x = np.arange(255) / 254.0
    b = sofa["mean_brightness"]
    cmap = mcolors.LinearSegmentedColormap.from_list("seq", ["#c6dbef", "#08306b"])
    norm = mcolors.Normalize(b.min(), b.max())
    for i in np.argsort(b):
        ax.plot(x[:top + 1], sofa["curve_adj"][i][:top + 1], color=cmap(norm(b[i])), lw=0.7)
    ax.set_xlim(0, top / 254.0)
    ax.set_xlabel("input level (levels used)")
    ax.set_ylabel("curve output")
    ax.grid(True, axis="both", color=rs.GRID, lw=0.4)
    rs.panel_letter(ax, "a", "sofa")
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cax = ax.inset_axes([0.42, 0.13, 0.53, 0.06])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([round(b.min() + 0.002, 3), round(b.max() - 0.002, 3)])
    cb.ax.tick_params(labelsize=rs.TICK_PT, length=2)
    cax.set_title("view's mean input level", fontsize=rs.TICK_PT, pad=2)
    cb.outline.set_visible(False)
    st = rs.nonmodel_style(0, "PC1 score")
    for ax, sc, letter in zip(axes.flat[1:], ft.SCENES, "bcdef"):
        c = r0_final(runs[(sc, 0)])
        p = res[(sc, 0)]
        ax.plot(c["mean_brightness"], p["score"], **dots(st, 0.8))
        ax.text(0.04, 0.95, f"PC1 {p['share'] * 100:.1f}%\nr = {rs.f_num(p['r'], 2, True)}", transform=ax.transAxes,
                ha="left", va="top", fontsize=rs.TICK_PT)
        ax.set_xlabel("view's mean input level")
        ax.grid(True, axis="both", color=rs.GRID, lw=0.4)
        rs.panel_letter(ax, letter, sc)
    axes[0, 1].set_ylabel("PC1 score (1/255)")
    axes[1, 0].set_ylabel("PC1 score (1/255)")
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 6: rung05_effects
R05_PARTS = [("basis", "freeze basis"), ("curve", "detach curve"), ("interaction", "interaction")]


def r05_effects(ctx, key):
    """Rung 0.5's factorial effects recomputed from the per-run CSV with rung05_analyze.effects (unchanged) and
    compared with factorial_effects.csv and detach_gain_shares.csv (C2/C11 in the callers)."""
    import rung05_analyze as r5
    per_run = ctx.csv("rung0/summary_rung05/val_metrics_per_run.csv")
    fe = {(r["scene"], r["metric"]): r for r in ctx.csv("rung0/summary_rung05/factorial_effects.csv")}
    sh = {(r["scene"], r["metric"]): r for r in ctx.csv("rung0/summary_rung05/detach_gain_shares.csv")}
    groups = ft.SCENES + ["pooled"]
    out = {}
    for g in groups:
        for m in {mm for (_, mm) in fe}:
            scenes = ft.SCENES if g == "pooled" else [g]
            vals = {c: [float(np.mean([float(r[m]) for r in per_run if r["scene"] in scenes and r["cell"] == c
                                       and int(r["seed"]) == s])) for s in ft.SEEDS] for c in r5.CELLS}
            eff, noise = r5.effects(vals)
            out[(g, m)] = {"eff": eff, "noise": noise, "vals": vals}
    return out, fe, sh


def fig_rung05_effects(ctx, plt, widths):
    """F02 body version: the factorial effects of freezing the color basis, detaching the curve and their
    interaction on bm PSNR (a) and hue error (b), per scene and pooled: bar = mean over seeds, whisker = sd, band =
    ±2× the pooled per-run seed noise. Recomputed with rung05_analyze.effects and checked against
    factorial_effects.csv (C2)."""
    key, n, names = "rung05_effects", rs.Numbers(), {}
    eff, fe, sh = r05_effects(ctx, key)
    groups = ft.SCENES + ["pooled"]
    mets = [("psnr_gtmean", "effect on bm PSNR (dB)"), ("hue_err_sat_deg", "effect on hue error (°)")]
    for g in groups:
        for m in ("psnr_gtmean", "hue_err_sat_deg", "lpips"):
            e, row = eff[(g, m)], fe[(g, m)]
            ctx.cmp(key, f"{g} {m} noise", e["noise"], float(row["noise"]))
            for k, _ in R05_PARTS + [("detach_total", "")]:
                ctx.cmp(key, f"{g} {m} {k} mean", e["eff"][k].mean(), float(row[f"{k}_mean"]))
                ctx.cmp(key, f"{g} {m} {k} sd", e["eff"][k].std(ddof=1), float(row[f"{k}_std"]))
    src_f, src_s = "results/rung0/summary_rung05/factorial_effects.csv", \
        "results/rung0/summary_rung05/detach_gain_shares.csv"
    # the curve share on bm PSNR where the detach gain is real; the basis share pooled (both orders)
    real = [g for g in ft.SCENES if sh[(g, "psnr_gtmean")]["detach_gain_real"] == "True"]
    cs = {g: float(sh[(g, "psnr_gtmean")]["share_curve_first"]) for g in real}
    names["real"] = ", ".join(real)
    names["full"] = n.add("100%", 1.0, "definition", "a share equal to the whole detach gain")
    names["curve_share"] = n.add(f"{min(cs.values()) * 100:.0f}–{max(cs.values()) * 100:.0f}%", list(cs.values()),
                                 src_s, "share_curve_first, psnr_gtmean, scenes with a real gain")
    p = sh[("pooled", "psnr_gtmean")]
    for k, nm in (("share_curve_first", "curve_share_pooled"), ("share_freeze_first", "basis_first"),
                  ("share_freeze_last", "basis_last")):
        names[nm] = n.add(f"{float(p[k]) * 100:.0f}%", float(p[k]), src_s, f"pooled/psnr_gtmean/{k}")
    names["gain_pooled"] = n.add(rs.f_num(float(p["detach_total"]), 2, True), float(p["detach_total"]), src_s,
                                 "pooled/psnr_gtmean/detach_total")
    for g in ("bike", "pooled"):
        r = fe[(g, "psnr_gtmean")]
        names[f"curve_{g}"] = n.add(rs.f_num(float(r["curve_mean"]), 2, True), float(r["curve_mean"]), src_f,
                                    f"{g}/psnr_gtmean/curve_mean")
        names[f"curve_{g}_x"] = n.add(rs.f_mult(float(r["curve_x_noise"])), float(r["curve_x_noise"]), src_f,
                                      f"{g}/psnr_gtmean/curve_x_noise")
    r = fe[("buu", "lpips")]
    names["buu_lpips"] = n.add(rs.f_num(float(r["curve_mean"]), 3, True), float(r["curve_mean"]), src_f,
                               "buu/lpips/curve_mean")
    names["buu_lpips_x"] = n.add(rs.f_mult(float(r["curve_x_noise"])), float(r["curve_x_noise"]), src_f,
                                 "buu/lpips/curve_x_noise")
    r = fe[("bike", "hue_err_sat_deg")]
    names["bike_hue"] = n.add(rs.f_num(float(r["detach_total_mean"]), 1, True) + "°", float(r["detach_total_mean"]),
                              src_f, "bike/hue_err_sat_deg/detach_total_mean")
    names["bike_hue_curve"] = n.add(rs.f_num(float(r["curve_mean"]), 1, True) + "°", float(r["curve_mean"]), src_f,
                                    "bike/hue_err_sat_deg/curve_mean")

    fig, axes = plt.subplots(1, 2, figsize=(widths["full"], 2.75))
    from matplotlib.patches import Patch
    styles = [rs.nonmodel_style(i, lab) for i, (_, lab) in enumerate(R05_PARTS)]
    for ax, (m, ylab), letter in zip(axes, mets, "ab"):
        for j, g in enumerate(groups):
            e = eff[(g, m)]
            ax.add_patch(plt.Rectangle((j - 0.42, -2 * e["noise"]), 0.84, 4 * e["noise"], color=rs.BAND, lw=0,
                                       zorder=1))
            for q, ((k, _), st) in enumerate(zip(R05_PARTS, styles)):
                v = e["eff"][k]
                ax.bar(j + (q - 1) * 0.26, v.mean(), width=0.23, color=st["color"], zorder=3,
                       yerr=v.std(ddof=1), error_kw={"elinewidth": 0.7, "ecolor": rs.INK2, "capsize": 1.5})
        ax.axhline(0, color=rs.NEUTRAL, lw=0.75, zorder=2)
        ax.set_xticks(range(len(groups)), groups)
        ax.set_ylabel(ylab)
        rs.panel_letter(ax, letter)
    hs = [Patch(color=st["color"], label=lab) for st, (_, lab) in zip(styles, R05_PARTS)] + \
        [Patch(color=rs.BAND, label="±2× seed noise")]
    fig.legend(handles=hs, loc="outside upper center", ncols=4, handlelength=1.2)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 7: hue_flip
R05_CELLS = [("baseline", "official", "learned", "attached"), ("frozenbasis", "frozenbasis", "frozen", "attached"),
             ("detachcurve", "detachcurve", "learned", "detached"), ("detach", "detach", "frozen", "detached")]


def fig_hue_flip(ctx, plt, widths):
    """Rung 0.5's fixed example: bike, training view 29 (diagnostics.RESCORE_EXAMPLES; the middle training view, Rung
    0's rule), seed 0, one row per cell: input (×4 for display) | pseudo-target | enhanced render | GT, cut from each
    run's rescore strip. The input and GT columns must be byte-identical across the four strips."""
    import imageio.v2 as iio
    import build_vexp as bv
    import diagnostics as dg
    key, n, names = "hue_flip", rs.Numbers(), {}
    view = dg.RESCORE_EXAMPLES["bike"]
    c0 = r0_final(r0_runs(ctx)[("bike", 0)])
    vn = [str(v) for v in c0["view_names"]]
    mid = vn[len(vn) // 2]
    if Path(mid).stem != view:
        raise SystemExit(f"[hue_flip] RESCORE_EXAMPLES['bike'] = {view}, but the middle training view is {mid}")
    names["view"] = n.add(view, None, "Luminance-GS/examples/diagnostics.py", "RESCORE_EXAMPLES['bike']")
    names["idx"] = n.add(str(len(vn) // 2 + 1), len(vn) // 2 + 1, "rung0/bike_baseline_seed0 npz view_names",
                         "position of the view, counted from 1")
    names["N"] = n.add(str(len(vn)), len(vn), "rung0/bike_baseline_seed0 npz view_names", "training views")
    names["gain"] = n.add(f"{bv.PREVIEW_DISPLAY_GAIN:g}", bv.PREVIEW_DISPLAY_GAIN, "Luminance-GS/examples/build_vexp.py",
                          "PREVIEW_DISPLAY_GAIN")
    strips, rows = {}, {}
    for cell, *_ in R05_CELLS:
        d = R0 / f"bike_{cell}_seed0" / "rescore"
        p = d / f"example_{view}_in_pseudo_render_gt.png"
        ctx.inputs |= {p, d / "pseudo_targets.csv"}
        strips[cell] = ctx.memo(f"strip_{cell}", lambda p=p: iio.imread(p))
        rows[cell] = next(r for r in ctx.csv(f"rung0/bike_{cell}_seed0/rescore/pseudo_targets.csv")
                          if Path(r["view"]).stem == view)
    h, w4 = strips["baseline"].shape[:2]
    w = w4 // 4
    for cell in strips:
        for j in (0, 3):
            if not np.array_equal(strips[cell][:, j * w:(j + 1) * w], strips["baseline"][:, j * w:(j + 1) * w]):
                raise SystemExit(f"[hue_flip] {cell}: column {j} differs from baseline's (not the same view?)")
    src = "results/rung0/bike_<cell>_seed0/rescore/pseudo_targets.csv"
    for cell, *_ in R05_CELLS:
        r = rows[cell]
        for k, nd, nm in (("pseudo_psnr_gtmean", 2, "p"), ("render_psnr_gtmean", 2, "r"),
                          ("pseudo_hue_err_sat_deg", 1, "ph")):
            names[f"{nm}_{cell}"] = n.add(f"{float(r[k]):.{nd}f}", float(r[k]), src.replace("<cell>", cell),
                                          f"view {view}/{k}")

    W, left, gap, head, lab, rgap = widths["full"], 0.95, 0.04, 0.2, 0.17, 0.05
    pw = (W - left - 3 * gap) / 4
    ph = pw * h / w
    H = head + 4 * (ph + lab) + 3 * rgap
    fig = fixed_figure(plt, (W, H))
    heads = [f"input (×{names['gain']} for display)", "pseudo-target", "enhanced render", "ground truth"]
    for j, t in enumerate(heads):
        fig.text((left + j * (pw + gap) + pw / 2) / W, (H - head / 2) / H, t, ha="center", va="center",
                 fontsize=rs.TICK_PT)
    for i, (cell, label, basis, curve) in enumerate(R05_CELLS):
        top = H - head - i * (ph + lab + rgap)
        for j in range(4):
            img = strips[cell][:, j * w:(j + 1) * w]
            if j == 0:
                img = np.clip(img.astype(np.float64) * bv.PREVIEW_DISPLAY_GAIN, 0, 255).astype(np.uint8)
            x0 = left + j * (pw + gap)
            ax = fig.add_axes([x0 / W, (top - ph) / H, pw / W, ph / H])
            ax.imshow(img, interpolation="none")
            ax.set_axis_off()
            txt = {1: f"bm PSNR {names['p_' + cell]} · hue {names['ph_' + cell]}°",
                   2: f"bm PSNR {names['r_' + cell]}"}.get(j)
            if txt:
                fig.text((x0 + pw / 2) / W, (top - ph - 0.02) / H, txt, ha="center", va="top", fontsize=rs.TICK_PT)
        fig.text(0.02 / W, (top - ph / 2) / H, f"{label}\nbasis {basis}\ncurve {curve}", ha="left", va="center",
                 fontsize=rs.TICK_PT, linespacing=1.3)
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names,
            "checks": {"hue_flip": {"view": view, "middle_view": mid, "input_gt_identical": "pass"}}}


# ------------------------------------------------------------------ Fig. 8: m1_varying
def fig_m1_varying(ctx, plt, widths):
    """M1's figure in print style: official and detach per scene and pooled, LOM hollow and ±1 filled; (a) bm PSNR,
    (b) raw PSNR, (c) LPIPS; mean ± sd over seeds 0-2. Data: the T1 runs; checked against vexp/summary's
    T1_val_varying.csv (±1) and T2_cost_varying_minus_lom.csv (LOM) (C2)."""
    key, n, names = "m1_varying", rs.Numbers(), {}
    groups = ft.SCENES + ["pooled"]
    mets = [("psnr_gtmean", "bm PSNR (dB)", 2), ("psnr", "raw PSNR (dB)", 2), ("lpips", "LPIPS", 4)]
    vt1 = {(r["scene"], r["variant"]): r for r in ctx.csv("vexp/summary/T1_val_varying.csv")}
    cost = {(r["scene"], r["variant"], r["metric"]): r for r in ctx.csv("vexp/summary/T2_cost_varying_minus_lom.csv")}
    ps = {}
    for s in ("LOM", "±1"):
        for m in ("official", "detach"):
            for g in groups:
                for k, *_ in mets:
                    x = per_seed(ctx, s, m, k, g)
                    ps[(s, m, g, k)] = x
                    if s == "±1":
                        ctx.cmp(key, f"±1 {m} {g} {k} mean", x.mean(), float(vt1[(g, m)][f"{k}_mean"]))
                        ctx.cmp(key, f"±1 {m} {g} {k} sd", x.std(ddof=1), float(vt1[(g, m)][f"{k}_sd"]))
                    else:
                        ctx.cmp(key, f"LOM {m} {g} {k} mean", x.mean(), float(cost[(g, m, k)]["lom_mean"]))
    src_c = "results/vexp/summary/T2_cost_varying_minus_lom.csv"
    for m in ("official", "detach"):
        r = cost[("pooled", m, "psnr_gtmean")]
        d = ps[("±1", m, "pooled", "psnr_gtmean")] - ps[("LOM", m, "pooled", "psnr_gtmean")]
        ctx.cmp(key, f"{m} pooled cost", d.mean(), float(r["diff"]))
        names[f"cost_{m}"] = n.add(rs.f_num(float(r["diff"]), 2, True), float(r["diff"]), src_c,
                                   f"pooled/{m}/psnr_gtmean/diff")
        names[f"cost_{m}_x"] = n.add(rs.f_mult(float(r["x_noise"])), float(r["x_noise"]), src_c,
                                     f"pooled/{m}/psnr_gtmean/x_noise")
        for s in ("LOM", "±1"):
            v = ps[(s, m, "pooled", "psnr_gtmean")].mean()
            names[f"{m}_{s}"] = n.add(f"{v:.2f}", v, "results/final_tables/numbers.json",
                                      f"T1/{s}/{m}/pooled/psnr_gtmean/mean")
        rb = cost[("bike", m, "psnr_gtmean")]
        names[f"bike_{m}"] = n.add(rs.f_num(float(rb["diff"]), 2, True), float(rb["diff"]), src_c,
                                   f"bike/{m}/psnr_gtmean/diff")
        names[f"bike_{m}_x"] = n.add(rs.f_mult(float(rb["x_noise"])), float(rb["x_noise"]), src_c,
                                     f"bike/{m}/psnr_gtmean/x_noise")

    fig, axes = plt.subplots(1, 3, figsize=(widths["full"], 2.6))
    x = np.arange(len(groups))
    off = {("official", "LOM"): -0.27, ("official", "±1"): -0.09, ("detach", "LOM"): 0.09, ("detach", "±1"): 0.27}
    for ax, (k, ylab, _), letter in zip(axes, mets, "abc"):
        for m in ("official", "detach"):
            st = rs.model_style(m)
            for s in ("LOM", "±1"):
                mu = np.array([ps[(s, m, g, k)].mean() for g in groups])
                sd = np.array([ps[(s, m, g, k)].std(ddof=1) for g in groups])
                ax.errorbar(x + off[(m, s)], mu, yerr=sd, fmt="none", ecolor=st["color"], elinewidth=0.7,
                            capsize=1.5, capthick=0.7, zorder=2)
                ax.plot(x + off[(m, s)], mu, **dots(hollow(st) if s == "LOM" else st), zorder=3)
            for i, g in enumerate(groups):
                ax.plot([x[i] + off[(m, "LOM")], x[i] + off[(m, "±1")]],
                        [ps[("LOM", m, g, k)].mean(), ps[("±1", m, g, k)].mean()], color=st["color"], lw=0.7,
                        zorder=1)
        ax.set_xlim(-0.5, len(groups) - 0.5)
        ax.set_xticks(x, groups, rotation=0)
        ax.tick_params(axis="x", labelsize=rs.TICK_PT)
        for t in ax.get_xticklabels():
            t.set_rotation(35)
            t.set_ha("right")
        ax.set_ylabel(ylab)
        rs.panel_letter(ax, letter)
    hs = [legend_handle(rs.model_style(m), rs.legend_name(m)) for m in ("official", "detach")]
    hs += [legend_handle({"color": rs.NEUTRAL, "marker": "o", "markersize": 4.5, "markeredgecolor": rs.NEUTRAL,
                          "markerfacecolor": rs.WHITE, "markeredgewidth": 0.9}, "LOM"),
           legend_handle({"color": rs.NEUTRAL, "marker": "o", "markersize": 4.5, "markeredgecolor": rs.NEUTRAL,
                          "markerfacecolor": rs.NEUTRAL}, "±1 (varying exposure)")]
    fig.legend(handles=hs, loc="outside upper center", ncols=4, **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ Fig. 1: teaser
def fig_teaser(ctx, plt, widths):
    """Bike, seed 0, the first test view (V1's fixed rule; final_figures.scene_views with its PNG check): the dark input
    as captured, official, rung2id and the GT, each render with this view's PSNR and bm PSNR; one line of curve-parameter
    counts, computed (rung2_analyze.OFFICIAL_CURVE_PARAMS + 5 N; rung2_state.json) and checked against T1 (C2)."""
    import final_figures as ff
    import rung2_analyze as ra
    key, n, names = "teaser", rs.Numbers(), {}
    labels, views, checks = ctx.memo("bike_views", lambda: ff.scene_views("bike", ff.MAIN))
    bad = [c for c in checks if not c["pass"]]
    if bad or labels != list(ff.MAIN):
        raise SystemExit(f"[teaser] the PNG check failed or a model is missing: {bad or labels}")
    v = views[0]
    if v["i"] != 0:
        raise SystemExit("[teaser] not the first test view")
    show = ("official", "rung2id")
    for m in show:
        rd = ff.run_dir("bike", m, ff.MAIN)
        ctx.inputs |= {rd / "renders" / "val_0000_enh.png", rd / "rescore" / "val_metrics.csv", rd / "cfg.json"}
        src = rel(rd / "rescore" / "val_metrics.csv")
        p, b = v["labels"][m]
        names[f"{m}_psnr"] = n.add(f"{p:.2f}", p, src, f"view {v['name']}/psnr")
        names[f"{m}_bm"] = n.add(f"{b:.2f}", b, src, f"view {v['name']}/psnr_gtmean")
    names["view"] = n.add(v["name"], None, "final_figures.scene_views(\"bike\")", "the first test view's file name")
    names["tol"] = n.add(f"{ff.PNG_TOL:g}", ff.PNG_TOL, "Luminance-GS/examples/final_figures.py", "PNG_TOL")
    worst = max(c["abs_d"] for c in checks)
    out_checks = {"png_check": {"views": len(checks), "max_abs_d_db": worst, "tol_db": ff.PNG_TOL, "result": "pass",
                                "view": v["name"]}}
    # the curve-parameter counts on bike (LOM, seed 0), checked against T1
    run = ctx.runs()[("LOM", "rung2id")][("bike", 0)]
    st_p, st = rung2_state(run["dir"])
    ctx.inputs.add(st_p)
    p_off = ra.OFFICIAL_CURVE_PARAMS + 5 * st["N"]
    t1 = ctx.J("final_tables")["T1"]["LOM"]
    ib = ft.SCENES.index("bike")
    ctx.cmp(key, "official params vs T1 LOM bike", p_off, t1["official"]["pooled"]["params"][ib])
    ctx.cmp(key, "rung2id params vs T1 LOM bike", st["n_params"], t1["rung2id"]["pooled"]["params"][ib])
    names["p_off"] = n.add(f"{p_off:,}", p_off, "Luminance-GS/examples/rung2_analyze.py",
                           f"OFFICIAL_CURVE_PARAMS + 5 × {st['N']} views")
    names["p_one"] = n.add(str(st["n_params"]), st["n_params"], rel(st_p), "n_params")

    h_img, w_img = v["gt"].shape[:2]
    W, gap, head, lab, foot = widths["full"], 0.05, 0.2, 0.2, 0.28
    pw = (W - gap * 3) / 4
    ph = pw * h_img / w_img
    H = head + ph + lab + foot
    fig = fixed_figure(plt, (W, H))
    cols = [("input (as captured)", v["input"], None), ("official", v["renders"]["official"], "official"),
            ("rung2id", v["renders"]["rung2id"], "rung2id"), ("ground truth", v["gt"], None)]
    for j, (title, img, m) in enumerate(cols):
        x0 = j * (pw + gap)
        fig.text((x0 + pw / 2) / W, (H - head / 2) / H, title, ha="center", va="center", fontsize=rs.LABEL_PT)
        ax = fig.add_axes([x0 / W, (H - head - ph) / H, pw / W, ph / H])
        ax.imshow(img, interpolation="none")
        ax.set_axis_off()
        if m:
            fig.text((x0 + pw / 2) / W, (H - head - ph - 0.03) / H,
                     f"PSNR {names[f'{m}_psnr']} · bm PSNR {names[f'{m}_bm']}", ha="center", va="top",
                     fontsize=rs.TICK_PT)
    fig.text(0.5, (foot * 0.45) / H, f"Luminance-GS: {names['p_off']} curve parameters   ·   OneCurve-GS: "
             rf"$L_k(x) = F(\min(1,\,2^{{s_k}}x))$, {names['p_one']} parameters", ha="center", va="center",
             fontsize=rs.LABEL_PT)
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names, "checks": out_checks}


# ------------------------------------------------------------------ Fig. 2: background
def fig_background(ctx, plt, widths):
    """Bike rung2id, seed 0, LOM, step 10k: (a) one training view's composed curve L_k = F(min(1, 2^{s_k} x)) against
    its curve-loss target (rung2.hist_target of the view's HE-CDF) and the identity, over the levels the photos use;
    (b) F(min(1, 2^s x)) for s = -1, 0, +1 on a log2 axis. C2-style checks (stop on failure): the npz's F equals
    rung2_state.json's heights, and its curve_adj equals F(min(1, 2^{s_k} x)) recomputed with rung2.interp."""
    import diagnostics
    import rung2
    import torch
    key, n, names = "background", rs.Numbers(), {}
    run = ctx.runs()[("LOM", "rung2id")][("bike", 0)]
    st_p, st = rung2_state(run["dir"])
    z_p = run["dir"] / "diagnostics" / "curves_step10000.npz"
    ctx.inputs |= {st_p, z_p}
    zz = np.load(z_p)
    z = {k: zz[k] for k in zz.files}
    if int(z["step"]) != 10000 or [str(v) for v in z["view_names"]] != st["view_names"]:
        raise SystemExit("[background] the npz is not step 10000 or its views differ from rung2_state.json")
    knots, h = z["F_knots"].astype(np.float64), z["F_heights"].astype(np.float64)
    if np.abs(h - np.array(st["heights"])).max() > 1e-6 or np.abs(knots - np.array(st["knots"])).max() > 1e-7:
        raise SystemExit("[background] the npz's F differs from rung2_state.json")
    if np.abs(z["s"] - np.array(st["s_final"])).max() > 1e-6:
        raise SystemExit("[background] the npz's s differs from rung2_state.json")
    kt, ht = torch.from_numpy(knots), torch.from_numpy(h)

    def F(y):
        return rung2.interp(torch.as_tensor(np.asarray(y, dtype=np.float64)), kt, ht).numpy()

    view = diagnostics.RESCORE_EXAMPLES["bike"]
    k = st["view_names"].index(f"{view}.JPG")
    grid = np.arange(255) / 254.0
    s_k = float(z["s"][k])
    L_k = F(np.minimum(1.0, 2.0 ** s_k * grid))
    d = float(np.abs(L_k - z["curve_adj"][k]).max())
    if d > 1e-5:
        raise SystemExit(f"[background] curve_adj differs from F(min(1, 2^s x)) by {d}")
    T_k = rung2.hist_target(torch.from_numpy(z["cdf_target"][k:k + 1].astype(np.float64)))[0].numpy()
    cum = z["bin_hist"].sum(0).cumsum() / z["bin_hist"].sum()
    top_bin = int(np.searchsorted(cum, 0.999))          # 99.9% of all views' channel values lie at or below it
    top = top_bin / 254.0
    src_st, src_z = rel(st_p), rel(z_p)
    names["view"] = n.add(view, None, "Luminance-GS/examples/diagnostics.py", "RESCORE_EXAMPLES['bike']")
    names["s_k"] = n.add(rs.f_num(s_k, 2, True), s_k, src_z, f"s[{k}] (view {view})")
    names["top"] = n.add(f"{top:.2f}", top, src_z, "bin_hist over all views: the level (bin / 254) at or below which "
                         "99.9% of the values lie")
    names["q"] = n.add("99.9%", 0.999, "figure setting", "the share of values below panel (a)'s x limit")
    names["K"] = n.add(str(st["K"]), st["K"], src_st, "K")
    names["step"] = n.add("10k", 10000, src_z, "step")
    for s in (-1, 0, 1):
        names[f"s{s}"] = n.add(rs.f_num(s, 0, s != 0), s, "figure setting", "the exposures drawn in (b)")
    names["doubles"] = n.add("2", 2.0, "definition", "one stop multiplies the light by 2")
    # where F reaches one half: the shift in (b) is drawn there
    y_half = float(np.interp(0.5, h, knots))

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(widths["2/3"], 2.35))
    st_c, st_t = rs.nonmodel_style(0, "composed curve L_k"), rs.nonmodel_style(1, "curve-loss target T_k")
    hist = z["bin_hist"][k].astype(float)
    hist = hist / hist.max() * 0.25
    a1.fill_between(grid, 0, hist, step="mid", color=rs.BAND, lw=0, zorder=0, label=f"view {view}'s histogram")
    a1.plot(grid, grid, color=rs.NEUTRAL, lw=0.75, ls=":", zorder=1, label="identity")
    a1.plot(grid, T_k, color=st_t["color"], ls=st_t["linestyle"], lw=1.1, zorder=2, label=r"target $T_k$")
    a1.plot(grid, L_k, color=st_c["color"], lw=1.3, zorder=3, label=r"$L_k$, learned")
    a1.set_xlim(0, top)
    a1.set_ylim(0, 1.02)
    a1.set_xlabel("input level x")
    a1.set_ylabel("output level")
    a1.grid(True, color=rs.GRID, lw=0.4)
    a1.legend(loc="center right", handlelength=1.8, fontsize=rs.TICK_PT)
    rs.panel_letter(a1, "a")

    xs = np.logspace(-9, 0, 600, base=2)
    styles = {1: rs.nonmodel_style(2, "s = +1"), 0: rs.nonmodel_style(0, "s = 0"), -1: rs.nonmodel_style(3, "s = −1")}
    for s in (1, 0, -1):
        stl = styles[s]
        a2.plot(xs, F(np.minimum(1.0, 2.0 ** s * xs)), color=stl["color"], ls=stl["linestyle"], lw=1.2,
                label=f"s = {names[f's{s}']}")
    a2.set_xscale("log", base=2)
    a2.set_xlim(2 ** -9, 1)
    a2.set_ylim(0, 1.02)
    a2.set_xticks([2.0 ** e for e in (-8, -6, -4, -2, 0)], [rf"$2^{{{e}}}$" if e else "1" for e in (-8, -6, -4, -2, 0)])
    a2.minorticks_off()
    a2.annotate("", xy=(y_half / 2, 0.5), xytext=(y_half, 0.5),
                arrowprops={"arrowstyle": "->", "color": rs.INK, "lw": 0.8, "shrinkA": 0, "shrinkB": 0})
    a2.text(y_half / 2 * 0.85, 0.5, "1 stop", ha="right", va="center", fontsize=rs.TICK_PT)
    a2.set_xlabel(r"input level x (log$_2$ scale)")
    a2.grid(True, color=rs.GRID, lw=0.4)
    a2.legend(loc="upper left", handlelength=1.8, fontsize=rs.TICK_PT)
    rs.panel_letter(a2, "b", r"$F(\min(1,\,2^{s}x))$")
    names["one"] = n.add("1 stop", 1, "definition", "the arrow's length on the log2 axis")
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names,
            "checks": {"background": {"view": view, "s_k": s_k, "curve_adj_max_abs_d": d, "top_level": top}}}


# ------------------------------------------------------------------ Figs. 23 and 24: oracle, enhancer_pilot
SCENE_MARK = {"buu": "o", "chair": "s", "sofa": "^", "bike": "D", "shrub": "v"}
SCENE_GRAY = "#8c8c8c"   # the scenes' markers: no group color (their identity is the marker)


def strip_panel(ax, cats, vals, letter, heading, ylabel=None, slant=False):
    """Per category: each scene's value as a gray marker (one shape per scene, offset sideways) and the pooled
    value as a black bar with its value above it."""
    x = np.arange(len(cats))
    offs = np.linspace(-0.22, 0.22, len(ft.SCENES))
    st0 = rs.nonmodel_style(0, "pooled (five scenes)")
    for i, c in enumerate(cats):
        for o, sc in zip(offs, ft.SCENES):
            ax.plot(x[i] + o, vals[c][sc], marker=SCENE_MARK[sc], ms=3.6, color=SCENE_GRAY, mfc="none", mew=0.8,
                    ls="none", zorder=2)
        p = vals[c]["pooled"]
        ax.plot([x[i] - 0.3, x[i] + 0.3], [p, p], color=st0["color"], lw=1.6, zorder=3, solid_capstyle="butt")
        # the pooled value in a row along the panel's top, clear of the markers
        ax.text(x[i], 0.975, f"{p:.2f}", ha="center", va="top", fontsize=rs.TICK_PT, zorder=4,
                transform=ax.get_xaxis_transform())
    lo = min(v[sc] for v in vals.values() for sc in ft.SCENES)
    hi = max(v[sc] for v in vals.values() for sc in ft.SCENES)
    ax.set_xticks(x, cats)
    if slant:
        for tl in ax.get_xticklabels():
            tl.set_rotation(30)
            tl.set_ha("right")
            tl.set_rotation_mode("anchor")
    ax.set_xlim(-0.6, len(cats) - 0.4)
    ax.grid(True, axis="y", color=rs.GRID, lw=0.4)
    if ylabel:
        ax.set_ylabel(ylabel)
    rs.panel_letter(ax, letter, heading)
    return lo, hi


def scene_legend(fig):
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], marker=SCENE_MARK[sc], ms=3.6, color=SCENE_GRAY, mfc="none", mew=0.8, ls="none", label=sc)
          for sc in ft.SCENES]
    hs.append(Line2D([], [], color=rs.nonmodel_style(0, "pooled (five scenes)")["color"], lw=1.6,
                     label="pooled (five scenes)"))
    fig.legend(handles=hs, loc="outside upper center", ncols=6, **MARKER_LEGEND)


def fig_oracle(ctx, plt, widths):
    """F17 re-plotted from results/oracle/summary/numbers.json (A3; deterministic): (a) pseudo-target bm PSNR of the
    curve classes fitted to the training views' GT, with rung2id's own pseudo-targets; (b) LOM's 2D enhancers' outputs.
    C2: the classes against final_tables' T4a and A3's gaps; Zero-DCE's output against enhfit's (the same images)."""
    key, n, names = "oracle", rs.Numbers(), {}
    o, ftj, ef = ctx.J("oracle/summary"), ctx.J("final_tables"), ctx.J("enhfit/summary")
    src = "results/oracle/summary/numbers.json"
    bm, enh = o["bm"], o["low_light_enhancers_bm"]
    classes = ["actual", "O-R2", "O-view", "O-R3", "O-lum", "O-RGB"]
    groups = ft.SCENES + ["pooled", "pooled_no_shrub"]
    for c in classes:
        for g in groups:
            ctx.cmp(key, f"{c} {g} vs T4a", bm[c][g], ftj["T4"]["T4a"][c][g])
        ctx.cmp(key, f"{c} pooled = mean of scenes", np.mean([bm[c][s] for s in ft.SCENES]), bm[c]["pooled"])
    for gap, (a, b) in {"O-view − O-R2": ("O-view", "O-R2"), "O-R2 − actual": ("O-R2", "actual"),
                        "O-R3 − O-R2": ("O-R3", "O-R2"), "O-RGB − O-R2": ("O-RGB", "O-R2"),
                        "O-lum − O-R2": ("O-lum", "O-R2")}.items():
        for g in ft.SCENES + ["pooled"]:
            ctx.cmp(key, f"gap {gap} {g}", bm[a][g] - bm[b][g], o["gaps_bm"][gap][g])
    for g in groups:
        ctx.cmp(key, f"Zero-DCE output {g}: oracle vs enhfit u:raw", enh["enh_zerodce"][g],
                ef["bm"]["enh_zerodce:u:raw"][g])
    gp = o["gaps_bm"]

    def reg(name, x, nd, path, sign=True):
        names[name] = n.add(rs.f_num(x, nd, sign), x, src, path)

    dec = ["buu", "chair", "sofa", "bike"]
    v1 = [gp["O-view − O-R2"][s] for s in dec]
    names["p1"] = n.add(f"{rs.f_num(min(v1), 2, True)} to {rs.f_num(max(v1), 2, True)}", v1, src,
                        "gaps_bm/O-view − O-R2, decision scenes, min and max")
    reg("p2", gp["O-R3 − O-R2"]["pooled"], 2, "gaps_bm/O-R3 − O-R2/pooled")
    v3 = [gp["O-R2 − actual"][s] for s in dec]
    names["p3"] = n.add(f"{min(v3):.2f}–{max(v3):.2f}", v3, src, "gaps_bm/O-R2 − actual, decision scenes, min and max")
    reg("p3_pooled", gp["O-R2 − actual"]["pooled"], 2, "gaps_bm/O-R2 − actual/pooled")
    reg("p4_buu", gp["O-lum − O-R2"]["buu"], 2, "gaps_bm/O-lum − O-R2/buu")
    reg("p4_chair", gp["O-lum − O-R2"]["chair"], 2, "gaps_bm/O-lum − O-R2/chair")
    reg("p5_chair", gp["O-RGB − O-R2"]["chair"], 2, "gaps_bm/O-RGB − O-R2/chair")
    for c in ("actual", "O-R2"):
        reg(f"{c}_pooled", bm[c]["pooled"], 2, f"bm/{c}/pooled", sign=False)
    for p in ("P1", "P2", "P3", "P4", "P5"):
        row = t2_words(ctx, n, names, f"A3 {p}", p, fields=("Verdict", "Class"))
        if row["Verdict"] != o["verdicts"][p]:
            raise SystemExit(f"[oracle] {p}: T2 says {row['Verdict']}, A3 says {o['verdicts'][p]}")
    enh_names = {"enh_zerodce": "Zero-DCE", "enh_SCI": "SCI", "enh_MBLLEN": "MBLLEN", "enh_IAT": "IAT",
                 "enh_LLVE": "LLVE", "enh_RetiNexNet": "RetinexNet"}
    if set(enh) != set(enh_names):
        raise SystemExit(f"[oracle] the enhancers in A3: {sorted(enh)}")
    order = sorted(enh_names, key=lambda e: -enh[e]["pooled"])
    best = order[0]
    names["enh_best"] = enh_names[best]
    reg("enh_best_pooled", enh[best]["pooled"], 2, f"low_light_enhancers_bm/{best}/pooled", sign=False)
    names["n_enh"] = n.add(str(len(enh)), len(enh), src, "low_light_enhancers_bm: entries")
    above = [enh_names[e] for e in order if enh[e]["pooled"] > bm["actual"]["pooled"]]
    names["enh_above"] = ", ".join(above) if above else "none"

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(widths["full"], 2.75), sharey=True,
                                 gridspec_kw={"width_ratios": [6, 7]})
    lab = {"actual": "rung2id\n(actual)", "O-R2": "O-R2", "O-view": "O-view", "O-R3": "O-R3", "O-lum": "O-lum",
           "O-RGB": "O-RGB"}
    r1 = strip_panel(a1, [lab[c] for c in classes], {lab[c]: bm[c] for c in classes}, "a", "curve classes fitted to the GT",
                "pseudo-target bm PSNR (dB)")
    cats2 = ["actual"] + order
    lab2 = {"actual": "rung2id (actual)", **enh_names}
    r2 = strip_panel(a2, [lab2[c] for c in cats2], {lab2[c]: (bm["actual"] if c == "actual" else enh[c]) for c in cats2},
                "b", "2D enhancers' outputs", slant=True)
    a1.set_ylim(min(r1[0], r2[0]) - 0.8, max(r1[1], r2[1]) + 2.4)  # one range: the axes share y
    for ax in (a1, a2):
        ax.axhline(bm["actual"]["pooled"], color=rs.NEUTRAL, lw=0.6, ls=(0, (2, 2)), zorder=1)
        for t in ax.get_xticklabels():
            t.set_fontsize(rs.TICK_PT)
    scene_legend(fig)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


def fig_enhancer_pilot(ctx, plt, widths):
    """F18 re-plotted from results/enhfit/summary/ and summary_more/numbers.json (A4, A4+ step 1; deterministic):
    (a) Zero-DCE's anchored output T_a and our curve classes fitted to it, with rung2id's own pseudo-targets and the
    GT-fitted O-R2 bound; (b) O-R2 fitted to each anchored enhancer. C2: Q1-Q3 and S1 recomputed from the bm table
    against the stored gaps; the two summaries agree on Zero-DCE and on rung2id; T2's E10 effects equal summary_e10's."""
    key, n, names = "enhancer_pilot", rs.Numbers(), {}
    e1, e2, e10 = ctx.J("enhfit/summary"), ctx.J("enhfit/summary_more"), ctx.J("enhfit/summary_e10")
    s1_src, s2_src, s10 = "results/enhfit/summary/numbers.json", "results/enhfit/summary_more/numbers.json", \
        "results/enhfit/summary_e10/numbers.json"
    groups = ft.SCENES + ["pooled", "pooled_no_shrub"]
    for k in ("actual", "GT:O-R2", "enh_zerodce:a:O-R2", "enh_zerodce:a:raw"):
        for g in groups:
            ctx.cmp(key, f"{k} {g}: summary vs summary_more", e1["bm"][k][g], e2["bm"][k][g])
    ctx.cmp(key, "actual pooled vs A3's", e1["bm"]["actual"]["pooled"], ctx.J("oracle/summary")["bm"]["actual"]["pooled"])
    enh = {"enh_zerodce": ("Zero-DCE", e1), "enh_SCI": ("SCI", e1), "enh_MBLLEN": ("MBLLEN", e1),
           "enh_IAT": ("IAT", e2), "enh_LLVE": ("LLVE", e2), "enh_RetiNexNet": ("RetinexNet", e2)}
    for e, (_, J) in enh.items():
        b, gaps = J["bm"], J["readings"]["by_enhancer"][e]["gaps"]
        for g in ft.SCENES + ["pooled"]:
            ctx.cmp(key, f"{e} Q1 {g}", b[f"{e}:a:O-R2"][g] - b["actual"][g], gaps["Q1"][g])
            ctx.cmp(key, f"{e} Q2a {g}", b[f"{e}:a:O-R2"][g] - b[f"{e}:a:raw"][g], gaps["Q2a"][g])
            ctx.cmp(key, f"{e} Q2b {g}", b[f"{e}:a:O-R2"][g] - b[f"{e}:a:O-view"][g], gaps["Q2b"][g])
            ctx.cmp(key, f"{e} Q3 {g}", b[f"{e}:a:O-RGB"][g] - b[f"{e}:a:O-R2"][g], gaps["Q3"][g])
            if J is e2 and e != "enh_zerodce":
                ctx.cmp(key, f"{e} S1 {g}", b[f"{e}:a:O-R2"][g] - b["enh_zerodce:a:O-R2"][g], e2["S1"][e]["gaps"][g])
    b1 = e1["bm"]
    zq = e1["readings"]["by_enhancer"]["enh_zerodce"]["gaps"]
    names["q1"] = n.add(rs.f_num(zq["Q1"]["pooled"], 2, True), zq["Q1"]["pooled"], s1_src,
                        "readings/by_enhancer/enh_zerodce/gaps/Q1/pooled")
    names["q1_bike"] = n.add(rs.f_num(zq["Q1"]["bike"], 2, True), zq["Q1"]["bike"], s1_src,
                             "readings/by_enhancer/enh_zerodce/gaps/Q1/bike")
    names["q3_chair"] = n.add(rs.f_num(zq["Q3"]["chair"], 2, True), zq["Q3"]["chair"], s1_src,
                              "readings/by_enhancer/enh_zerodce/gaps/Q3/chair")
    for q in ("Q1", "Q2a", "Q2b", "Q3"):
        t2_words(ctx, n, names, f"A4 {q}", q, fields=("Verdict",))
    for e in ("enh_IAT", "enh_LLVE", "enh_RetiNexNet"):
        x = e2["S1"][e]["gaps"]["pooled"]
        names[f"s1_{e}"] = n.add(rs.f_num(x, 2, True), x, s2_src, f"S1/{e}/gaps/pooled")
    t2_words(ctx, n, names, "A4+ S1", "S1", fields=("Verdict", "Class"))
    # E10's trained effects (T2 prints them; summary_e10 holds them)
    for rid in ("R1", "R1b"):
        e = e10["effects"][rid]["pooled"]["psnr_gtmean"]
        row = t2_words(ctx, n, names, f"E10 {rid}", rid, fields=("Effect", "× noise", "Verdict", "Class"))
        check_t2_effect(key, row, ft.norm(e), 2)
    names["n_pooled"] = n.add(f"{b1['enh_zerodce:a:O-R2']['pooled']:.2f}", b1["enh_zerodce:a:O-R2"]["pooled"], s1_src,
                              "bm/enh_zerodce:a:O-R2/pooled")
    names["actual"] = n.add(f"{b1['actual']['pooled']:.2f}", b1["actual"]["pooled"], s1_src, "bm/actual/pooled")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(widths["full"], 2.75), sharey=True,
                                 gridspec_kw={"width_ratios": [6, 7]})
    cats = [("actual", "rung2id\n(actual)"), ("enh_zerodce:a:raw", "T_a\nas is"), ("enh_zerodce:a:O-R2", "O-R2\nof T_a"),
            ("enh_zerodce:a:O-view", "O-view\nof T_a"), ("enh_zerodce:a:O-WB", "O-WB\nof T_a"),
            ("enh_zerodce:a:O-RGB", "O-RGB\nof T_a"), ("GT:O-R2", "O-R2\nof GT")]
    cats = [(k, l.replace("T_a", "$T_a$")) for k, l in cats]
    r1 = strip_panel(a1, [l for _, l in cats], {l: b1[k] for k, l in cats}, "a", "Zero-DCE's anchored output $T_a$",
                "pseudo-target bm PSNR (dB)")
    order = sorted(enh, key=lambda e: -enh[e][1]["bm"][f"{e}:a:O-R2"]["pooled"])
    cats2 = [("actual", "rung2id (actual)", b1["actual"])] + [(e, enh[e][0], enh[e][1]["bm"][f"{e}:a:O-R2"])
                                                                for e in order]
    r2 = strip_panel(a2, [l for _, l, _ in cats2], {l: v for _, l, v in cats2}, "b", "O-R2 fitted to each enhancer's $T_a$",
                slant=True)
    a1.set_ylim(min(r1[0], r2[0]) - 0.8, max(r1[1], r2[1]) + 2.4)  # one range: the axes share y
    for ax in (a1, a2):
        ax.axhline(b1["actual"]["pooled"], color=rs.NEUTRAL, lw=0.6, ls=(0, (2, 2)), zorder=1)
        for t in ax.get_xticklabels():
            t.set_fontsize(rs.TICK_PT)
    scene_legend(fig)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


# ------------------------------------------------------------------ batch E: the appendix
R05_METRICS = [("psnr_gtmean", "bm PSNR (dB)"), ("psnr", "raw PSNR (dB)"), ("ssim", "SSIM"), ("lpips", "LPIPS"),
               ("hue_err_sat_deg", "hue error (°)"), ("ang_err_deg", "RGB angle error (°)"),
               ("sat_ratio", "saturation ratio")]


def fig_rung05_all(ctx, plt, widths):
    """F02 in full: Rung 0.5's factorial effects on all seven validation metrics (rung05_analyze.VAL_METRICS), per
    scene and pooled; bar = mean over seeds, whisker = sd, band = ±2× noise. Checked against factorial_effects.csv."""
    import rung05_analyze as r5
    key, n, names = "rung05_all", rs.Numbers(), {}
    if sorted(m for m, _ in R05_METRICS) != sorted(r5.VAL_METRICS):
        raise SystemExit(f"[rung05_all] metrics {r5.VAL_METRICS}")
    eff, fe, _ = r05_effects(ctx, key)
    groups = ft.SCENES + ["pooled"]
    n_real = 0
    for g in groups:
        for m, _ in R05_METRICS:
            e, row = eff[(g, m)], fe[(g, m)]
            ctx.cmp(key, f"{g} {m} noise", e["noise"], float(row["noise"]))
            for k, _ in R05_PARTS:
                ctx.cmp(key, f"{g} {m} {k} mean", e["eff"][k].mean(), float(row[f"{k}_mean"]))
                ctx.cmp(key, f"{g} {m} {k} sd", e["eff"][k].std(ddof=1), float(row[f"{k}_std"]))
                n_real += abs(e["eff"][k].mean()) > 2 * e["noise"]
    src_f = "results/rung0/summary_rung05/factorial_effects.csv"
    names["n_metrics"] = n.add(str(len(R05_METRICS)), len(R05_METRICS), "Luminance-GS/examples/rung05_analyze.py",
                               "VAL_METRICS")
    for m in ("psnr_gtmean", "ssim"):
        r = fe[("pooled", m)]
        nd = 2 if m == "psnr_gtmean" else 4
        names[f"curve_{m}"] = n.add(rs.f_num(float(r["curve_mean"]), nd, True), float(r["curve_mean"]), src_f,
                                    f"pooled/{m}/curve_mean")
        names[f"curve_{m}_x"] = n.add(rs.f_mult(float(r["curve_x_noise"])), float(r["curve_x_noise"]), src_f,
                                      f"pooled/{m}/curve_x_noise")
    r = fe[("pooled", "sat_ratio")]
    names["sat"] = n.add(rs.f_num(float(r["curve_mean"]), 3, True), float(r["curve_mean"]), src_f,
                         "pooled/sat_ratio/curve_mean")
    names["sat_x"] = n.add(rs.f_mult(float(r["curve_x_noise"])), float(r["curve_x_noise"]), src_f,
                           "pooled/sat_ratio/curve_x_noise")

    fig, axes = plt.subplots(4, 2, figsize=(widths["full"], 6.9))
    from matplotlib.patches import Patch
    styles = [rs.nonmodel_style(i, lab) for i, (_, lab) in enumerate(R05_PARTS)]
    for ax, (m, ylab), letter in zip(axes.flat, R05_METRICS, "abcdefg"):
        for j, g in enumerate(groups):
            e = eff[(g, m)]
            ax.add_patch(plt.Rectangle((j - 0.42, -2 * e["noise"]), 0.84, 4 * e["noise"], color=rs.BAND, lw=0,
                                       zorder=1))
            for q, ((k, _), st) in enumerate(zip(R05_PARTS, styles)):
                v = e["eff"][k]
                ax.bar(j + (q - 1) * 0.26, v.mean(), width=0.23, color=st["color"], zorder=3,
                       yerr=v.std(ddof=1), error_kw={"elinewidth": 0.7, "ecolor": rs.INK2, "capsize": 1.5})
        ax.axhline(0, color=rs.NEUTRAL, lw=0.75, zorder=2)
        ax.set_xticks(range(len(groups)), groups)
        ax.set_ylabel(f"effect on {ylab}" if len(ylab) < 16 else f"effect on\n{ylab}")
        rs.panel_letter(ax, letter)
    leg = axes.flat[-1]
    leg.set_axis_off()
    hs = [Patch(color=st["color"], label=lab) for st, (_, lab) in zip(styles, R05_PARTS)] + \
        [Patch(color=rs.BAND, label="±2× seed noise")]
    leg.legend(handles=hs, loc="center", handlelength=1.2)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


LEAK_MODELS = ["official", "detach", "rung2", "rung2id"]


def vexp_gains(ctx, st="±1"):
    p = RESULTS / ("vexp" if st == "±1" else "vexp2") / "dataset" / "gains.json"
    ctx.inputs.add(p)
    rows = json.loads(p.read_text(encoding="utf-8"))["rows"]
    return {sc: {r["view"]: r["u"] for r in rows if r["scene"] == sc} for sc in ft.SCENES}


def under_results(p):
    return Path(p).resolve().relative_to(RESULTS.resolve()).as_posix()


def fig_leak_scenes(ctx, plt, widths):
    """F06 as a 2×3 grid: per scene, seed 0, the change of each training view's mean pseudo-target brightness (log2,
    ±1 against LOM, same view) against its applied gain u_k, for the four core models; the slope is the paired leak.
    C2: each seed-0 slope against R5a_leak.csv (rung2/summary; rung2id from summary_rung2id)."""
    from build_vexp import slope_r
    key, n, names = "leak_scenes", rs.Numbers(), {}
    u_by = vexp_gains(ctx)
    runs = ctx.runs()
    ref = {}
    for rel_p in ("rung2/summary/R5a_leak.csv", "rung2/summary_rung2id/R5a_leak.csv"):
        for r in ctx.csv(rel_p):
            if r["metric"] == "pseudo_leak_paired":
                ref.setdefault((r["row"], r["scene"]), (r, rel_p))
    pts = {}
    for m in LEAK_MODELS:
        for sc in ft.SCENES:
            rv, rl = runs[("±1", m)][(sc, 0)]["dir"], runs[("LOM", m)][(sc, 0)]["dir"]
            a = {r["view"]: float(r["mean_pseudo"]) for r in ctx.csv(under_results(rv / "rescore" / "pseudo_targets.csv"))}
            b = {r["view"]: float(r["mean_pseudo"]) for r in ctx.csv(under_results(rl / "rescore" / "pseudo_targets.csv"))}
            if set(a) != set(b) or set(a) != set(u_by[sc]):
                raise SystemExit(f"[leak_scenes] {m} {sc}: the views do not join")
            vn = sorted(a)
            u = np.array([u_by[sc][v] for v in vn])
            y = np.log2(np.array([a[v] / b[v] for v in vn]))
            slope = slope_r(y, u)[0]
            r, _ = ref[(m, sc)]
            ctx.cmp(key, f"{m} {sc} seed-0 paired leak vs R5a", slope, float(r["seed0"]))
            pts[(m, sc)] = (u, y, slope)
    pooled = {}
    for m in LEAK_MODELS:
        r, rel_p = ref[(m, "pooled")]
        v = np.array([float(r[f"seed{s}"]) for s in ft.SEEDS])
        pooled[m] = v.mean()
        names[f"pooled_{m}"] = n.add(f"{v.mean():.3f}", v.mean(), f"Luminance-GS/results/{rel_p}",
                                     f"pooled/{m}/pseudo_leak_paired, mean of seeds 0–2")

    fig, axes = plt.subplots(2, 3, figsize=(widths["full"], 4.4), sharex=True, sharey=True)
    for ax, sc, letter in zip(axes.flat, ft.SCENES, "abcde"):
        ax.plot([-1, 1], [-1, 1], color=rs.NEUTRAL, lw=0.75, ls="--", zorder=1)
        ax.axhline(0, color=rs.NEUTRAL, lw=0.75, ls=":", zorder=1)
        for m in LEAK_MODELS:
            st = rs.model_style(m)
            u, y, _ = pts[(m, sc)]
            ax.plot(u, y, ls="none", marker=st["marker"], ms=2.6, color=st["color"], mec=st["color"], mew=0.3,
                    zorder=3)
        ax.set_xlim(-1.08, 1.08)
        ax.set_ylim(-1.08, 1.08)
        ax.grid(True, color=rs.GRID, lw=0.4)
        rs.panel_letter(ax, letter, sc)
    for ax in axes[1, :2]:
        ax.set_xlabel("applied gain $u_k$ (stops)")
    axes[0, 2].tick_params(labelbottom=True)
    axes[0, 2].set_xlabel("applied gain $u_k$ (stops)")
    for ax in axes[:, 0]:
        ax.set_ylabel("log$_2$ pseudo-target\nbrightness, ±1 / LOM")
    leg = axes[1, 2]
    leg.set_axis_off()
    from matplotlib.lines import Line2D
    hs = [legend_handle(rs.model_style(m), f"{rs.legend_name(m)} ({names[f'pooled_{m}']})") for m in LEAK_MODELS]
    leg.legend(handles=hs, loc="upper left", title="paired leak, pooled", alignment="left", **MARKER_LEGEND)
    hs2 = [Line2D([], [], color=rs.NEUTRAL, lw=0.75, ls="--", label="passes the gain (slope 1)"),
           Line2D([], [], color=rs.NEUTRAL, lw=0.75, ls=":", label="compensates it (slope 0)")]
    leg.add_artist(leg.get_legend())
    leg.legend(handles=hs2, loc="lower left", handlelength=2.0)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


def fig_s_recovery(ctx, plt, widths):
    """F08 redrawn: seed 0, per scene, the learned exposure change s(varying) − s(LOM) of each view against its
    applied gain, on ±1 (row 1) and ±2 (row 2), for rung2 and rung2id; ideal −u_k. Centered as rung2_ablation
    draws it. C2: each panel's paired slope against vexp2/summary's mechanism (seed 0)."""
    from build_vexp import slope_r
    key, n, names = "s_recovery", rs.Numbers(), {}
    vx = ctx.J("vexp2/summary")
    runs = ctx.runs()
    pts, slopes = {}, {}
    for st in ("±1", "±2"):
        u_by = vexp_gains(ctx, st)
        for m in ("rung2", "rung2id"):
            for sc in ft.SCENES:
                pv, sv = rung2_state(runs[(st, m)][(sc, 0)]["dir"])
                pl, sl = rung2_state(runs[("LOM", m)][(sc, 0)]["dir"])
                ctx.inputs |= {pv, pl}
                if sv["view_names"] != sl["view_names"]:
                    raise SystemExit(f"[s_recovery] {st} {m} {sc}: view order differs from LOM's")
                u = np.array([u_by[sc][v] for v in sv["view_names"]])
                d = np.array(sv["s_final"]) - np.array(sl["s_final"])
                sp = slope_r(d, u)[0]
                ctx.cmp(key, f"{st} {m} {sc} slope_paired seed 0", sp, vx["mechanism"][sc][st][m]["slope_paired"][0])
                pts[(st, m, sc)] = (u, d - d.mean() - (-u).mean())
                slopes[(st, m, sc)] = sp
    src = "results/vexp2/summary/numbers.json"
    for m in ("rung2", "rung2id"):
        v = [slopes[k] for k in slopes if k[1] == m]
        names[f"slope_{m}"] = n.add(f"{rs.f_num(min(v), 2)} to {rs.f_num(max(v), 2)}", v, src,
                                    f"mechanism/<scene>/<set>/{m}/slope_paired, seed 0, min and max")
    fig, axes = plt.subplots(2, 5, figsize=(widths["full"], 3.6))
    for i, st in enumerate(("±1", "±2")):
        um = 1 if st == "±1" else 2
        for j, sc in enumerate(ft.SCENES):
            ax = axes[i, j]
            ax.plot([-um, um], [um, -um], color=rs.NEUTRAL, lw=0.75, ls=":", zorder=1)
            for m in ("rung2", "rung2id"):
                s = rs.model_style(m)
                u, y = pts[(st, m, sc)]
                ax.plot(u, y, ls="none", marker=s["marker"], ms=2.4, color=s["color"], mec=s["color"], mew=0.3,
                        zorder=3 if m == "rung2id" else 2)
            ax.set_xlim(-um * 1.1, um * 1.1)
            ax.set_ylim(-um * 1.1, um * 1.1)
            ax.set_xticks([-um, 0, um])
            ax.set_yticks([-um, 0, um])
            ax.set_title(f"{sc}, {st}", loc="center", fontsize=rs.TICK_PT, pad=3)
            if j == 0:
                ax.set_title(f"({'ab'[i]})", loc="left", fontsize=rs.LETTER_PT, fontweight="bold", pad=3)
            ax.grid(True, color=rs.GRID, lw=0.4)
            if i == 1:
                ax.set_xlabel("$u_k$ (stops)")
        axes[i, 0].set_ylabel("Δ$s_k$, centered\n(stops)")
    from matplotlib.lines import Line2D
    hs = [legend_handle(rs.model_style(m), rs.legend_name(m)) for m in ("rung2", "rung2id")]
    fig.legend(handles=hs, loc="outside upper center", ncols=2, **MARKER_LEGEND)
    hs2 = [Line2D([], [], color=rs.NEUTRAL, lw=0.75, ls=":", label=r"ideal: $-u_k$")]
    fig.legend(handles=hs2, loc="outside upper right", handlelength=2.0)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


def fig_sofa_curves(ctx, plt, widths):
    """F09 redrawn: sofa, seed 0, LOM (a) and ±1 (b): each training view's HE-CDF (gray), detach's per-view curves,
    rung2id's composed curves F(min(1, 2^{s_k} x)) and its one F. Check: the npz's curve_adj equals F(min(1, 2^s x))
    recomputed from rung2_state.json (stop if not)."""
    import rung2
    import torch
    key, n, names = "sofa_curves", rs.Numbers(), {}
    runs = ctx.runs()
    data = {}
    for st in ("LOM", "±1"):
        zs = {}
        for m in ("detach", "rung2id"):
            p = runs[(st, m)][("sofa", 0)]["dir"] / "diagnostics" / "curves_step10000.npz"
            ctx.inputs.add(p)
            zz = np.load(p)
            zs[m] = {k: zz[k] for k in zz.files}
        sp, s = rung2_state(runs[(st, "rung2id")][("sofa", 0)]["dir"])
        ctx.inputs.add(sp)
        kt, ht = torch.tensor(s["knots"], dtype=torch.float64), torch.tensor(s["heights"], dtype=torch.float64)
        grid = np.arange(255) / 254.0
        comp = np.stack([rung2.interp(torch.from_numpy(np.minimum(1.0, 2.0 ** sk * grid)), kt, ht).numpy()
                         for sk in s["s_final"]])
        d = float(np.abs(comp - zs["rung2id"]["curve_adj"]).max())
        if d > 1e-5 or [str(v) for v in zs["rung2id"]["view_names"]] != s["view_names"]:
            raise SystemExit(f"[sofa_curves] {st}: curve_adj differs from F(min(1, 2^s x)) by {d}, or the views differ")
        cdf = zs["rung2id"]["cdf_target"]
        xmax = min(1.0, 1.25 * float(np.argmax(cdf >= 0.995, axis=1).max()) / 254.0)
        data[st] = (zs, s, xmax)
    names["N"] = n.add(str(len(data["LOM"][1]["view_names"])), len(data["LOM"][1]["view_names"]),
                       rel(runs[("LOM", "rung2id")][("sofa", 0)]["dir"] / "diagnostics" / "rung2_state.json"), "N")
    names["K"] = n.add(str(data["LOM"][1]["K"]), data["LOM"][1]["K"], "rung2_state.json", "K")
    names["xmax"] = n.add("1.25", 1.25, "Luminance-GS/examples/rung2_analyze.py",
                          "fig6_curves: x limit = 1.25 × the highest level where a view's HE-CDF reaches 0.995")
    n.add("0.995", 0.995, "Luminance-GS/examples/rung2_analyze.py", "fig6_curves: cdf >= 0.995")

    fig, axes = plt.subplots(1, 2, figsize=(widths["full"], 2.8), sharey=True)
    x = np.arange(255) / 254.0
    cd, cr = rs.MODEL_STYLE["detach"]["color"], rs.MODEL_STYLE["rung2id"]["color"]
    for ax, st, letter in zip(axes, ("LOM", "±1"), "ab"):
        zs, s, xmax = data[st]
        for c in zs["rung2id"]["cdf_target"]:
            ax.plot(x, c, color="#b5b5b5", lw=0.5, zorder=1)
        for c in zs["detach"]["curve_adj"]:
            ax.plot(x, c, color=cd, lw=0.55, alpha=0.8, zorder=2)
        for c in zs["rung2id"]["curve_adj"]:
            ax.plot(x, c, color=cr, lw=0.55, alpha=0.6, zorder=3)
        ax.plot(x, zs["rung2id"]["curve_global"], color=cr, lw=2.0, zorder=4, path_effects=[
            __import__("matplotlib.patheffects", fromlist=["x"]).withStroke(linewidth=3.2, foreground=rs.WHITE)])
        ax.set_xlim(0, xmax)
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("input level x")
        ax.grid(True, color=rs.GRID, lw=0.4)
        rs.panel_letter(ax, letter, "LOM" if st == "LOM" else "±1 (varying exposure)")
    axes[0].set_ylabel("curve output")
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], color="#b5b5b5", lw=0.8, label="views' HE-CDFs"),
          Line2D([], [], color=cd, lw=0.8, label="detach: per-view curves"),
          Line2D([], [], color=cr, lw=0.8, alpha=0.6, label=r"rung2id: $F(\min(1,\,2^{s_k}x))$"),
          Line2D([], [], color=cr, lw=2.0, label="rung2id: shared F")]
    fig.legend(handles=hs, loc="outside upper center", ncols=4, handlelength=1.6)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


def fig_dose_scenes(ctx, plt, widths):
    """A01 redrawn: E9's dose response per scene and pooled, bm PSNR mean ± sd over seeds 0-2, detach, rung2 and
    rung2id on LOM, ±1, ±2. C2: every per-seed value against vexp2/summary's three_point_bm."""
    key, n, names = "dose_scenes", rs.Numbers(), {}
    vx = ctx.J("vexp2/summary")
    sets, arms = ["LOM", "±1", "±2"], ["detach", "rung2", "rung2id"]
    groups = ft.SCENES + ["pooled"]
    ps = {}
    for g in groups:
        for a in arms:
            for s in sets:
                x = per_seed(ctx, s, a, "psnr_gtmean", g)
                for i, v in enumerate(vx["three_point_bm"][g][a][s]):
                    ctx.cmp(key, f"{g} {a} {s} seed {i}", x[i], v)
                ps[(g, a, s)] = x
    src = "results/vexp2/summary/numbers.json"
    for g in ("buu", "sofa"):
        for s in ("LOM", "±2"):
            v = ps[(g, "detach", s)].mean()
            names[f"detach_{g}_{s}"] = n.add(f"{v:.2f}", v, src, f"three_point_bm/{g}/detach/{s}, mean")
    fig, axes = plt.subplots(2, 3, figsize=(widths["full"], 4.2))
    xs = np.arange(3)
    off = {"detach": -0.08, "rung2": 0.0, "rung2id": 0.08}
    for ax, g, letter in zip(axes.flat, groups, "abcdef"):
        for a in arms:
            st = rs.model_style(a)
            m = np.array([ps[(g, a, s)].mean() for s in sets])
            sd = np.array([ps[(g, a, s)].std(ddof=1) for s in sets])
            ax.errorbar(xs + off[a], m, yerr=sd, fmt="none", ecolor=st["color"], elinewidth=0.7, capsize=2,
                        capthick=0.7, zorder=2)
            ax.plot(xs + off[a], m, zorder=3, lw=1.0, **{k: v for k, v in st.items() if k != "markersize"},
                    markersize=3.6)
        ax.set_xticks(xs, ["LOM", "±1", "±2"])
        ax.set_xlim(-0.35, 2.35)
        ax.grid(True, axis="y", color=rs.GRID, lw=0.4)
        rs.panel_letter(ax, letter, g)
    for ax in axes[:, 0]:
        ax.set_ylabel("bm PSNR (dB)")
    hs = [legend_handle(rs.model_style(a), rs.legend_name(a)) for a in arms]
    fig.legend(handles=hs, loc="outside upper center", ncols=3, **MARKER_LEGEND)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


ZONE_ARMS = (("rung3", "rung3", 1), ("rung3b", "rung3b", 3), ("rung3bt", "rung3b", 2))  # variant, root, NONMODEL index
ZONE_LS = ("--", "-")
ZONE_XMAX = 0.3  # (a), (b): the gained levels where the curves differ; beyond it they agree within names['tail']  # zone 0 (shadow) dashed, zone 1 (lit) solid: rung3.build_zones stacks [1 − w_lit, w_lit]


def fig_zone_curves(ctx, plt, widths):
    """Rung 3's and Rung 3b's zone curves, LOM, seed 0, step 10k, one row per scene: (a) rung3's F_sh and F_lit,
    (b) rung3b's F_sh and F_lit and rung3bt's tied curve, each against rung2id's F; (c) the middle training view's
    zone targets, M6's (rung3) and anchored (rung3b), with rung2id's global target T = hist_target(HE-CDF).
    C2 (stop if not): each npz's curves equal its rung2_state.json; rung3b's targets equal rung3's raised to the
    stored betas; the views, s_init and zone shares agree across the arms; rung3bt's two curves are one."""
    import rung2
    import torch
    key, n, names = "zone_curves", rs.Numbers(), {}
    runs = ctx.runs()
    z, sep, betas, tail = {}, {"rung3": [], "rung3b": []}, [], []
    for sc in ft.SCENES:
        dirs = {"rung2id": runs[("LOM", "rung2id")][(sc, 0)]["dir"],
                **{a: RESULTS / root / f"{sc}_{a}_seed0" for a, root, _ in ZONE_ARMS}}
        zs = {}
        for a, d in dirs.items():
            p, sp = d / "diagnostics" / "curves_step10000.npz", d / "diagnostics" / "rung2_state.json"
            ctx.inputs.update({p, sp})
            zz = np.load(p)
            zs[a] = {k: zz[k] for k in zz.files}
            st = json.loads(sp.read_text(encoding="utf-8"))
            if int(zs[a]["step"]) != 10000 or st["step"] != 10000:
                raise SystemExit(f"[{key}] {sc} {a}: not step 10k")
            got = zs[a]["curve_global"] if a == "rung2id" else zs[a]["curve_global_zones"]
            want = np.array(st["F_grid"] if a == "rung2id" else st["F_grid_zones"])
            ctx.cmp(key, f"{sc} {a}: npz curves = rung2_state.json", float(np.abs(got - want).max()), 0.0)
            if a != "rung2id":
                want_c = "tied" if a == "rung3bt" else "free"
                if st.get("curves", "free") != want_c or (st.get("target", "zone") == "anchored") != (a != "rung3"):
                    raise SystemExit(f"[{key}] {sc} {a}: rung2_state.json says curves {st.get('curves')}, "
                                     f"target {st.get('target')}")
        vn = [str(v) for v in zs["rung2id"]["view_names"]]
        for a in zs:
            if [str(v) for v in zs[a]["view_names"]] != vn:
                raise SystemExit(f"[{key}] {sc} {a}: the views differ from rung2id's")
            ctx.cmp(key, f"{sc} {a}: s_init = rung2id's", float(np.abs(zs[a]["s_init"] - zs["rung2id"]["s_init"]).max()),
                    0.0)
        for a in ("rung3b", "rung3bt"):
            ctx.cmp(key, f"{sc} {a}: zone shares = rung3's",
                    float(np.abs(zs[a]["zone_shares"] - zs["rung3"]["zone_shares"]).max()), 0.0)
            d_anc = float(np.abs(zs[a]["zone_targets"] - zs["rung3"]["zone_targets"].astype(np.float64)
                                 ** zs[a]["zone_betas"][:, :, None]).max())
            if d_anc > 1e-6:
                raise SystemExit(f"[{key}] {sc} {a}: the targets are not rung3's raised to the betas ({d_anc:.2e})")
        tied = zs["rung3bt"]["curve_global_zones"]
        ctx.cmp(key, f"{sc} rung3bt: one curve", float(np.abs(tied[1] - tied[0]).max()), 0.0)
        for a in sep:
            g = zs[a]["curve_global_zones"]
            sep[a].append(float(np.abs(g[1] - g[0]).max()))
        betas.append(zs["rung3b"]["zone_betas"])
        allc = np.vstack([zs["rung2id"]["curve_global"][None]] + [zs[a]["curve_global_zones"] for a, _, _ in ZONE_ARMS])
        tail.append(float(np.ptp(allc[:, np.arange(255) / 254.0 >= ZONE_XMAX], axis=0).max()))
        k = len(vn) // 2  # diagnostics.py's middle example view (Rung 0's fixed rule)
        cdf = zs["rung2id"]["cdf_target"]
        t_glob = rung2.hist_target(torch.from_numpy(cdf[k:k + 1].astype(np.float32)))[0].numpy()
        xmax = min(1.0, 1.25 * float(np.argmax(cdf[k] >= 0.995)) / 254.0)
        z[sc] = {"zs": zs, "k": k, "view": vn[k], "t_glob": t_glob, "xmax": xmax}
    src3 = "results/rung3/<scene>_rung3_seed0/diagnostics/curves_step10000.npz"
    src3b = "results/rung3b/<scene>_rung3b_seed0/diagnostics/curves_step10000.npz"
    names["sep3"] = n.add(rng(sep["rung3"], 2), sep["rung3"], src3,
                          "max |curve_global_zones[1] − [0]| per scene (min–max)")
    names["sep3b"] = n.add(rng(sep["rung3b"], 2), sep["rung3b"], src3b,
                           "max |curve_global_zones[1] − [0]| per scene (min–max)")
    be = np.concatenate(betas)
    names["beta_sh"] = n.add(rng(be[:, 0], 2), be[:, 0].tolist(), src3b, "zone_betas[:, 0], every view and scene (min–max)")
    names["beta_lit"] = n.add(rng(be[:, 1], 2), be[:, 1].tolist(), src3b, "zone_betas[:, 1], every view and scene (min–max)")
    if not (be[:, 0].min() > 1.0 > be[:, 1].max()):
        raise SystemExit(f"[{key}] the caption says the shadow target is lowered and the lit one raised")
    names["views"] = n.add(", ".join(f"{sc} {z[sc]['view']}" for sc in ft.SCENES), None,
                           "diagnostics/curves_step10000.npz", "view_names[N // 2] per scene")
    names["xmax"] = n.add("1.25", 1.25, "Luminance-GS/examples/rung2_analyze.py",
                          "fig6_curves: x limit = 1.25 × the highest level where a view's HE-CDF reaches 0.995")
    n.add("0.995", 0.995, "Luminance-GS/examples/rung2_analyze.py", "fig6_curves: cdf >= 0.995")
    names["gx"] = n.add(f"{ZONE_XMAX}", ZONE_XMAX, "Luminance-GS/examples/report_print_figures.py", "ZONE_XMAX")
    names["tail"] = n.add(f"{max(tail):.3f}", max(tail), src3 + ", " + src3b,
                          f"max spread of the five curves at gained levels >= {ZONE_XMAX}, over scenes")

    from matplotlib.lines import Line2D
    sty = {a: rs.nonmodel_style(i, a)["color"] for a, _, i in ZONE_ARMS}
    c_id = rs.model_style("rung2id")["color"]
    fig, axes = plt.subplots(len(ft.SCENES), 3, figsize=(widths["full"], 7.8), sharex="col", sharey=True)
    x = np.arange(255) / 254.0
    for r, sc in enumerate(ft.SCENES):
        zs = z[sc]["zs"]
        for c, arms in enumerate((("rung3",), ("rung3b", "rung3bt"))):
            ax = axes[r, c]
            ax.plot(x, zs["rung2id"]["curve_global"], color=c_id, lw=1.0, zorder=2)
            for a in arms:
                g = zs[a]["curve_global_zones"]
                if a == "rung3bt":
                    ax.plot(x, g[0], color=sty[a], lw=1.0, linestyle="-.", zorder=3)
                else:
                    for m in (0, 1):
                        ax.plot(x, g[m], color=sty[a], lw=1.0, linestyle=ZONE_LS[m], zorder=4)
            ax.set_xlim(0, ZONE_XMAX)
            ax.set_xticks([0, 0.1, 0.2])
        ax = axes[r, 2]
        k = z[sc]["k"]
        ax.plot(x, z[sc]["t_glob"], color=c_id, lw=1.0, zorder=2)
        for a in ("rung3", "rung3b"):
            for m in (0, 1):
                ax.plot(x, zs[a]["zone_targets"][k, m], color=sty[a], lw=1.0, linestyle=ZONE_LS[m], zorder=3)
        ax.set_xlim(0, z[sc]["xmax"])
        ax.text(0.97, 0.05, f"view {z[sc]['view']}", transform=ax.transAxes, ha="right", va="bottom",
                fontsize=rs.TICK_PT, color=rs.INK2)
        axes[r, 0].set_ylabel(f"{sc}\noutput")
        for ax in axes[r]:
            ax.set_ylim(0, 1.02)
            ax.grid(True, color=rs.GRID, lw=0.4)
    for ax, letter, head in zip(axes[0], "abc", ("rung3: learned curves", "rung3b and rung3bt",
                                                 "zone targets, middle view")):
        rs.panel_letter(ax, letter, head)
    axes[-1, 0].set_xlabel(r"gained level $\min(1,\,2^{s_k}x)$")
    axes[-1, 1].set_xlabel(r"gained level $\min(1,\,2^{s_k}x)$")
    axes[-1, 2].set_xlabel("photo level x")
    h_core = [Line2D([], [], color=c_id, lw=1.0, label="rung2id")]
    h_non = [Line2D([], [], color=sty["rung3"], lw=1.0, label="rung3"),
             Line2D([], [], color=sty["rung3b"], lw=1.0, label="rung3b"),
             Line2D([], [], color=sty["rung3bt"], lw=1.0, linestyle="-.", label="rung3bt (tied)"),
             Line2D([], [], color=rs.NONMODEL[0]["color"], lw=1.0, linestyle=ZONE_LS[1], label="lit zone"),
             Line2D([], [], color=rs.NONMODEL[0]["color"], lw=1.0, linestyle=ZONE_LS[0], label="shadow zone")]
    fig.legend(handles=h_non, loc="outside upper center", ncols=5, handlelength=2.2)
    axes[0, 0].legend(handles=h_core, loc="lower right", handlelength=2.2)  # the core model's own legend (C8)
    return {"fig": fig, "kind": "chart", "numbers": n, "names": names}


def fig_stills_scene(ctx, plt, widths, scene):
    """Every test view of one scene, seed 0: input (×4 for display) | official | detach | rung2 | rung2id | GT, as
    rendered, each render with that view's PSNR / bm PSNR. Data: final_figures.scene_views with its PNG check."""
    import build_vexp as bv
    import final_figures as ff
    key, n, names = f"stills_all_{scene}", rs.Numbers(), {}
    labels, views, checks = ctx.memo(f"{scene}_views", lambda: ff.scene_views(scene, ff.MAIN))
    bad = [c for c in checks if not c["pass"]]
    if bad or labels != list(ff.MAIN):
        raise SystemExit(f"[{key}] the PNG check failed or a model is missing: {bad or labels}")
    for m in labels:
        rd = ff.run_dir(scene, m, ff.MAIN)
        ctx.inputs |= {rd / "rescore" / "val_metrics.csv", rd / "cfg.json"}
        ctx.inputs |= {rd / "renders" / f"val_{v['i']:04d}_enh.png" for v in views}
    src = f"results/<run>/rescore/val_metrics.csv ({scene}, seed 0)"
    for v in views:
        for m in labels:
            p, b = v["labels"][m]
            n.add(f"{p:.2f}", p, src.replace("<run>", m), f"view {v['name']}/psnr")
            n.add(f"{b:.2f}", b, src.replace("<run>", m), f"view {v['name']}/psnr_gtmean")
    names["n_views"] = n.add(str(len(views)), len(views), f"final_figures.scene_views(\"{scene}\")", "test views")
    names["views"] = ", ".join(v["name"] for v in views)
    n.add(names["views"], None, f"final_figures.scene_views(\"{scene}\")", "the test views' file names")
    names["gain"] = n.add(f"{bv.PREVIEW_DISPLAY_GAIN:g}", bv.PREVIEW_DISPLAY_GAIN, "Luminance-GS/examples/build_vexp.py",
                          "PREVIEW_DISPLAY_GAIN")
    names["tol"] = n.add(f"{ff.PNG_TOL:g}", ff.PNG_TOL, "Luminance-GS/examples/final_figures.py", "PNG_TOL")
    best = {m: sum(v["labels"][m][1] >= max(v["labels"][q][1] for q in labels) for v in views) for m in labels}
    names["best_rung2id"] = n.add(str(best["rung2id"]), best["rung2id"], src, "views where rung2id's bm PSNR is the "
                                  "highest of the four")

    h_img, w_img = views[0]["gt"].shape[:2]
    W, left, gap, head, lab, rgap = widths["full"], 0.2, 0.04, 0.2, 0.15, 0.04
    ncol = len(labels) + 2
    pw = (W - left - gap * (ncol - 1)) / ncol
    ph = pw * h_img / w_img
    H = head + len(views) * (ph + lab) + (len(views) - 1) * rgap + 0.02
    fig = fixed_figure(plt, (W, H))
    heads = [f"input (×{names['gain']})"] + labels + ["ground truth"]
    for j, t in enumerate(heads):
        fig.text((left + j * (pw + gap) + pw / 2) / W, (H - head / 2) / H, t, ha="center", va="center",
                 fontsize=rs.TICK_PT)
    for i, v in enumerate(views):
        top = H - head - i * (ph + lab + rgap)
        inp = np.clip(v["input"].astype(np.float64) * bv.PREVIEW_DISPLAY_GAIN, 0, 255).astype(np.uint8)
        imgs = [(inp, None)] + [(v["renders"][m], m) for m in labels] + [(v["gt"], None)]
        for j, (img, m) in enumerate(imgs):
            x0 = left + j * (pw + gap)
            ax = fig.add_axes([x0 / W, (top - ph) / H, pw / W, ph / H])
            ax.imshow(img, interpolation="none")
            ax.set_axis_off()
            if m:
                p, b = v["labels"][m]
                fig.text((x0 + pw / 2) / W, (top - ph - 0.02) / H, f"{p:.2f} / {b:.2f}", ha="center", va="top",
                         fontsize=rs.TICK_PT)
        fig.text(left / 2 / W, (top - ph / 2) / H, Path(v["name"]).stem, rotation=90, ha="center", va="center",
                 fontsize=rs.TICK_PT)
    worst = max(c["abs_d"] for c in checks)
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names,
            "checks": {"png_check": {"views": len(checks), "max_abs_d_db": worst, "tol_db": ff.PNG_TOL,
                                     "result": "pass"}}}


def stills_builder(scene):
    return lambda ctx, plt, widths: fig_stills_scene(ctx, plt, widths, scene)


V1C = RESULTS / "final_figures" / "v1c"
TILE_W, TILE_H, HEAD_H = 499, 374, 34   # render_3d's frame: a 34 px label strip (_header) over a 499 × 374 frame


def keyframe_tiles(ctx, name, n_rows, n_cols):
    """Cut V1c's keyframe sheet into its frames (render_3d.mode_v1c: each row = a 34 px header strip, then the
    frames side by side). Checks: the sheet's size; every header strip is mostly white (text only); no frame row is."""
    from PIL import Image
    p = V1C / name
    ctx.inputs.add(p)
    a = np.asarray(Image.open(p).convert("RGB"))
    if a.shape[:2] != (n_rows * (HEAD_H + TILE_H), n_cols * TILE_W):
        raise SystemExit(f"[keyframes] {name}: size {a.shape[:2]}, not {n_rows} × {n_cols} frames")
    tiles = {}
    for r in range(n_rows):
        y0 = r * (HEAD_H + TILE_H)
        strip = a[y0:y0 + HEAD_H]
        if (strip.min(axis=2) >= 245).mean() < 0.9:
            raise SystemExit(f"[keyframes] {name}: row {r}'s header strip is not white")
        fr = a[y0 + HEAD_H:y0 + HEAD_H + TILE_H]
        if ((fr.min(axis=2) >= 250).mean(axis=1) > 0.98).any():
            raise SystemExit(f"[keyframes] {name}: a white row inside frame row {r} (geometry off)")
        for c in range(n_cols):
            tiles[(r, c)] = fr[:, c * TILE_W:(c + 1) * TILE_W]
    return tiles, rs.sha256_file(p)


def v1c_paths(ctx):
    p = V1C / "paths.json"
    ctx.inputs.add(p)
    return json.loads(p.read_text(encoding="utf-8"))["bike"]


def keyframe_grid(plt, widths, tiles, rows, cols, col_heads, row_heads):
    W, left, gap, head = widths["full"], 0.42, 0.04, 0.2
    pw = (W - left - gap * (len(cols) - 1)) / len(cols)
    ph = pw * TILE_H / TILE_W
    H = head + len(rows) * ph + (len(rows) - 1) * gap
    fig = fixed_figure(plt, (W, H))
    for j, t in enumerate(col_heads):
        fig.text((left + j * (pw + gap) + pw / 2) / W, (H - head / 2) / H, t, ha="center", va="center",
                 fontsize=rs.TICK_PT)
    for i, (r, rh) in enumerate(zip(rows, row_heads)):
        top = H - head - i * (ph + gap)
        for j, c in enumerate(cols):
            ax = fig.add_axes([(left + j * (pw + gap)) / W, (top - ph) / H, pw / W, ph / H])
            ax.imshow(tiles[r(c)] if callable(r) else tiles[(r, c)], interpolation="none")
            ax.set_axis_off()
        fig.text(left / 2 / W, (top - ph / 2) / H, rh, rotation=90, ha="center", va="center", fontsize=rs.TICK_PT)
    return fig


def fig_keyframes_rung2id(ctx, plt, widths):
    """F15 recomposed: bike rung2id, seed 0, path P1: four keyframes (rows) of the dark render × the display gain,
    the enhanced render and the depth, cut from V1c's sheet (sha256 recorded) without its baked-in labels."""
    key, n, names = "keyframes_rung2id", rs.Numbers(), {}
    tiles, sha = keyframe_tiles(ctx, "bike_rung2id_P1_keyframes.png", 4, 3)
    P = v1c_paths(ctx)
    nf = int(P["P1"]["n_frames"])
    idx = np.linspace(0, nf - 1, 4).round().astype(int)   # render_3d.keyframes_png's rule
    src = "results/final_figures/v1c/paths.json"
    names["gain"] = n.add(f"{P['display']['dark_gain']:.1f}", P["display"]["dark_gain"], src, "bike/display/dark_gain")
    names["nf"] = n.add(str(nf), nf, src, "bike/P1/n_frames")
    names["ncam"] = n.add(str(P["P1"]["n_cameras"]), P["P1"]["n_cameras"], src, "bike/P1/n_cameras")
    names["span"] = n.add(f"{P['P1']['azimuth_span_deg']:.0f}°", P["P1"]["azimuth_span_deg"], src,
                          "bike/P1/azimuth_span_deg")
    names["frames"] = n.add(", ".join(str(i + 1) for i in idx), [int(i) for i in idx],
                            "render_3d.keyframes_png", "linspace(0, n_frames − 1, 4), counted from 1")
    names["lo"] = n.add(f"{P['display']['depth_lo']:.2f}", P["display"]["depth_lo"], src, "bike/display/depth_lo")
    names["hi"] = n.add(f"{P['display']['depth_hi']:.2f}", P["display"]["depth_hi"], src, "bike/display/depth_hi")
    names["sha"] = n.add(sha[:16], None, "results/final_figures/v1c/bike_rung2id_P1_keyframes.png", "sha256, first 16")
    fig = keyframe_grid(plt, widths, tiles, range(4), range(3),
                        [f"dark render × {names['gain']}", "enhanced render (rung2id)", "depth"],
                        [f"frame {i + 1}" for i in idx])
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names, "checks": {"source_sha256": sha}}


def fig_keyframes_compare(ctx, plt, widths):
    """F16 recomposed: bike, seed 0, path P1, three keyframes (rows) of the four core models' enhanced renders
    (columns), cut from V1c's 2 × 2 sheet (sha256 recorded) without its baked-in labels."""
    import final_figures as ff
    key, n, names = "keyframes_compare", rs.Numbers(), {}
    tiles, sha = keyframe_tiles(ctx, "bike_compare_P1_keyframes.png", 6, 2)
    P = v1c_paths(ctx)
    nf = int(P["P1"]["n_frames"])
    idx = np.linspace(0, nf - 1, 3).round().astype(int)
    models = list(ff.MAIN)
    src = "results/final_figures/v1c/paths.json"
    names["nf"] = n.add(str(nf), nf, src, "bike/P1/n_frames")
    names["frames"] = n.add(", ".join(str(i + 1) for i in idx), [int(i) for i in idx],
                            "render_3d.keyframes_png", "linspace(0, n_frames − 1, 3), counted from 1")
    names["sha"] = n.add(sha[:16], None, "results/final_figures/v1c/bike_compare_P1_keyframes.png", "sha256, first 16")
    # the sheet: per keyframe, row 1 = models 1-2, row 2 = models 3-4 (render_3d.mode_v1c)
    fig = keyframe_grid(plt, widths, tiles, [lambda c, k=k: (2 * k + c // 2, c % 2) for k in range(3)], range(4),
                        models, [f"frame {i + 1}" for i in idx])
    return {"fig": fig, "kind": "photo", "numbers": n, "names": names, "checks": {"source_sha256": sha}}


BUILDERS = {"dose": fig_dose, "params_quality": fig_params_quality, "h1_lom": fig_h1_lom, "h2_2x2": fig_h2_2x2,
            "hue_bike": fig_hue_bike, "rung3_decomp": fig_rung3_decomp, "rung3_contrast": fig_rung3_contrast,
            "stills_bike": fig_stills_bike, "gaussians": fig_gaussians, "scorecard": fig_scorecard,
            "training_step": fig_training_step, "curves_bike": fig_curves_bike, "vexp_examples": fig_vexp_examples,
            "roadmap": fig_roadmap, "method_overview": fig_method_overview, "official_curves": fig_official_curves,
            "pc1_brightness": fig_pc1_brightness, "rung05_effects": fig_rung05_effects, "hue_flip": fig_hue_flip,
            "m1_varying": fig_m1_varying, "teaser": fig_teaser, "background": fig_background, "oracle": fig_oracle,
            "enhancer_pilot": fig_enhancer_pilot, "rung05_all": fig_rung05_all, "leak_scenes": fig_leak_scenes,
            "s_recovery": fig_s_recovery, "sofa_curves": fig_sofa_curves, "dose_scenes": fig_dose_scenes, "zone_curves": fig_zone_curves,
            "keyframes_rung2id": fig_keyframes_rung2id, "keyframes_compare": fig_keyframes_compare,
            **{f"stills_all_{sc}": stills_builder(sc) for sc in ("buu", "chair", "sofa", "bike", "shrub")}}


# ------------------------------------------------------------------ words: placeholders, LaTeX
def resolve(text, md=True):
    import report_tables as rt
    tnum = {k: rs.roman(i + 1) for i, k in enumerate(rt.ORDER)}  # body, then the appendix

    def sub(m):
        kind, k = m.group(1), m.group(2)
        if kind == "fig":
            if k not in NUMBER:
                raise KeyError(f"[[fig:{k}]]: not in FIGURES")
            return f"Fig. {NUMBER[k]}" if md else f"Fig.~\\ref{{fig:{k}}}"
        if k not in tnum:
            raise KeyError(f"[[tab:{k}]]: not in report_tables.TABLES")
        return f"Table {tnum[k]}" if md else f"Table~\\ref{{tab:{k}}}"
    return rs.PLACEHOLDER_RE.sub(sub, text)


def md_to_tex(text):
    """Caption Markdown -> LaTeX: `code` -> \\texttt{code}, placeholders -> \\ref, specials escaped."""
    parts = re.split(r"(`[^`]*`|\[\[(?:fig|tab):[a-z0-9_]+\]\])", text)
    out = []
    for p in parts:
        if p.startswith("`"):
            out.append("\\texttt{" + ft.tex_escape(p[1:-1]) + "}")
        elif p.startswith("[["):
            out.append(resolve(p, md=False))
        else:
            out.append(ft.tex_escape(p).replace("↑", "$\\uparrow$").replace("↓", "$\\downarrow$")
                       .replace("†", "\\dag{}"))
    return "".join(out)


# ------------------------------------------------------------------ build one figure, with its checks
def build(key, ctx, widths):
    probs, checks = [], {}
    renders = []
    for attempt in range(2):  # C7: the figure is built and rendered twice; the bytes must match
        with rs.style() as plt:
            res = BUILDERS[key](ctx, plt, widths)
            fig = res["fig"]
            c4, min_pt = rs.legibility(fig, widths[WIDTH_KEY[key]])  # both builds draw once before saving (C7)
            if attempt == 0:
                checks["C4_legibility"] = {"problems": c4, "min_pt": min_pt,
                                           "size_in": [round(v, 3) for v in fig.get_size_inches()]}
                probs += [f"C4 {p}" for p in c4]
                c8 = rs.legend_mix(fig)
                checks["C8_legend_mix"] = c8 or "pass"
                probs += [f"C8 {p}" for p in c8]
                fig_text = " ".join(t.get_text() for t in rs.drawn_texts(fig))
                c6 = rs.british_hits(fig_text)
                pdf_b, png_b = rs.render(fig, res["kind"])
                first = res
            else:
                pdf_b, png_b = rs.render(fig, res["kind"])
            renders.append((pdf_b, png_b))
            plt.close(fig)
    same = renders[0] == renders[1]
    checks["C7_determinism"] = "pass" if same else "FAIL"
    if not same:
        probs.append("C7 two builds give different bytes")
    c5, fonts = rs.pdf_fonts(renders[0][0])
    checks["C5_fonts"] = {"problems": c5, "fonts": fonts}
    probs += [f"C5 {p}" for p in c5]

    words = rc.FIG_CAPTIONS[key](first["names"])
    all_text = " ".join([words["caption"], words["does"], *words["say"], *words["limits"]])
    left = rs.unregistered_numbers(all_text, first["numbers"].texts(), rc.STRUCTURAL)
    checks["C3_captions"] = {"unregistered": left, "numbers": len(first["numbers"].items)}
    probs += [f"C3 number not from a source: {x}" for x in left]
    c6 += rs.british_hits(all_text)
    checks["C6_spelling"] = c6 or "pass"
    probs += [f"C6 British spelling: {x}" for x in c6]
    n_words = len(resolve(words["caption"]).split())
    checks["caption_words"] = n_words
    if not 40 <= n_words <= 110:
        checks["caption_words_warn"] = f"{n_words} words (plan 4.5: 40-110)"
    for x in re.findall(r"\[\[(?:fig|tab):[a-z0-9_]+\]\]", all_text):
        try:
            resolve(x)
        except KeyError as e:
            probs.append(f"C9 {e}")
    checks.update(first.get("checks", {}))       # a builder's own checks (the PNG check, checkpoint counts, …)
    probs += first.get("problems", [])
    return {"key": key, "pdf": renders[0][0], "png": renders[0][1], "words": words, "numbers": first["numbers"],
            "checks": checks, "problems": probs, "kind": first["kind"]}


# ------------------------------------------------------------------ assembly
def rel(p):
    return Path(p).resolve().relative_to(REPO).as_posix()


def fig_files(key):
    stem = f"{'appendix' if FIG_BATCH[key] == 'E' else 'body'}/{NUMBER[key]:02d}_{key}"
    return f"{stem}.pdf", f"{stem}.png"


def write_bytes(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as f:
        f.write(b)


def write_text(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def captions_md(parts, width_in):
    out = ["# Report figures: captions and talking points (M8)", "",
           "Generated by `Luminance-GS/examples/report_print_figures.py`; a rerun overwrites this file. Every number "
           "below is read from the file named under \"Numbers used\" (check C3), and every figure is drawn at its "
           f"print size (full width {width_in:g} in).", "",
           "## How to use it", "",
           "- **Word:** References → Insert Caption, with a new label \"Fig.\" (Word's default label is "
           "\"Figure\"). Paste the caption text after the number. Insert the PNG (or the PDF) at 100%.",
           "- **LaTeX:** use `figures.tex`; IEEEtran prints \"Fig. N.\" itself.",
           "- Code names are in backticks here and in `\\texttt{}` in `figures.tex`; give the readable name at the "
           "first mention.", "",
           "## Name glossary", "", "| Code name | Readable name |", "|---|---|"]
    out += [f"| `{k}` | {v} |" for k, v in rs.GLOSSARY.items()]
    out += ["", "## Figures", "", "| Fig. | Key | Section | Width | Files | Status |", "|---|---|---|---|---|---|"]
    for k, sec, batch, w in FIGURES:
        if k in parts:
            pdf, png = fig_files(k)
            out.append(f"| {NUMBER[k]} | `{k}` | {sec} | {w} | `{pdf}`, `.png` | built |")
        else:
            out.append(f"| {NUMBER[k]} | `{k}` | {sec} | {w} | — | not built yet (batch {batch}) |")
    for k, sec, _, w in FIGURES:
        if k not in parts:
            continue
        p = parts[k]
        pdf, png = fig_files(k)
        wd = {"full": "full width", "2/3": "two-thirds width", "half": "half width"}[w]
        out += ["", "---", "", f"#### Fig. {NUMBER[k]}: `{k}` · Section {sec} · {wd}", "",
                f"**Files:** `{pdf}`, `{png}`", "",
                f"**Caption:** Fig. {NUMBER[k]}. {resolve(p['words']['caption'])}", "",
                f"**What the caption does:** {resolve(p['words']['does'])}", "",
                "**What to say about it in the text:**", ""]
        out += [f"- {resolve(s)}" for s in p["words"]["say"]]
        out += ["", "**Numbers used:**", ""]
        seen = set()
        for x in p["numbers"]:
            tag = (x["text"], x["key"])
            if tag in seen:
                continue
            seen.add(tag)
            v = x["value"]
            val = "" if v is None or isinstance(v, (list, tuple)) else f" (= {v:.6g})"
            out.append(f"- {x['text']}{val}: `{x['source']}`, `{x['key']}`")
        out += ["", "**Limits:**", ""] + [f"- {resolve(s)}" for s in p["words"]["limits"]]
    return "\n".join(out) + "\n"


def figures_tex(parts, width_in):
    out = ["% Generated by Luminance-GS/examples/report_print_figures.py (M8); a rerun overwrites it.",
           "% Needs \\usepackage{graphicx}. Paths are relative to Luminance-GS/results/final_figures/print/.",
           f"% Figures are drawn at their print size for a {width_in:g} in text width.", ""]
    for k, _, _, w in FIGURES:
        if k not in parts:
            continue
        pdf, _ = fig_files(k)
        frac = rs.WIDTHS[w] / rs.TEXT_WIDTH_IN
        out += ["\\begin{figure}[!t]", "\\centering", f"\\includegraphics[width={frac:.3f}\\textwidth]{{{pdf}}}",
                f"\\caption{{{md_to_tex(parts[k]['words']['caption'])}}}", f"\\label{{fig:{k}}}", "\\end{figure}", ""]
    return "\n".join(out)


def contact_sheet(out, parts, widths):
    """Every built figure at its print size on US Letter pages (1 in margins), for a review at 100% zoom. The
    600 dpi chart PNGs are embedded at 300 dpi to keep the file small."""
    from matplotlib.backends.backend_pdf import PdfPages
    from PIL import Image
    buf = io.BytesIO()
    with rs.style() as plt:
        with PdfPages(buf, metadata={"CreationDate": None, "ModDate": None}) as pdf:
            page, y = None, None
            for k, _, _, w in FIGURES:
                if k not in parts:
                    continue
                img = Image.open(out / fig_files(k)[1]).convert("RGB")
                wi, hi = img.size[0] / rs.CHART_DPI, img.size[1] / rs.CHART_DPI
                if parts[k]["kind"] == "photo":
                    wi, hi = img.size[0] / rs.PHOTO_DPI, img.size[1] / rs.PHOTO_DPI
                else:
                    img = img.resize((round(wi * 300), round(hi * 300)), Image.LANCZOS)
                need = hi + 0.45
                if page is None or y - need < 1.0:
                    if page is not None:
                        pdf.savefig(page)
                        plt.close(page)
                    page = fixed_figure(plt, (8.5, 11))
                    y = 10.0
                ax = page.add_axes([1.0 / 8.5, (y - hi) / 11, wi / 8.5, hi / 11])
                ax.imshow(np.asarray(img), interpolation="none")
                ax.set_axis_off()
                page.text(1.0 / 8.5, (y - hi - 0.22) / 11, f"Fig. {NUMBER[k]}: {k} ({w} width, {wi:.2f} × "
                          f"{hi:.2f} in)", fontsize=rs.LABEL_PT, va="bottom")
                y -= need + 0.25
            if page is not None:
                pdf.savefig(page)
                plt.close(page)
    return buf.getvalue()


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", metavar="KEY")
    ap.add_argument("--batch", choices=list("ABCDE"))
    ap.add_argument("--appendix", action="store_true", help="the appendix figures (batch E)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--width", type=float, default=rs.TEXT_WIDTH_IN, help="text width in inches (default 6.5)")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()

    if a.list:
        for k, sec, batch, w in FIGURES:
            print(f"Fig. {NUMBER[k]:>2}  {k:<16} {sec:<6} batch {batch}  {w:<4}  "
                  f"{'builder ready' if k in BUILDERS else 'not built yet'}")
        return 0
    t0 = time.time()
    snap0 = rs.snapshot_finished()
    out = refuse_finished(a.out, "report_print_figures")
    if not (out == OUT.resolve() or (out.parent == OUT.parent.resolve() and out.name.startswith("print"))):
        raise SystemExit(f"[report_print_figures] refusing to write to {out}: only results/final_figures/print*/")
    scale = a.width / rs.TEXT_WIDTH_IN
    widths = {k: v * scale for k, v in rs.WIDTHS.items()}

    if a.only:
        keys = a.only
    elif a.batch:
        keys = [k for k, _, b, _ in FIGURES if b == a.batch]
    elif a.appendix:
        keys = [k for k, _, b, _ in FIGURES if b == "E"]
    else:
        keys = [k for k, *_ in FIGURES]
    unknown = [k for k in keys if k not in NUMBER]
    if unknown:
        raise SystemExit(f"[report_print_figures] not in FIGURES: {unknown}")
    todo = [k for k in keys if k in BUILDERS]
    for k in keys:
        if k not in BUILDERS:
            print(f"[report_print_figures] Fig. {NUMBER[k]} {k}: not built yet")
    for k, sec, _, w in FIGURES:
        if not rs.section_ok(sec) or w not in rs.WIDTHS:
            raise SystemExit(f"[report_print_figures] {k}: section {sec} or width {w} unknown")

    ctx = Ctx()
    built = {}
    for k in todo:
        built[k] = build(k, ctx, widths)
        print(f"[report_print_figures] Fig. {NUMBER[k]} {k}: built; min text "
              f"{built[k]['checks']['C4_legibility']['min_pt']} pt, {built[k]['checks']['caption_words']} caption "
              "words")
    nums = [x for x in ctx.c2 if x["abs_diff"] is not None]
    worst = max((x["abs_diff"] for x in nums), default=0.0)
    bad2 = [x for x in ctx.c2 if not x["ok"]]
    print(f"[report_print_figures] C2: {len(ctx.c2)} comparisons with the summaries ({len(nums)} numbers, max |Δ| "
          f"{worst:.1e}; {len(ctx.c2) - len(nums)} printed values); {len(bad2)} differ")
    palette = rs.palette_report()
    problems = [f"{k}: {p}" for k in built for p in built[k]["problems"]]
    problems += [f"C2 {x['figure']} {x['what']}: {x['mine']!r} vs {x['theirs']!r}" for x in bad2]
    problems += [f"C8 palette: {p}" for p in palette["fails"]]
    if problems:
        raise SystemExit("[report_print_figures] checks failed; nothing written:\n  " + "\n  ".join(problems))

    # ---- write the built figures and their parts
    for k, b in built.items():
        pdf, png = fig_files(k)
        write_bytes(out / pdf, b["pdf"])
        write_bytes(out / png, b["png"])
        part = {"key": k, "number": NUMBER[k], "width": WIDTH_KEY[k], "kind": b["kind"], "files": [pdf, png],
                "words": b["words"], "numbers": b["numbers"].items, "checks": b["checks"],
                "built": time.strftime("%Y-%m-%d")}
        write_text(out / "parts" / f"{k}.json", json.dumps(part, indent=1, ensure_ascii=False, default=float))

    # ---- assemble everything built so far (this run and earlier ones), in the current FIGURES order
    parts, c9 = {}, []
    for p in sorted((out / "parts").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if d["key"] not in NUMBER:
            c9.append(f"{d['key']}: no longer in FIGURES (delete its files)")
            continue
        if d["number"] != NUMBER[d["key"]] or not all((out / f).exists() for f in d["files"]):
            c9.append(f"{d['key']}: built as Fig. {d['number']}, now Fig. {NUMBER[d['key']]}: rerun it")
            continue
        parts[d["key"]] = d
    write_text(out / "captions.md", captions_md(parts, a.width))
    write_text(out / "figures.tex", figures_tex(parts, a.width))
    write_bytes(out / "contact_sheet.pdf", contact_sheet(out, parts, widths))

    if not c9 and set(parts) == set(NUMBER):  # every figure is current: a renumbering leaves its old copies behind; remove them (only ours)
        current = {f for k in parts for f in fig_files(k)}
        stale = [p for sub in ("body", "appendix") for p in sorted((out / sub).glob("[0-9][0-9]_*.*"))
                 if p.suffix in (".png", ".pdf") and p.stem[3:] in NUMBER
                 and p.relative_to(out).as_posix() not in current]
        for p in stale:
            p.unlink()
        if stale:
            print(f"[report_print_figures] removed {len(stale)} copies left by a renumbering: "
                  f"{[p.name for p in stale]}")

    snap1 = rs.snapshot_finished()
    c1 = "pass" if snap1 == snap0 else "FAIL"
    if c1 != "pass":
        changed = sorted(set(snap0.items()) ^ set(snap1.items()))[:10]
        print(f"[report_print_figures] C1 FAILED: protected files changed during the run: {changed}")
    outputs = sorted(p for p in out.rglob("*") if p.is_file() and p.name not in ("manifest.json", "checks.json"))
    manifest = {
        "script": rel(__file__), "date": time.strftime("%Y-%m-%d %H:%M"),
        "settings": {"width_in": a.width, "legend_names": rs.LEGEND_NAMES, "matplotlib": matplotlib.__version__,
                     "numpy": np.__version__, "rc": {k: str(v) for k, v in rs.RC.items()}},
        "code_sha256": {f: rs.sha256_file(EXAMPLES / f) for f in
                        ["report_print_figures.py", "report_style.py", "report_captions.py", "report_tables.py"]
                        + REUSED if (EXAMPLES / f).exists()},
        "inputs_sha256": {rel(p): rs.sha256_file(p) for p in sorted(ctx.inputs, key=str)},
        "outputs_sha256": {p.relative_to(out).as_posix(): rs.sha256_file(p) for p in outputs},
    }
    checks = {
        "C1_protected_unchanged": {"result": c1, "files": len(snap0),
                                   "method": "size and mtime of every file in protected.FINISHED, before and after; "
                                             "sha256 of every input in manifest.json"},
        "C2_numbers": {"n": len(ctx.c2), "numbers": len(nums), "printed_values": len(ctx.c2) - len(nums),
                       "max_abs_diff": worst, "tol": TOL, "result": "pass"},
        "C8_palette": {k: v for k, v in palette.items() if k != "pairs"},
        "C9_numbering": c9 or "pass",
        "C10_look": "manual: Claude Code views every PNG at print size (recorded in the research log)",
        "figures": {k: parts[k]["checks"] for k in parts},
    }
    write_text(out / "manifest.json", json.dumps(manifest, indent=1, ensure_ascii=False))
    write_text(out / "checks.json", json.dumps(checks, indent=1, ensure_ascii=False, default=float))
    print(f"[report_print_figures] wrote {len(built)} figure(s); assembled {len(parts)} of {len(FIGURES)} into "
          f"{rel(out)} in {time.time() - t0:.0f} s; C1 {c1}; C9 {'pass' if not c9 else c9}")
    return 0 if c1 == "pass" and not c9 else 1


if __name__ == "__main__":
    sys.exit(main())
