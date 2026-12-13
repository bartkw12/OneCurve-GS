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
]
WIDTH_KEY = {k: w for k, _, _, w in FIGURES}
NUMBER = {k: i + 1 for i, (k, *_) in enumerate(FIGURES)}

# the existing scripts this one imports: their sha256 goes into the manifest (they must stay unchanged)
REUSED = ["final_tables.py", "rung2_ablation.py", "protected.py", "rung0_analyze.py", "rung2_analyze.py",
          "vexp_analyze.py", "paths.py"]


# ------------------------------------------------------------------ shared data, read once, every input recorded
class Ctx:
    def __init__(self):
        self.inputs = set()
        self.c2 = []          # check C2: (figure, what, mine, theirs, |Δ|)
        self._runs = None
        self._j = {}
        self._t2 = None

    def runs(self):
        """final_tables' T1 runs (its check 1 runs inside rung2_ablation.load_arm: flags, data, seed, steps)."""
        if self._runs is None:
            problems = []
            self._runs = ft.load_t1(problems)
            if problems:
                raise SystemExit("[report_print_figures] run checks failed:\n  " + "\n  ".join(problems))
            self.inputs |= {Path(p) for p in ft.INPUTS}
        return self._runs

    def J(self, rel):
        if rel not in self._j:
            p = RESULTS / rel / "numbers.json"
            self._j[rel] = json.loads(p.read_text(encoding="utf-8"))
            self.inputs.add(p)
        return self._j[rel]

    def t2(self, rid):
        if self._t2 is None:
            p = RESULTS / "final_tables" / "T2.csv"
            with open(p, encoding="utf-8-sig", newline="") as f:
                self._t2 = {r["ID"]: r for r in csv.DictReader(f)}
            self.inputs.add(p)
        return self._t2[rid]

    def cmp(self, fig, what, mine, theirs):
        d = abs(float(mine) - float(theirs))
        self.c2.append({"figure": fig, "what": what, "mine": float(mine), "theirs": float(theirs), "abs_diff": d})


def per_seed(ctx, label, model, key="psnr_gtmean", g="pooled"):
    return ft.per_seed(ctx.runs(), (label, model), key, g)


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


BUILDERS = {"dose": fig_dose}


# ------------------------------------------------------------------ words: placeholders, LaTeX
def resolve(text, md=True):
    import report_tables as rt
    tnum = {k: rs.roman(i + 1) for i, (k, *_) in enumerate(rt.TABLES)}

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
            if attempt == 0:
                c4, min_pt = rs.legibility(fig, widths[WIDTH_KEY[key]])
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
    return {"key": key, "pdf": renders[0][0], "png": renders[0][1], "words": words, "numbers": first["numbers"],
            "checks": checks, "problems": probs}


# ------------------------------------------------------------------ assembly
def rel(p):
    return Path(p).resolve().relative_to(REPO).as_posix()


def fig_files(key):
    stem = f"body/{NUMBER[key]:02d}_{key}"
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
            val = "" if x["value"] is None else f" (= {x['value']:.6g})"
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
                    page = plt.figure(figsize=(8.5, 11), layout="none")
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
    ap.add_argument("--appendix", action="store_true", help="the appendix figures (batch E; none built yet)")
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
        keys = []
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
    worst = max((x["abs_diff"] for x in ctx.c2), default=0.0)
    bad2 = [x for x in ctx.c2 if not x["abs_diff"] <= TOL]
    print(f"[report_print_figures] C2: {len(ctx.c2)} comparisons with the summaries, max |Δ| {worst:.1e}")
    palette = rs.palette_report()
    problems = [f"{k}: {p}" for k in built for p in built[k]["problems"]]
    problems += [f"C2 {x['figure']} {x['what']}: |Δ| {x['abs_diff']:.2e}" for x in bad2]
    problems += [f"C8 palette: {p}" for p in palette["fails"]]
    if problems:
        raise SystemExit("[report_print_figures] checks failed; nothing written:\n  " + "\n  ".join(problems))

    # ---- write the built figures and their parts
    for k, b in built.items():
        pdf, png = fig_files(k)
        write_bytes(out / pdf, b["pdf"])
        write_bytes(out / png, b["png"])
        part = {"key": k, "number": NUMBER[k], "width": WIDTH_KEY[k], "kind": "chart", "files": [pdf, png],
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
        "C2_numbers": {"n": len(ctx.c2), "max_abs_diff": worst, "tol": TOL, "result": "pass"},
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
