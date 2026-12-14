"""M8 (Implementation_guides/M8_figures_plan.md, section 7; section 12 wins where it differs): the report's tables
in IEEE form, with their titles, notes and talking points. CPU only; reads finished runs, the protected summaries
and report/paper_reported.csv, and writes only results/report_tables/ (a new folder).

    TABLES        the body order: a table's Roman number is its place in this list (the appendix continues)
    builders      one function per table: reads its data, checks it against its source (C11), registers every
                  number the words print (report_style.Numbers), and returns the rows
    words         report_captions.TABLE_TEXT (title, note, footnotes, talking points; no number typed there)

Outputs (results/report_tables/):
    body/NN_key.{tex,html,csv,md}  each table on its own (NN = its number, in Arabic, for sorting)
    parts/key.json                 one built table's words, numbers, sources and checks (assembled below)
    tables.tex, tables_preamble.tex  every built table as a LaTeX float, and the packages it needs
    tables_word.html               every built table styled as an IEEE table, for Word (open, copy, paste)
    table_captions.md              for Bart: per table, the title, notes, what they do, what to say, numbers, limits
    manifest.json, checks.json     sha256 of inputs, outputs and scripts; the checks (C1, C6, C7, C11-C17)

Run from Luminance-GS/examples:
    python report_tables.py --list
    python report_tables.py --only main
    python report_tables.py --selftest     # moves one run's value by 1e-6 in memory: C11 must fail; writes nothing
"""

import argparse
import csv
import html
import json
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

import final_tables as ft  # noqa: E402  (read-only: load_t1, build_t1, pm, tex_escape, MODELS, SET_NOTE, SLEPT)
import report_captions as rc  # noqa: E402
import report_style as rs  # noqa: E402
import rung2_ablation as ab  # noqa: E402  (read-only: STEPS)
from protected import refuse_finished  # noqa: E402
from rung2_analyze import OFFICIAL_CURVE_PARAMS, fnum  # noqa: E402

RESULTS, REPO = rs.RESULTS, rs.REPO
OUT = RESULTS / "report_tables"
PAPER = REPO / "report" / "paper_reported.csv"
TOL = 1e-9
FONT_PT = 8.0              # table text (Word; IEEEtran's \footnotesize)
TEXT_WIDTH_PT = 6.5 * 72   # 468 pt
TABCOLSEP = 6.0

# ------------------------------------------------------------------ the table order (plan 7.3; Bart 12.1: all)
# key, section, priority, batch
TABLES = [
    ("related_reported", "III", "opt", "TD"),
    ("diffs_key", "IV-B", "core", "TC"),
    ("reproduction", "IV-C", "core", "TC"),
    ("rung0_diag", "IV-D", "rec", "TC"),
    ("rung05_shares", "IV-E", "rec", "TC"),
    ("params", "V-F", "core", "TB"),
    ("variants", "V-G", "core", "TB"),
    ("hypotheses", "VI-A", "core", "TB"),
    ("datasets", "VI-B", "core", "TB"),
    ("training", "VI-C", "rec", "TB"),
    ("index", "VI-G", "rec", "TB"),
    ("main", "VII-A", "core", "TA"),
    ("scorecard", "VII-A", "core", "TA"),
    ("h1_checks", "VII-B", "core", "TA"),
    ("budget50k", "VII-B", "rec", "TA"),
    ("h2_scenes", "VII-C", "core", "TA"),
    ("ablations", "VII-D", "rec", "TA"),
    ("color_variants", "VII-E", "rec", "TA"),
    ("hue", "VII-E", "opt", "TA"),
    ("rung3", "VII-F", "core", "TA"),
    ("overexp", "VII-G", "rec", "TA"),
    ("oracle", "VIII", "rec", "TD"),
    ("enhancers", "X", "opt", "TD"),
    ("e10", "X", "rec", "TD"),
]
# appendix tables (batch TE): numbering continues after the body
APPENDIX = [
    ("diffs_full", "App. A"), ("variants_flags", "App. A"), ("main_scenes", "App. B"), ("main_no_shrub", "App. B"),
    ("scorecard_full_a", "App. C"), ("scorecard_full_b", "App. C"), ("t3t4_rest", "App. D"),
    ("dose_scenes", "App. D"), ("rung05_factorial", "App. D"), ("hyper_full", "App. F"), ("environment", "App. F"),
    ("release", "App. G"), ("prereg", "App. H"),
]
ORDER = [k for k, *_ in TABLES] + [k for k, _ in APPENDIX]
NUMBER = {k: i + 1 for i, k in enumerate(ORDER)}
SECTION = {**{k: s for k, s, *_ in TABLES}, **dict(APPENDIX)}
PRIORITY = {**{k: p for k, _, p, _ in TABLES}, **{k: "appendix" for k, _ in APPENDIX}}
BATCH = {**{k: b for k, _, _, b in TABLES}, **{k: "TE" for k, _ in APPENDIX}}
REUSED = ["final_tables.py", "rung2_ablation.py", "protected.py", "rung0_analyze.py", "rung2_analyze.py",
          "vexp_analyze.py", "paths.py"]


# ------------------------------------------------------------------ shared data
class Ctx:
    def __init__(self):
        self.inputs = set()
        self.c11 = []
        self.c13 = []
        self._runs = None
        self._j = {}
        self._t2 = None

    def runs(self):
        if self._runs is None:
            problems = []
            self._runs = ft.load_t1(problems)
            if problems:
                raise SystemExit("[report_tables] run checks failed:\n  " + "\n  ".join(problems))
            self.inputs |= {Path(p) for p in ft.INPUTS}
        return self._runs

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

    def verdict(self, table, rid, printed):
        """C13: a verdict or reading the table prints equals T2's, character for character."""
        want = self.t2(rid)["Verdict"]
        self.c13.append({"table": table, "id": rid, "printed": printed, "T2": want, "ok": printed == want})
        return printed

    def effects_csv(self, rel_):
        """A summary's effects.csv -> {(comparison, scene, metric): effect dict}; x_noise must be diff / noise."""
        out = {}
        for r in self.csv(rel_):
            e = {"diff": float(r["diff"]), "noise": float(r["noise"]), "x_noise": float(r["x_noise"]),
                 "real": r["real"] == "True"}
            if e["noise"] > 0 and (abs(e["x_noise"] - e["diff"] / e["noise"]) > 1e-9 * max(1.0, abs(e["x_noise"]))
                                   or e["real"] != (abs(e["diff"]) > 2 * e["noise"])):
                raise SystemExit(f"[report_tables] {rel_}: an effect row is inconsistent: {r}")
            out[(r["comparison"], r["scene"], r["metric"])] = e
        return out

    def cmp(self, table, what, mine, theirs):
        if isinstance(mine, str) or isinstance(theirs, str):
            ok = mine == theirs
            self.c11.append({"table": table, "what": what, "mine": mine, "theirs": theirs, "ok": ok, "abs_diff": None})
        else:
            d = abs(float(mine) - float(theirs))
            self.c11.append({"table": table, "what": what, "mine": float(mine), "theirs": float(theirs),
                             "ok": d <= TOL, "abs_diff": d})


# ------------------------------------------------------------------ the table model and its writers
class Col:
    """width: a wrapped column of that many points (LaTeX p{}, ragged right; HTML width); None: as wide as its text."""

    def __init__(self, head, align="c", code=False, foot=None, nd=None, width=None):
        self.head, self.align, self.code, self.foot, self.nd, self.width = head, align, code, foot, nd, width

    def spec(self):
        if self.width is None:
            return self.align
        return f">{{\\raggedright\\arraybackslash}}p{{{self.width:g}pt}}"


class RTable:
    """Columns, rows (a row is {"group": label} or {"cells": [...], "foot": {col: letter}}), and the words."""

    def __init__(self, key, cols, rows, words, numbers, sources):
        self.key, self.cols, self.rows, self.words, self.numbers, self.sources = key, cols, rows, words, numbers, \
            sources
        self.number = rs.roman(NUMBER[key])
        self.title = words["title"]

    # -- inline text: `code` spans, footnote marks
    @staticmethod
    def inline(text, fmt):
        out = []
        for p in re.split(r"(`[^`]*`)", text):
            if p.startswith("`"):
                c = p[1:-1]
                out.append({"md": f"`{c}`", "tex": "\\texttt{" + tex(c) + "}",
                            "html": f'<span class="code">{html.escape(c)}</span>', "csv": c}[fmt])
            else:
                out.append({"md": p, "tex": tex(p), "html": html.escape(p), "csv": p}[fmt])
        return "".join(out)

    def cell(self, text, code, foot, fmt):
        s = f"`{text}`" if code else text
        s = self.inline(s, fmt)
        if foot:
            s += {"md": f"<sup>{foot}</sup>", "tex": f"\\tnote{{{foot}}}", "html": f"<sup>{foot}</sup>",
                  "csv": ""}[fmt]
        return s

    def head(self, c, fmt):
        lines = c.head.split("\n")
        if fmt == "tex":
            body = "\\\\".join(tex(x) for x in lines)
            s = body if len(lines) == 1 else f"\\begin{{tabular}}[b]{{@{{}}{c.align}@{{}}}}{body}\\end{{tabular}}"
        elif fmt == "html":
            s = "<br>".join(html.escape(x) for x in lines)
        else:
            s = " ".join(lines)
        if c.foot:
            s += {"md": f"<sup>{c.foot}</sup>", "tex": f"\\tnote{{{c.foot}}}", "html": f"<sup>{c.foot}</sup>",
                  "csv": ""}[fmt]
        return s

    def note_lines(self, fmt):
        lines = [("", f"Note: {self.words['note']}")] + [(a, t) for a, t in self.words["footnotes"]]
        return [(a, self.inline(t, fmt)) for a, t in lines]

    def md(self):
        out = [f"**TABLE {self.number}.** {self.title}", "",
               "| " + " | ".join(self.head(c, "md") for c in self.cols) + " |",
               "|" + "|".join(":---" if c.align == "l" else ":---:" for c in self.cols) + "|"]
        for r in self.rows:
            if "group" in r:
                out.append(f"| *{self.inline(r['group'], 'md')}* |" + " |" * (len(self.cols) - 1))
            else:
                out.append("| " + " | ".join(self.cell(t, c.code, r.get("foot", {}).get(i), "md")
                                             for i, (t, c) in enumerate(zip(r["cells"], self.cols))) + " |")
        out.append("")
        out += [f"{'<sup>' + a + '</sup> ' if a else ''}{t}  " for a, t in self.note_lines("md")]
        return "\n".join(out) + "\n"

    def csv_rows(self):
        rows, group = [["Group"] + [self.head(c, "csv") for c in self.cols]], ""
        for r in self.rows:
            if "group" in r:
                group = self.inline(r["group"], "csv")
            else:
                rows.append([group] + list(r["cells"]))
        return rows

    def tex(self):
        spec = "@{}" + "".join(c.spec() for c in self.cols) + "@{}"
        out = [f"% TABLE {self.number}: {self.key} (generated by Luminance-GS/examples/report_tables.py, M8)",
               "\\begin{table}[!t]", "\\centering", "\\begin{threeparttable}", f"\\caption{{{tex(self.title)}}}",
               f"\\label{{tab:{self.key}}}", "\\footnotesize", f"\\begin{{tabular}}{{{spec}}}", "\\toprule",
               " & ".join(self.head(c, "tex") for c in self.cols) + " \\\\", "\\midrule"]
        first = True
        for r in self.rows:
            if "group" in r:
                if not first:
                    out.append("\\addlinespace[3pt]")
                out.append(f"\\multicolumn{{{len(self.cols)}}}{{@{{}}l}}{{\\textit{{{self.inline(r['group'], 'tex')}}}}}"
                           " \\\\")
            else:
                out.append(" & ".join(self.cell(t, c.code, r.get("foot", {}).get(i), "tex")
                                      for i, (t, c) in enumerate(zip(r["cells"], self.cols))) + " \\\\")
            first = False
        out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[flushleft]", "\\footnotesize"]
        out += [f"\\item[{a}] {t}" for a, t in self.note_lines("tex")]
        out += ["\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}"]
        return "\n".join(out) + "\n"

    def html(self):
        rule_top, rule_mid, rule_bot = "border-top:1pt solid #000;", "border-bottom:0.5pt solid #000;", \
            "border-bottom:1pt solid #000;"
        al = {"l": "left", "c": "center", "r": "right"}
        out = [f'<div class="tbl" id="tab-{self.key}">', f'<p class="tnum">TABLE {self.number}</p>',
               f'<p class="ttitle">{html.escape(self.title)}</p>', '<table class="ieee" align="center">', "<thead><tr>"]
        out += [f'<th style="{rule_top}{rule_mid}text-align:{al[c.align]};'
                f'{"" if c.width is None else f"width:{c.width:g}pt;"}">{self.head(c, "html")}</th>'
                for c in self.cols]
        out.append("</tr></thead><tbody>")
        body = [r for r in self.rows]
        for j, r in enumerate(body):
            last = rule_bot if j == len(body) - 1 else ""
            if "group" in r:
                out.append(f'<tr class="grp"><td colspan="{len(self.cols)}" style="{last}">'
                           f"{self.inline(r['group'], 'html')}</td></tr>")
            else:
                out.append("<tr>" + "".join(
                    f'<td style="text-align:{al[c.align]};{last}{"" if c.width is None else "vertical-align:top;"}">'
                    f'{self.cell(t, c.code, r.get("foot", {}).get(i), "html")}</td>'
                    for i, (t, c) in enumerate(zip(r["cells"], self.cols))) + "</tr>")
        out.append("</tbody></table>")
        out += [f'<p class="tnote">{"<sup>" + a + "</sup> " if a else ""}{t}</p>' for a, t in self.note_lines("html")]
        out.append("</div>")
        return "\n".join(out)

    def texts(self):
        """Every string the reader sees (checks C6 and C15)."""
        cells = [t for r in self.rows for t in (r["cells"] if "cells" in r else [r["group"]])]
        return [self.title, self.words["note"], *[t for _, t in self.words["footnotes"]],
                *[c.head for c in self.cols], *cells]


HTML_CSS = """<style>
body { font-family: "Times New Roman", Times, serif; font-size: 8pt; margin: 2em auto; max-width: 6.5in; }
div.tbl { margin: 0 0 28pt 0; }
p.tnum { text-align: center; font-size: 8pt; margin: 0; }
p.ttitle { text-align: center; font-size: 8pt; font-variant: small-caps; margin: 0 0 4pt 0; }
table.ieee { border-collapse: collapse; margin: 0 auto; }
table.ieee th, table.ieee td { font-family: "Times New Roman", Times, serif; font-size: 8pt; font-weight: normal;
  padding: 1pt 5pt; vertical-align: bottom; }
tr.grp td { font-style: italic; text-align: left; padding-top: 4pt; }
span.code { font-family: Consolas, "Courier New", monospace; font-size: 8pt; }
p.tnote { font-size: 8pt; margin: 2pt 0 0 0; text-align: left; }
</style>"""


def html_page(title, body):
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>\n{HTML_CSS}'
            f"</head><body>\n{body}\n</body></html>\n")


def tex(s):
    return ft.tex_escape(s).replace("↑", "$\\uparrow$").replace("↓", "$\\downarrow$").replace("†", "\\dag{}")


# ------------------------------------------------------------------ TABLE XII: main
GROUP = {"LOM": "LOM, low light", "±1": "Varying exposure, ±1 stop (M1)", "±2": "Varying exposure, ±2 stops (E9)",
         "over_exp": "LOM, overexposure (E6)"}
METRICS = [("psnr_gtmean", "bm PSNR\n(dB) ↑"), ("psnr", "PSNR\n(dB) ↑"), ("ssim", "SSIM ↑"), ("lpips", "LPIPS ↓")]


def tab_main(ctx):
    key, n = "main", rs.Numbers()
    runs = ctx.runs()
    data, _ = ft.build_t1(runs)
    ftj = ctx.J("final_tables")
    t1csv = {(r["Data"], r["Model"]): r for r in ctx.csv("final_tables/T1.csv")}
    src_t1, src_csv = "results/final_tables/numbers.json", "results/final_tables/T1.csv"
    cols = [Col("Model", "l", code=True)] + [Col(h, nd=ft.MND[k]) for k, h in METRICS] + \
        [Col("Curve\nparams", foot="a", nd=0), Col("Min/run", foot="b", nd=1)]
    rows, names = [], {}
    excluded = 0
    for label, *_ in ft.SETS:
        rows.append({"group": GROUP[label]})
        for m in ft.MODELS:
            ref = t1csv[(ft.SET_NOTE[label], m)]
            cell = data.get(label, {}).get(m, {}).get("pooled")
            if cell is None:
                cells = [m] + ["not run"] * len(METRICS) + ["—", "—"]
                rows.append({"cells": cells, "foot": {0: "c"}})
                for (k, _), t in zip(METRICS, cells[1:]):
                    ctx.cmp(key, f"T1.csv {label} {m} {k}", t, ref[ft.MNAME[k]])
                continue
            cells = [m]
            for k, _ in METRICS:
                c, j = cell[k], ftj["T1"][label][m]["pooled"][k]
                ctx.cmp(key, f"{label} {m} {k} mean", c["mean"], j["mean"])
                ctx.cmp(key, f"{label} {m} {k} sd", c["sd"], j["sd"])
                t = ft.pm(c["mean"], c["sd"], ft.MND[k])
                ctx.cmp(key, f"T1.csv {label} {m} {k}", t, ref[ft.MNAME[k]])
                cells.append(t)
                names[f"{m}_{k}_{label}"] = n.add(f"{c['mean']:.{ft.MND[k]}f}", c["mean"], src_t1,
                                                  f"T1/{label}/{m}/pooled/{k}/mean")
            p = cell["params"]
            for i, (a, b) in enumerate(zip(p, ftj["T1"][label][m]["pooled"]["params"])):
                ctx.cmp(key, f"{label} {m} params {ft.SCENES[i]}", a, b)
            pt = f"{min(p):,}" if min(p) == max(p) else f"{min(p):,}–{max(p):,}"
            ctx.cmp(key, f"T1.csv {label} {m} params", pt, ref["Curve params"])
            ctx.cmp(key, f"{label} {m} minutes", cell["minutes_mean"], ftj["T1"][label][m]["pooled"]["minutes_mean"])
            mt = f"{cell['minutes_mean']:.1f}"
            ctx.cmp(key, f"T1.csv {label} {m} minutes", mt, ref["Min/run"])
            excluded += len(ft.SCENES) * len(ft.SEEDS) - cell["minutes_n"]
            cells += [pt, mt]
            rows.append({"cells": cells})
            names[f"{m}_params_{label}"] = n.add(pt, p, src_t1, f"T1/{label}/{m}/pooled/params")
            names[f"{m}_min_{label}"] = n.add(mt, cell["minutes_mean"], src_t1, f"T1/{label}/{m}/pooled/minutes_mean")
    if excluded != len(ft.SLEPT):
        raise SystemExit(f"[main] {excluded} runs left out of Min/run; footnote b says the {len(ft.SLEPT)} slept runs")

    # the parameter formula (footnote a): computed from the runs, not typed
    per_view, ks = set(), set()
    for (label, m), arm in runs.items():
        if m not in ft.MODELS:
            continue
        for r in arm.values():
            if r["state"] is None:  # official and detach: the count T1 uses (rung2_analyze.curve_params)
                per_view.add((ft.run_value(r, "params") - OFFICIAL_CURVE_PARAMS) / len(r["pseudo"]))
            else:
                st = r["state"]
                if int(st["n_params"]) != int(st["K"]) + int(st["N"]) + 1:
                    raise SystemExit(f"[main] {r['dir'].name}: n_params is not K + N + 1")
                ks.add(int(st["K"]))
    if len(per_view) != 1 or len(ks) != 1 or not float(next(iter(per_view))).is_integer():
        raise SystemExit(f"[main] parameter formula: per view {per_view}, K {ks}")
    pv, K = int(next(iter(per_view))), next(iter(ks))

    lom = {m: data["LOM"][m]["pooled"] for m in ft.MODELS}
    raw = [lom[m]["psnr"]["mean"] for m in ft.MODELS]
    # "all beat the official code on LOM": paired by seed with rung2_ablation.effect; each must be beyond 2× noise
    off_ps = np.array(lom["official"]["psnr_gtmean"]["per_seed"])
    gains = {m: ab.effect(np.array(lom[m]["psnr_gtmean"]["per_seed"]), off_ps) for m in ("detach", "rung2", "rung2id")}
    if not all(e["real"] for e in gains.values()):
        raise SystemExit(f"[main] the talking point says all three beat official on LOM; {gains}")
    gd = [e["diff"] for e in gains.values()]
    gx = min(e["x_noise"] for e in gains.values())
    r2p = data["LOM"]["rung2"]["pooled"]["params"] + data["LOM"]["rung2id"]["pooled"]["params"]
    r2m = [data["LOM"][m]["pooled"]["minutes_mean"] for m in ("rung2", "rung2id")]
    src_code = "Luminance-GS/examples/rung2_analyze.py"
    w = {
        "steps": n.add(f"{ab.STEPS // 1000}k", ab.STEPS, "Luminance-GS/examples/rung2_ablation.py",
                       "STEPS (checked per run by check_run)"),
        "slept": n.add("two" if len(ft.SLEPT) == 2 else str(len(ft.SLEPT)), len(ft.SLEPT),
                       "Luminance-GS/examples/final_tables.py", "SLEPT"),
        "off_params": n.add(f"{OFFICIAL_CURVE_PARAMS:,}", OFFICIAL_CURVE_PARAMS, src_code, "OFFICIAL_CURVE_PARAMS"),
        "off_params_k": n.add(f"{round(OFFICIAL_CURVE_PARAMS / 1000)}", OFFICIAL_CURVE_PARAMS, src_code,
                              "OFFICIAL_CURVE_PARAMS / 1000"),
        "per_view": n.add(str(pv), pv, src_code, "curve_params: (count − OFFICIAL_CURVE_PARAMS) / training views, "
                          "every official and detach run in the table"),
        "K": n.add(str(K), K, "every Rung 2 run's diagnostics/rung2_state.json", "K"),
        "gain_lo": n.add(rs.f_num(min(gd), 2, True), min(gd), "per-seed T1 cells, rung2_ablation.effect",
                         "LOM pooled bm PSNR, {detach, rung2, rung2id} − official (min)"),
        "gain_hi": n.add(rs.f_num(max(gd), 2, True), max(gd), "per-seed T1 cells, rung2_ablation.effect",
                         "LOM pooled bm PSNR, {detach, rung2, rung2id} − official (max)"),
        "gain_x": n.add(rs.f_mult(gx), gx, "per-seed T1 cells, rung2_ablation.effect",
                        "LOM pooled bm PSNR, {detach, rung2, rung2id} − official (smallest × noise)"),
        "raw_LOM_min": n.add(f"{min(raw):.2f}", min(raw), src_t1, "T1/LOM/*/pooled/psnr/mean (min)"),
        "raw_LOM_max": n.add(f"{max(raw):.2f}", max(raw), src_t1, "T1/LOM/*/pooled/psnr/mean (max)"),
        "r2_params": n.add(f"{min(r2p)}–{max(r2p)}", r2p, src_t1, "T1/LOM/rung2, rung2id/pooled/params"),
        "r2_min_lo": n.add(f"{min(r2m):.1f}", min(r2m), src_t1, "T1/LOM/rung2, rung2id/pooled/minutes_mean (min)"),
        "r2_min_hi": n.add(f"{max(r2m):.1f}", max(r2m), src_t1, "T1/LOM/rung2, rung2id/pooled/minutes_mean (max)"),
        "off_min": names["official_min_LOM"],
        "off_LOM": names["official_psnr_gtmean_LOM"], "off_±1": names["official_psnr_gtmean_±1"],
        "off_over": names["official_psnr_gtmean_over_exp"],
    }
    for m in ("detach", "rung2", "rung2id"):
        w[f"{m}_LOM"] = names[f"{m}_psnr_gtmean_LOM"]
        w[f"{m}_±1"] = names[f"{m}_psnr_gtmean_±1"]
        w[f"{m}_over"] = names[f"{m}_psnr_gtmean_over_exp"]
    src_t2 = "results/final_tables/T2.csv"
    for rid, fields in (("H1", ("Verdict", "Effect", "× noise")), ("H1b", ("Verdict", "Note")),
                        ("H2", ("Verdict", "Class"))):
        row = ctx.t2(rid)
        for f in fields:
            nm = {"Verdict": "verdict", "Effect": "eff", "× noise": "x", "Note": "note", "Class": "class"}[f]
            txt = row[f]
            if f == "× noise":
                txt = txt.lstrip("+")
            if f == "Note":
                txt = re.match(r"\d+ of \d+", txt).group(0)
            w[f"{rid}_{nm}"] = n.add(txt, None, src_t2, f"{rid}/{f}")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src_t1, src_csv, src_t2])


# ------------------------------------------------------------------ batch TA: shared pieces
EFF = [("psnr_gtmean", "bm PSNR\n(dB) ↑", 2), ("psnr", "PSNR\n(dB) ↑", 2), ("ssim", "SSIM ↑", 4), ("lpips", "LPIPS ↓", 4)]
RULE_NAME = {"psnr_gtmean": "bm PSNR", "ssim": "SSIM", "lpips": "LPIPS"}  # the H1 rule's metrics (M2 plan 6.5)
DECIDE = ["buu", "chair", "sofa", "bike"]
SRC_T2 = "results/final_tables/T2.csv"


def eff(e, nd):
    """'+0.65 (+7.9×)*', as final_tables prints every effect."""
    return ft.eff_disp(ft.norm(e), nd)


def same_effect(ctx, key, what, mine, theirs):
    for q in ("diff", "noise"):
        ctx.cmp(key, f"{what} {q}", mine[q], theirs[q])


def t2_field(n, ctx, rid, field, name=None):
    txt = ctx.t2(rid)[field]
    if field == "× noise":
        txt = txt.lstrip("+")
    return n.add(txt, None, SRC_T2, f"{rid}/{field}")


def steps_k(steps):
    return f"{steps // 1000}k"


def long_steps(ctx):
    p = RESULTS / "long50k" / "bike_rung2id_seed0" / "cfg.json"
    ctx.inputs.add(p)
    return int(json.loads(p.read_text(encoding="utf-8"))["max_steps"])


# ------------------------------------------------------------------ TABLE: scorecard
def tab_scorecard(ctx):
    key, n = "scorecard", rs.Numbers()
    t2j = {r["ID"]: r for r in ctx.J("final_tables")["T2"]}
    every = list(ctx.t2().values())
    conf = [r for r in every if r["Class"] == "confirmatory"]
    cols = [Col("ID", "l"), Col("Comparison", "l", width=100), Col("Metric", "l", width=72),
            Col("Effect\n(× noise)", "r"), Col("Verdict", "l"), Col("Logged\nprediction", "l")]
    rows = []
    for r in conf:
        j = t2j[r["ID"]]
        for f in ("Comparison", "Metric", "Effect", "× noise", "Verdict", "Logged prediction", "Matched"):
            ctx.cmp(key, f"T2.csv = numbers.json: {r['ID']} {f}", r[f], j[f])
        if r["Effect"] == "—":
            if j.get("effect") is not None:
                raise SystemExit(f"[scorecard] {r['ID']}: T2 prints no effect but holds one")
            e_txt, foot = "—", {3: "a"}
        else:
            e, nd = j["effect"], len(r["Effect"].split(".")[1])
            ctx.cmp(key, f"T2 {r['ID']} Effect from its diff", ft.fnd(e["diff"], nd), r["Effect"])
            ctx.cmp(key, f"T2 {r['ID']} × noise from its x_noise", ft.fx(e["x_noise"]), r["× noise"])
            e_txt, foot = f"{r['Effect']} ({r['× noise']})", {}
        pred = "—" if r["Logged prediction"] == "none logged" else \
            f"{r['Logged prediction']} ({'matched' if r['Matched'] == 'yes' else 'not matched'})"
        if r["Logged prediction"] != "none logged" and r["Matched"] not in ("yes", "no"):
            raise SystemExit(f"[scorecard] {r['ID']}: a logged prediction without a yes/no")
        rows.append({"cells": [r["ID"], rs.codeify(r["Comparison"]), r["Metric"], e_txt,
                               ctx.verdict(key, r["ID"], r["Verdict"]), pred], "foot": foot})
    preds = [r for r in conf if r["Logged prediction"] != "none logged"]
    w = {"n_all": n.add(str(len(every)), len(every), SRC_T2, "rows"),
         "n_conf": n.add(str(len(conf)), len(conf), SRC_T2, "rows with Class = confirmatory"),
         "n_pred": n.add(str(len(preds)), len(preds), SRC_T2, "confirmatory rows with a logged prediction"),
         "n_match": n.add(str(sum(r["Matched"] == "yes" for r in preds)), None, SRC_T2,
                          "confirmatory rows with Matched = yes")}
    for rid, p in (("H1", "H1"), ("H1-over", "H1over"), ("H4", "H4"), ("old H3", "oldH3"), ("H2", "H2"),
                   ("H1b", "H1b"), ("H4c", "H4c")):
        w[f"{p}_verdict"] = t2_field(n, ctx, rid, "Verdict")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [SRC_T2, "results/final_tables/numbers.json"])


# ------------------------------------------------------------------ TABLE: h1_checks
def h1_panel(ctx, key, effs, decide_only=False):
    """Rows for one panel: each scene's effects, † on a failed check (decision scenes only); returns rows, fails."""
    import report_print_figures as pf
    rows, fails = [], {}
    groups = DECIDE if decide_only else [*ft.SCENES, "pooled"]
    for g in groups:
        e = effs[g]
        f = pf.h1_fails(e) if g in DECIDE else []
        fails[g] = f
        cells = [g]
        foot = {0: "a"} if g == "shrub" else {}
        for k, _, nd in EFF:
            if k not in e:
                cells.append("—")
                foot[len(cells) - 1] = "b"
                continue
            cells.append(eff(e[k], nd) + ("†" if RULE_NAME.get(k) in f else ""))
        rows.append({"cells": cells, "foot": foot})
    return rows, fails


def met(fails):
    return sum(len(RULE_NAME) - len(f) for g, f in fails.items() if g in DECIDE)


def scene_text(f):
    return "meets" if not f else "fails: " + ", ".join(f)


def tab_h1_checks(ctx):
    key, n = "h1_checks", rs.Numbers()
    total = len(DECIDE) * len(RULE_NAME)
    # (a) rung2 − detach, seeds 0–2: rung2/summary R1, recomputed from its per-seed cells
    src_a = "results/rung2/summary/numbers.json"
    r2 = ctx.J("rung2/summary")
    r1 = r2["R1_rung2_minus_detach"]
    cells = {(r["scene"], r["variant"]): r for r in ctx.csv("rung2/summary/R1_H1_lom_cells.csv")}
    for g in [*ft.SCENES, "pooled", "pooled_no_shrub"]:
        for k, _, _ in EFF:
            a = [float(cells[(g, "rung2")][f"{k}_seed{s}"]) for s in ft.SEEDS]
            b = [float(cells[(g, "detach")][f"{k}_seed{s}"]) for s in ft.SEEDS]
            same_effect(ctx, key, f"(a) {g} {k}: R1_H1_lom_cells.csv -> R1", ab.effect(a, b), r1[g][k])
    rows_a, fails_a = h1_panel(ctx, key, r1)
    dec = r2["decisions"][0]
    for g in DECIDE:
        ctx.cmp(key, f"(a) {g} in rung2/summary's decision", f"{g}: {scene_text(fails_a[g])}" in dec, True)
    met_a = met(fails_a)
    v_a = ctx.verdict(key, "H1", "supported" if met_a == total else "not supported")
    # (b) rung2id − detach, seeds 3–5: h1b/summary
    src_b = "results/h1b/summary/effects.csv"
    hb = ctx.effects_csv("h1b/summary/effects.csv")
    hbj = ctx.J("h1b/summary")
    effs_b = {}
    for g in [*ft.SCENES, "pooled"]:
        effs_b[g] = {k: hb[("rung2id − detach", g, k)] for k, _, _ in EFF}
        for k, _, _ in EFF:
            same_effect(ctx, key, f"(b) {g} {k}: effects.csv = numbers.json", effs_b[g][k],
                        hbj["effects"]["rung2id − detach"][g][k])
    rows_b, fails_b = h1_panel(ctx, key, effs_b)
    for g in DECIDE:
        ctx.cmp(key, f"(b) {g}: h1.per_scene", scene_text(fails_b[g]), hbj["h1"]["per_scene"][g])
    met_b = met(fails_b)
    ctx.cmp(key, "(b) checks met = h1.n_pass", met_b, hbj["h1"]["n_pass"])
    ctx.cmp(key, "(b) checks met = T2 H1b note", f"{met_b} of {total} checks meet", ctx.t2("H1b")["Note"])
    v_b = ctx.verdict(key, "H1b", "supported" if met_b == total else "not supported")
    # (c) post hoc: rung2id − detach, seeds 0–2 (the head start's exploratory H1 rule; decision scenes only)
    src_c = "results/rung2/summary_headstart_seeds012/numbers.json"
    hx = ctx.J("rung2/summary_headstart_seeds012")["h1_exploratory"]
    effs_c = {}
    for g in DECIDE:
        effs_c[g] = {}
        for k in RULE_NAME:
            x = hx[f"{g}/{k}"]
            effs_c[g][k] = {"diff": x["diff"], "noise": x["noise"], "x_noise": x["x"],
                            "real": abs(x["diff"]) > 2 * x["noise"]}
            ctx.cmp(key, f"(c) {g} {k}: x = diff / noise", x["x"], x["diff"] / x["noise"])
    rows_c, fails_c = h1_panel(ctx, key, effs_c, decide_only=True)
    for g in DECIDE:
        for k in RULE_NAME:
            ctx.cmp(key, f"(c) {g} {k}: meets", RULE_NAME[k] not in fails_c[g], hx[f"{g}/{k}"]["meets"])
    met_c = met(fails_c)
    ctx.cmp(key, "(c) checks met = n_pass", met_c, hx["n_pass"])

    cols = [Col("Scene", "l")] + [Col(h, nd=nd) for _, h, nd in EFF]
    rows = [{"group": f"(a) H1: `rung2` − `detach`, seeds 0–2 ({met_a} of {total} checks met; {v_a})"}] + rows_a
    rows += [{"group": f"(b) H1b: `rung2id` − `detach`, seeds 3–5 ({met_b} of {total} checks met; {v_b})"}] + rows_b
    rows += [{"group": f"(c) Post hoc: `rung2id` − `detach`, seeds 0–2 ({met_c} of {total} checks met)"}] + rows_c
    w = {"total": n.add(str(total), total, "Luminance-GS/examples/report_tables.py",
                        "DECIDE × the rule's three metrics (M2 plan 6.5)"),
         "met_a": n.add(str(met_a), met_a, src_a, "R1_rung2_minus_detach, the rule recomputed"),
         "met_b": n.add(str(met_b), met_b, src_b, "h1.n_pass"),
         "met_c": n.add(str(met_c), met_c, src_c, "h1_exploratory/n_pass"),
         "bike_a": n.add(eff(r1["bike"]["psnr_gtmean"], 2), r1["bike"]["psnr_gtmean"]["diff"], src_a,
                         "R1_rung2_minus_detach/bike/psnr_gtmean"),
         "H1_verdict": t2_field(n, ctx, "H1", "Verdict"), "H1b_verdict": t2_field(n, ctx, "H1b", "Verdict")}
    for nm, txt in (("met_a_t", f"{met_a} of {total}"), ("met_b_t", f"{met_b} of {total}"),
                    ("met_c_t", f"{met_c} of {total}")):
        w[nm] = n.add(txt, None, "this table's panel headers", nm)
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src_a, "results/rung2/summary/R1_H1_lom_cells.csv", src_b, src_c])


# ------------------------------------------------------------------ TABLE: budget50k (T3c)
def tab_budget50k(ctx):
    key, n = "budget50k", rs.Numbers()
    _, rows_in = ft.T3["T3c"]
    t3 = {r["Change"]: r for r in ctx.csv("final_tables/T3c.csv")}
    lj = ctx.J("long50k/summary")
    cols = [Col("Comparison", "l", width=110)] + [Col(h, nd=nd) for _, h, nd in EFF] + [Col("Reading", "l")]
    rows = []
    for rel_, lab, st, what, reading in rows_in:
        e = ctx.J(rel_)["effects"][lab]["pooled"]
        ref = t3[what]
        cells = []
        for k, _, nd in EFF:
            c = eff(e[k], nd)
            ctx.cmp(key, f"T3c.csv {what} {k}", c, ref[ft.MNAME[k]])
            cells.append(c)
        ctx.cmp(key, f"T3c.csv {what} Data", st, ref["Data"])
        ctx.cmp(key, f"T3c.csv {what} Reading", reading, ref["Reading"])
        arm = "rung2id" if what.startswith("rung2id") else "rung2"
        foot = {}
        if "(R2)" in what:
            ctx.cmp(key, f"{what}: n_pass", reading, f"{lj['R2'][arm]['n_pass']} of 12")
        if "R2-PH" in what:
            ph = lj["R2_posthoc"][arm]
            ctx.cmp(key, f"{what}: n_pass", reading, f"{ph['n_pass']} of 12")
            ctx.cmp(key, f"{what}: pooled bm = R2_posthoc", e["psnr_gtmean"]["diff"], ph["pooled_bm"]["diff"])
            if arm == "rung2":
                ctx.verdict(key, "R2-PH", reading)
            foot = {0: "a"}
        if "(R1, Δ50)" in what:
            ctx.verdict(key, "E8 R1", reading)
        rows.append({"cells": [rs.codeify(what), *cells, reading], "foot": foot})
    dv = lj["R2_posthoc"]["diverged"]
    if len(dv) != 1:
        raise SystemExit(f"[budget50k] the note names one diverged run; the summary has {len(dv)}")
    d = dv[0]
    src = "results/long50k/summary/numbers.json"
    short = lj["R2_posthoc"]["rung2"]["short_scenes"][d["scene"]]
    w = {"k10": n.add(steps_k(ab.STEPS), ab.STEPS, "Luminance-GS/examples/rung2_ablation.py", "STEPS"),
         "k50": n.add(steps_k(long_steps(ctx)), long_steps(ctx), "results/long50k/bike_rung2id_seed0/cfg.json",
                      "max_steps"),
         "d_scene": d["scene"], "d_arm": d["arm"].split("@")[0],
         "d_seed": n.add(f"seed {d['seed']}", d["seed"], src, "R2_posthoc/diverged/0/seed"),
         "d_step": n.add(f"{d['first_nonfinite_step']:,}", d["first_nonfinite_step"], src,
                         "R2_posthoc/diverged/0/first_nonfinite_step"),
         "short": n.add({2: "two"}.get(short, str(short)), short, src, f"R2_posthoc/rung2/short_scenes/{d['scene']}"),
         "R1_eff": n.add(eff(lj["effects"]["rung2id − rung2 @50k (R1)"]["pooled"]["psnr_gtmean"], 2), None, src,
                         "effects/rung2id − rung2 @50k (R1)/pooled/psnr_gtmean"),
         "D10_eff": n.add(eff(lj["effects"]["rung2id − rung2 @10k (Δ10)"]["pooled"]["psnr_gtmean"], 2), None, src,
                          "effects/rung2id − rung2 @10k (Δ10)/pooled/psnr_gtmean"),
         "E8R1_verdict": t2_field(n, ctx, "E8 R1", "Verdict"),
         "r3_rung2": n.add(eff(lj["effects"]["rung2: 50k − 10k"]["pooled"]["psnr_gtmean"], 2), None, src,
                           "effects/rung2: 50k − 10k/pooled/psnr_gtmean")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src, "results/final_tables/T3c.csv"])


# ------------------------------------------------------------------ TABLE: h2_scenes
def tab_h2_scenes(ctx):
    key, n = "h2_scenes", rs.Numbers()
    v2 = ctx.effects_csv("vexp2/summary/effects.csv")
    r3 = {(r["scene"], r["cell"]): r for r in ctx.csv("rung2/summary/R3_2x2_cells.csv")}
    leak = {(r["scene"], r["row"]): r for r in ctx.csv("rung2/summary/R5a_leak.csv")
            if r["metric"] == "pseudo_leak_paired"}
    runs = ctx.runs()
    r2j = ctx.J("rung2/summary")
    metrics = [("psnr_gtmean", 2), ("psnr", 2)]
    cols = [Col("Scene", "l"), Col("±1 stop:\nbm PSNR (dB)", nd=2), Col("±1 stop:\nPSNR (dB)", nd=2),
            Col("±1 stop: leak,\n`rung2` / `detach`", foot="a", nd=3), Col("±2 stops:\nbm PSNR (dB)", nd=2),
            Col("±2 stops:\nPSNR (dB)", nd=2)]
    rows, lk = [], {}
    for g in [*ft.SCENES, "pooled", "pooled_no_shrub"]:
        cells, foot = ["pooled, no shrub" if g == "pooled_no_shrub" else g], {}
        for label, comp in (("±1", "±1: rung2 − detach"), ("±2", "±2: rung2 − detach")):
            for k, nd in metrics:
                e = v2[(comp, g, k)]
                mine = ab.effect(ft.per_seed(runs, (label, "rung2"), k, g), ft.per_seed(runs, (label, "detach"), k, g))
                same_effect(ctx, key, f"{comp} {g} {k}: the runs -> vexp2 effects.csv", mine, e)
                if label == "±1":
                    a = [float(r3[(g, "rung2")][f"{k}_seed{s}"]) for s in ft.SEEDS]
                    b = [float(r3[(g, "detach")][f"{k}_seed{s}"]) for s in ft.SEEDS]
                    same_effect(ctx, key, f"±1 {g} {k}: R3_2x2_cells.csv", ab.effect(a, b), e)
                cells.append(eff(e, nd))
            if label == "±1":
                if (g, "rung2") in leak:
                    a = np.array([float(leak[(g, "rung2")][f"seed{s}"]) for s in ft.SEEDS])
                    b = np.array([float(leak[(g, "detach")][f"seed{s}"]) for s in ft.SEEDS])
                    lk[g] = (a.mean(), b.mean())
                    cells.append(rs.uminus(f"{a.mean():.3f} / {b.mean():.3f}"))
                else:
                    cells.append("—")
                    foot[len(cells) - 1] = "b"
        rows.append({"cells": cells, "foot": foot})
    ref = r2j["R5a_leak_rung2_minus_detach"]["pooled"]["diff"]
    ctx.cmp(key, "pooled leak: rung2 − detach = R5a_leak_rung2_minus_detach", lk["pooled"][0] - lk["pooled"][1], ref)
    h2, h22 = ctx.t2("H2"), ctx.t2("H2 ±2")
    e2 = v2[("±2: rung2 − detach", "pooled", "psnr_gtmean")]
    ctx.cmp(key, "T2 H2 ±2 Effect", ft.fnd(e2["diff"], 2), h22["Effect"])
    ctx.cmp(key, "T2 H2 ±2 × noise", ft.fx(e2["x_noise"]), h22["× noise"])
    e1 = v2[("±1: rung2 − detach", "pooled", "psnr_gtmean")]
    src_v2, src_l = "results/vexp2/summary/effects.csv", "results/rung2/summary/R5a_leak.csv"
    w = {"p1": n.add(ft.fnd(e1["diff"], 2), e1["diff"], src_v2, "±1: rung2 − detach/pooled/psnr_gtmean"),
         "H2_eff": t2_field(n, ctx, "H2", "Effect"), "H2_x": t2_field(n, ctx, "H2", "× noise"),
         "H2_verdict": ctx.verdict(key, "H2", h2["Verdict"]),
         "H22_verdict": t2_field(n, ctx, "H2 ±2", "Verdict"),
         "p2": n.add(ft.fnd(e2["diff"], 2), e2["diff"], src_v2, "±2: rung2 − detach/pooled/psnr_gtmean"),
         "leak_r2": n.add(rs.uminus(f"{lk['pooled'][0]:.3f}"), lk["pooled"][0], src_l, "pooled/rung2/pseudo_leak_paired (mean)"),
         "leak_d": n.add(f"{lk['pooled'][1]:.3f}", lk["pooled"][1], src_l, "pooled/detach/pseudo_leak_paired (mean)")}
    n.add(h2["Verdict"], None, SRC_T2, "H2/Verdict")
    worst2 = min(ft.SCENES, key=lambda g: v2[("±2: rung2 − detach", g, "psnr_gtmean")]["diff"])
    w["min2_scene"] = worst2
    w["min2"] = n.add(ft.fnd(v2[("±2: rung2 − detach", worst2, "psnr_gtmean")]["diff"], 2), None, src_v2,
                      f"±2: rung2 − detach/{worst2}/psnr_gtmean (the smallest scene)")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src_v2, "results/rung2/summary/R3_2x2_cells.csv", src_l, SRC_T2])


# ------------------------------------------------------------------ TABLES: ablations (T3a), color_variants (T3b)
DATA_NAME = {"LOM": "LOM", "±1": "±1", "over_exp": "overexposure"}
T3_RID = {"s_k attached to the image loss (E2, H3)": "H3", "F on luminance (E5)": "E5",
          "½ RGB + ½ luminance (E7)": "E7"}


def t3_grouped(ctx, key, t3key, sources):
    """T3a/T3b rows from the named summaries, grouped by change; each cell recomputed with final_tables' formatter
    from the summary and compared with the protected CSV (C11); a row whose reading differs from its group's is
    footnoted (a)."""
    n = rs.Numbers()
    _, rows_in = ft.T3[t3key]
    ref = {(r["Change"], r["Data"]): r for r in ctx.csv(f"final_tables/{t3key}.csv")}
    cols = [Col("Data", "l")] + [Col(h, nd=nd) for _, h, nd in EFF] + [Col("bm PSNR,\nno shrub (dB)", nd=2)]
    rows, prev, effs = [], None, {}
    for rel_, lab, st, what, reading in rows_in:
        if rel_ not in sources:
            continue
        e = ctx.J(rel_)["effects"][lab]
        r = ref[(what, st)]
        cells = [DATA_NAME[st]]
        for k, _, nd in EFF:
            c = eff(e["pooled"][k], nd)
            ctx.cmp(key, f"{t3key}.csv {what} {st} {k}", c, r[ft.MNAME[k]])
            cells.append(c)
        c = eff(e["pooled_no_shrub"]["psnr_gtmean"], 2)
        ctx.cmp(key, f"{t3key}.csv {what} {st} w/o shrub", c, r["bm PSNR w/o shrub"])
        cells.append(c)
        ctx.cmp(key, f"{t3key}.csv {what} {st} Reading", reading, r["Reading"])
        effs[(what, st)] = e["pooled"]
        if what != prev:
            comp = lab.split(": ", 1)[1] if ": " in lab else lab
            comp = comp.replace(" (exploratory)", "")
            rid = T3_RID.get(what)
            if rid:
                ctx.verdict(key, rid, reading)
            rows.append({"group": f"{rs.codeify(what)}: {rs.codeify(comp)}; reading: {reading}"})
            prev, group_reading = what, reading
        rows.append({"cells": cells, "foot": {} if reading == group_reading else {0: "a"}})
    return cols, rows, n, effs


def tab_ablations(ctx):
    key = "ablations"
    cols, rows, n, effs = t3_grouped(ctx, key, "T3a", {"rung2/summary_noprior", "rung2/summary_h3"})
    src = "results/rung2/summary_noprior/numbers.json"
    e4 = effs[("no shape prior (E4)", "LOM")]["psnr_gtmean"]
    h3 = effs[("s_k attached to the image loss (E2, H3)", "LOM")]["psnr_gtmean"]
    w = {"e4": n.add(ft.fnd(e4["diff"], 2), e4["diff"], src, "effects/rung2noprior − rung2/pooled/psnr_gtmean"),
         "h3": n.add(ft.fnd(h3["diff"], 2), h3["diff"], "results/rung2/summary_h3/numbers.json",
                     "effects/LOM: rung2att − rung2/pooled/psnr_gtmean"),
         "H3_verdict": t2_field(n, ctx, "H3", "Verdict")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src, "results/rung2/summary_h3/numbers.json",
                                              "results/final_tables/T3a.csv"])


def tab_color_variants(ctx):
    key = "color_variants"
    cols, rows, n, effs = t3_grouped(ctx, key, "T3b", {"rung2/summary_e5", "rung2/summary_e7"})
    s5, s7 = "results/rung2/summary_e5/numbers.json", "results/rung2/summary_e7/numbers.json"
    e7 = effs[("½ RGB + ½ luminance (E7)", "LOM")]
    e5o = effs[("F on luminance (E5)", "over_exp")]["psnr_gtmean"]
    e5s = effs[("F on luminance (E5)", "LOM")]["ssim"]
    w = {"e7_bm": n.add(ft.fnd(e7["psnr_gtmean"]["diff"], 2), None, s7, "effects/LOM: rung2idmix − rung2id/pooled/psnr_gtmean"),
         "e7_ssim": n.add(ft.fnd(e7["ssim"]["diff"], 4), None, s7, "effects/LOM: rung2idmix − rung2id/pooled/ssim"),
         "e5_over": n.add(ft.fnd(e5o["diff"], 2), None, s5,
                          "effects/over_exp: rung2idlum − rung2id (exploratory)/pooled/psnr_gtmean"),
         "e5_ssim": n.add(ft.fnd(e5s["diff"], 4), None, s5, "effects/LOM: rung2idlum − rung2id/pooled/ssim"),
         "E5_verdict": t2_field(n, ctx, "E5", "Verdict"), "E7_verdict": t2_field(n, ctx, "E7", "Verdict"),
         "E7hue_verdict": t2_field(n, ctx, "E7 hue", "Verdict")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [s5, s7, "results/final_tables/T3b.csv"])


# ------------------------------------------------------------------ TABLE: hue (T4d)
def tab_hue(ctx):
    from diagnostics import HUE_GT_SAT_MIN, HUE_GT_VAL_MIN, HUE_PRED_SAT_MIN
    key, n = "hue", rs.Numbers()
    t4 = ctx.J("final_tables")["T4"]["T4d"]
    ref = {r["Model"]: r for r in ctx.csv("final_tables/T4d.csv")}
    cols = [Col("Model", "l"), Col("LOM (°) ↓", nd=1), Col("±1 stop (°) ↓", nd=1)]
    rows = [{"group": "The main models"}]
    for i, (m, label) in enumerate(ft.HUE_ARMS):
        if i == len(ft.MODELS):
            rows.append({"group": "Variants built on `rung2id`"})
        cells, foot = [f"`{m}`" + label[len(m):]], {}
        for s in ("LOM", "±1"):
            if s not in t4[m]:
                c = "not run"
                foot[len(cells)] = "a"
            else:
                c = ft.pm(t4[m][s]["mean"], t4[m][s]["sd"], 1)
            ctx.cmp(key, f"T4d.csv {label} {s}", c, ref[label][s])
            cells.append(c)
        rows.append({"cells": cells, "foot": foot})
    src = "results/final_tables/numbers.json"
    src_d = "Luminance-GS/examples/diagnostics.py"
    w = {"sat": n.add(f"{HUE_GT_SAT_MIN:g}", HUE_GT_SAT_MIN, src_d, "HUE_GT_SAT_MIN"),
         "val": n.add(f"{HUE_GT_VAL_MIN:g}", HUE_GT_VAL_MIN, src_d, "HUE_GT_VAL_MIN"),
         "pred_sat": n.add(f"{HUE_PRED_SAT_MIN:g}", HUE_PRED_SAT_MIN, src_d, "HUE_PRED_SAT_MIN")}
    for m in ("official", "detach", "rung2id", "rung2idlum", "rung2idmix", "enhfit"):
        w[m] = n.add(f"{t4[m]['LOM']['mean']:.1f}", t4[m]["LOM"]["mean"], src, f"T4/T4d/{m}/LOM/mean")
    for rid, p in (("E5", "E5"), ("E7 hue", "E7hue"), ("M6 4.2", "M6"), ("M6b 4.3", "M6b")):
        w[f"{p}_verdict"] = t2_field(n, ctx, rid, "Verdict")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src, "results/final_tables/T4d.csv"])


# ------------------------------------------------------------------ TABLE: rung3
M6B_ARMS = [("rung2id", "M6's zone targets, curves tied (one curve)"), ("rung3", "M6's zone targets, curves free"),
            ("rung3bt", "anchored targets, curves tied"), ("rung3b", "anchored targets, curves free")]
M6B_TAGS = [("LOM", "LOM"), ("±1", "varying")]


def tab_rung3(ctx):
    key, n = "rung3", rs.Numbers()
    j = ctx.J("rung3b/summary")
    cells = {(r["scene"], r["arm"], r["metric"]): r for r in ctx.csv("rung3b/summary/cells.csv")}
    k = "psnr_gtmean"

    def seeds(tag, arm, g):
        return np.array([float(cells[(g, f"{tag} {arm}", k)][f"seed{s}"]) for s in ft.SEEDS])

    rows = [{"group": "(a) The four arms: pooled bm PSNR (dB), mean ± sd"}]
    for arm, what in M6B_ARMS:
        row = [f"`{arm}`", what]
        for _, tag in M6B_TAGS:
            p = seeds(tag, arm, "pooled")
            for s in ft.SEEDS:
                ctx.cmp(key, f"{tag} {arm} seed {s}: pooled = mean of the scenes",
                        p[s], np.mean([seeds(tag, arm, g)[s] for g in ft.SCENES]))
            row.append(ft.pm(p.mean(), p.std(ddof=1), 2))
        rows.append({"cells": row})
    readings = [("H4", "L_z", "L_z = `rung3` − `rung2id`", "L_z = rung3 − rung2id (M6)", ("rung3", "rung2id")),
                ("A", None, "A = `rung3bt` − `rung2id`", "A = rung3bt − rung2id", ("rung3bt", "rung2id")),
                ("H4b", "L_a", "L_a = `rung3b` − `rung3bt`", "L_a = rung3b − rung3bt (H4b)", ("rung3b", "rung3bt")),
                ("—", None, "`rung3b` − `rung2id`", "rung3b − rung2id", ("rung3b", "rung2id"))]
    rows.append({"group": "(b) The readings: pooled bm PSNR effect (dB) and its size in seed noise"})
    t3b = {(r["Change"], r["Data"]): r for r in ctx.csv("final_tables/T3b.csv")}
    t3_change = {"H4": "Rung 3: two zone curves (M6, H4)", "A": "anchored targets, tied curves (M6b, A)",
                 "H4b": "curves free vs tied (M6b, H4b)", "—": "Rung 3b against the base (M6b)"}
    w = {}
    for rid, sym, what, lab, (a, b) in readings:
        first = rid if rid in ("A", "—") else f"{rid}: {ctx.verdict(key, rid, ctx.t2(rid)['Verdict'])}"
        row = [first, what]
        for set_, tag in M6B_TAGS:
            e = j["effects"][f"{tag}: {lab}"]["pooled"][k]
            same_effect(ctx, key, f"{tag} {lab}: cells.csv -> effects", ab.effect(seeds(tag, a, "pooled"),
                                                                              seeds(tag, b, "pooled")), e)
            c = eff(e, 2)
            src_row = t3b[(t3_change[rid], set_)]
            ctx.cmp(key, f"T3b.csv {t3_change[rid]} {set_}", c, src_row["bm PSNR"])
            if rid == "H4":  # T3b's H4 rows come from rung3/summary: the two summaries agree
                e_m6 = ctx.J("rung3/summary")["effects"][f"{tag}: rung3 − rung2id"]["pooled"][k]
                same_effect(ctx, key, f"{tag} L_z: rung3/summary = rung3b/summary", ft.norm(e_m6), e)
            row.append(c)
            w[f"{rid}_{set_}"] = n.add(ft.fnd(e["diff"], 2), e["diff"], "results/rung3b/summary/numbers.json",
                                       f"effects/{tag}: {lab}/pooled/{k}")
        rows.append({"cells": row})
    row_i, row_r = [f"H4c: {ctx.verdict(key, 'H4c', ctx.t2('H4c')['Verdict'])}", "I = L_a − L_z (four-arm noise)"], \
        ["H4c", "R′ = 1 − L_a/L_z"]
    rp = {}
    for set_, tag in M6B_TAGS:
        e = j["interaction"][tag]["pooled"][k]
        mine = (seeds(tag, "rung3b", "pooled") - seeds(tag, "rung3bt", "pooled")).mean() - \
            (seeds(tag, "rung3", "pooled") - seeds(tag, "rung2id", "pooled")).mean()
        ctx.cmp(key, f"{tag} I: cells.csv -> interaction", mine, e["diff"])
        row_i.append(eff(e, 2))
        rp[set_] = j["ratios"][tag]["pooled"]["R_prime"]
        la = j["effects"][f"{tag}: L_a = rung3b − rung3bt (H4b)"]["pooled"][k]["diff"]
        lz = j["effects"][f"{tag}: L_z = rung3 − rung2id (M6)"]["pooled"][k]["diff"]
        ctx.cmp(key, f"{tag} R′ = 1 − L_a/L_z", rp[set_], 1 - la / lz)
        row_r.append(f"{rp[set_]:.2f}")
    h4c = ctx.t2("H4c")
    e = j["interaction"]["LOM"]["pooled"][k]
    ctx.cmp(key, "T2 H4c Effect", ft.fnd(e["diff"], 2), h4c["Effect"])
    ctx.cmp(key, "T2 H4c × noise", ft.fx(e["x_noise"]), h4c["× noise"])
    ctx.cmp(key, "T2 H4c note (R′)", f"R′ {rp['LOM']:.2f} (LOM), {rp['±1']:.2f} (±1)", h4c["Note"])
    rows += [{"cells": row_i}, {"cells": row_r}]
    cols = [Col("Arm or\nreading", "l"), Col("Definition", "l"), Col("LOM", nd=2), Col("±1 stop", nd=2)]
    src = "results/rung3b/summary/numbers.json"
    w |= {"Rp_LOM": n.add(f"{rp['LOM']:.2f}", rp["LOM"], src, "ratios/LOM/pooled/R_prime"),
          "Rp_±1": n.add(f"{rp['±1']:.2f}", rp["±1"], src, "ratios/varying/pooled/R_prime"),
          "I_LOM": n.add(ft.fnd(j["interaction"]["LOM"]["pooled"][k]["diff"], 2), None, src,
                         "interaction/LOM/pooled/psnr_gtmean"),
          "I_±1": n.add(ft.fnd(j["interaction"]["varying"]["pooled"][k]["diff"], 2), None, src,
                        "interaction/varying/pooled/psnr_gtmean")}
    for rid in ("H4", "H4b", "H4c"):
        w[f"{rid}_verdict"] = t2_field(n, ctx, rid, "Verdict")
        w[f"{rid}_pred"] = t2_field(n, ctx, rid, "Logged prediction")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src, "results/rung3b/summary/cells.csv",
                                              "results/rung3/summary/numbers.json", "results/final_tables/T3b.csv"])


# ------------------------------------------------------------------ TABLE: overexp
def tab_overexp(ctx):
    key, n = "overexp", rs.Numbers()
    ox = ctx.effects_csv("overexp/summary/effects.csv")
    oj = ctx.J("overexp/summary")
    effs = {}
    for g in [*ft.SCENES, "pooled"]:
        effs[g] = {k: ox[("rung2 − detach", g, k)] for k, _, _ in EFF}
        for k, _, _ in EFF:
            same_effect(ctx, key, f"{g} {k}: effects.csv = numbers.json", effs[g][k],
                        oj["effects"]["rung2 − detach"][g][k])
            mine = ab.effect(ft.per_seed(ctx.runs(), ("over_exp", "rung2"), k, g),
                             ft.per_seed(ctx.runs(), ("over_exp", "detach"), k, g))
            same_effect(ctx, key, f"{g} {k}: the runs -> effects.csv", mine, effs[g][k])
    rows, fails = h1_panel(ctx, key, effs)
    for g in DECIDE:
        ctx.cmp(key, f"{g}: h1.per_scene", scene_text(fails[g]), oj["h1"]["per_scene"][g])
    m_ = met(fails)
    total = len(DECIDE) * len(RULE_NAME)
    ctx.cmp(key, "checks met = h1.n_pass", m_, oj["h1"]["n_pass"])
    note = ctx.t2("H1-over")["Note"]
    do = ox[("detach − official", "pooled", "psnr_gtmean")]
    ctx.cmp(key, "T2 H1-over note", f"{m_} of {total} checks meet; detach − official {eff(do, 2)}", note)
    v = ctx.verdict(key, "H1-over", "supported" if m_ == total else "not supported")
    cols = [Col("Scene", "l")] + [Col(h, nd=nd) for _, h, nd in EFF]
    rows = [{"group": f"`rung2` − `detach` on LOM's overexposure set ({m_} of {total} checks met; {v})"}] + rows
    src = "results/overexp/summary/effects.csv"
    pe = effs["pooled"]["psnr_gtmean"]
    w = {"met": n.add(f"{m_} of {total}", m_, src, "the rule recomputed; = h1.n_pass"),
         "do": n.add(eff(do, 2), do["diff"], src, "detach − official/pooled/psnr_gtmean"),
         "do_x": n.add(ft.fx(do["x_noise"]).lstrip("+"), None, src, "detach − official/pooled/psnr_gtmean x_noise"),
         "do_eff": n.add(ft.fnd(do["diff"], 2), do["diff"], src, "detach − official/pooled/psnr_gtmean"),
         "pooled": n.add(ft.fnd(pe["diff"], 2), pe["diff"], src, "rung2 − detach/pooled/psnr_gtmean"),
         "verdict": n.add(v, None, SRC_T2, "H1-over/Verdict")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src, "results/overexp/summary/numbers.json", SRC_T2])


BUILDERS = {"main": tab_main, "scorecard": tab_scorecard, "h1_checks": tab_h1_checks, "budget50k": tab_budget50k,
            "h2_scenes": tab_h2_scenes, "ablations": tab_ablations, "color_variants": tab_color_variants,
            "hue": tab_hue, "rung3": tab_rung3, "overexp": tab_overexp}


# ------------------------------------------------------------------ checks C12, C14, C15, C17
def check_paper():
    """C12: report/paper_reported.csv. Every row has a table and a page; five-scene means equal the "mean" row within
    0.01 dB and 0.001; Table 1's means equal Table 6's for the same method; every row has a checked entry."""
    probs, warns = [], []
    with open(PAPER, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if not r["table"].strip() or not r["page"].strip():
            probs.append(f"{r['method']} {r['scene']}: no table or page")
        if not r["checked"].strip():
            warns.append(f"table {r['table']} {r['method']} {r['scene']}: not checked")
    groups = {}
    for r in rows:
        groups.setdefault((r["table"], r["condition"], r["method"]), {})[r["scene"]] = r
    n_mean = 0
    for (t, cond, meth), g in groups.items():
        sc = [g[s] for s in ft.SCENES if s in g]
        if len(sc) == len(ft.SCENES) and "mean" in g:
            n_mean += 1
            for k, tol in (("psnr", 0.01), ("ssim", 0.001), ("lpips", 0.001)):
                avg = float(np.mean([float(r[k]) for r in sc]))
                if abs(avg - float(g["mean"][k])) > tol + 1e-12:
                    probs.append(f"table {t} {meth} {k}: five-scene mean {avg:.4f} vs reported {g['mean'][k]}")
    n_t1 = 0
    for (t, cond, meth), g in groups.items():
        if t != "1":
            continue
        ref = groups.get(("6", cond, meth), {}).get("mean")
        if ref is None:
            probs.append(f"table 1 {meth}: no table 6 mean row to compare")
            continue
        n_t1 += 1
        for k in ("psnr", "ssim", "lpips"):
            if float(g["mean"][k]) != float(ref[k]):
                probs.append(f"table 1 {meth} {k}: {g['mean'][k]} vs table 6 {ref[k]}")
    return {"rows": len(rows), "five_scene_mean_checks": n_mean, "table1_vs_table6": n_t1,
            "problems": probs, "warnings": warns, "result": "FAIL" if probs else ("warn" if warns else "pass")}


_FONTS = {}


def text_width(s, italic=False, code=False):
    """Width in points at FONT_PT: Times New Roman (as Word and IEEEtran set tables); code at 0.6 em per character
    (Courier, LaTeX's \\texttt, is wider than Consolas)."""
    if code:
        return 0.6 * FONT_PT * len(s)
    from matplotlib import font_manager, ft2font
    k = ("Times New Roman", italic)
    if k not in _FONTS:
        path = font_manager.findfont(font_manager.FontProperties(family="Times New Roman",
                                                                 style="italic" if italic else "normal"),
                                     fallback_to_default=False)
        f = ft2font.FT2Font(path)
        f.set_size(FONT_PT, 72)
        _FONTS[k] = f
    f = _FONTS[k]
    return sum(f.load_char(ord(c), flags=ft2font.LOAD_NO_HINTING).linearHoriAdvance / 65536 for c in s)


def cell_width(text, code, italic=False):
    """A cell's width: its `code` spans in monospace, the rest in Times."""
    if code:
        return text_width(text, code=True)
    return sum(text_width(p[1:-1], code=True) if p.startswith("`") else text_width(p, italic=italic)
               for p in re.split(r"(`[^`]*`)", text) if p)


def check_width(t):
    """C14 without pdflatex: each column's widest cell or header line, plus \\tabcolsep on each inner side; a group
    row spans the table; 10% margin; must fit 468 pt (6.5 in)."""
    widths = []
    for i, c in enumerate(t.cols):
        if c.width is not None:  # a wrapped column is as wide as it is set; check that no single word overflows it
            pad = TABCOLSEP * (1 if i in (0, len(t.cols) - 1) else 2)
            words = [w for r in t.rows if "cells" in r for w in RTable.inline(r["cells"][i], "csv").split()]
            words += c.head.split()
            if max(text_width(w) for w in words) > c.width:
                widths.append(float("inf"))
            else:
                widths.append(c.width + pad)
            continue
        cand = [text_width(x) for x in c.head.split("\n")]
        cand = [x + (0.6 * 6 if c.foot else 0) for x in cand]
        for r in t.rows:
            if "cells" in r:
                cand.append(cell_width(r["cells"][i], c.code) + (0.6 * 6 if r.get("foot", {}).get(i) else 0))
        pad = TABCOLSEP * (1 if i in (0, len(t.cols) - 1) else 2)
        widths.append(max(cand) + pad)
    total = sum(widths)
    groups = [cell_width(r["group"], False, italic=True) for r in t.rows if "group" in r]
    total = max([total] + groups)
    est = 1.10 * total
    return {"columns_pt": [round(x, 1) for x in widths], "total_pt": round(total, 1), "with_margin_pt": round(est, 1),
            "limit_pt": TEXT_WIDTH_PT, "method": "pdflatex on PATH" if shutil.which("pdflatex") else
            "estimate (no pdflatex on this PC)", "result": "pass" if est <= TEXT_WIDTH_PT else "FAIL"}


DEFINES = [("bm PSNR", "bm PSNR:"), (" ± ", "sd:"), ("↑", "↑/↓:"), ("↓", "↑/↓:"), ("*", "*:"), ("†", "†:"),
           ("×)", "×:"), ("±1", "±1"), ("±2", "±2")]
EFFECT_X_RE = re.compile(r"\([^()]*×\)")  # "(+7.9×)": an effect's size in seed noise, one decimal by design


def check_text(t):
    """C15: American spelling; true minus signs; leading zeros; the decimals per column; a title and a note; the
    note defines every abbreviation and symbol the table uses."""
    probs = []
    texts = t.texts()
    joined = " ".join(texts)
    probs += [f"British spelling: {x}" for x in rs.british_hits(joined)]
    probs += [f"ASCII minus: {m.group(0)!r}" for m in re.finditer(r"(?<![\w.])-\d", joined)]
    probs += [f"no leading zero: {m.group(0)!r}" for m in re.finditer(r"(?<![\d])\.\d", joined)]
    for i, c in enumerate(t.cols):
        if c.nd is None:
            continue
        for r in t.rows:
            if "cells" not in r:
                continue
            for num in re.findall(r"\d[\d,]*(?:\.\d+)?", EFFECT_X_RE.sub("", RTable.inline(r["cells"][i], "csv"))):
                nd = len(num.split(".")[1]) if "." in num else 0
                if nd != c.nd:
                    probs.append(f"column {c.head!r}: {num} has {nd} decimals, not {c.nd}")
    if not t.title.strip() or not t.words["note"].strip():
        probs.append("no title or no note")
    notes = t.words["note"] + " " + " ".join(x for _, x in t.words["footnotes"])
    body = " ".join([*[c.head for c in t.cols], *[x for r in t.rows if "cells" in r for x in r["cells"]]])
    for sym, need in DEFINES:
        if sym in body and need not in notes:
            probs.append(f"{sym!r} used but the notes do not define it ({need!r})")
    return probs


def check_names(t):
    """C17: every code name in the table is in the glossary (Table `variants` is checked once it is built)."""
    names = {r["cells"][i] for r in t.rows if "cells" in r for i, c in enumerate(t.cols) if c.code}
    spans = [*[x for r in t.rows for x in (r["cells"] if "cells" in r else [r["group"]])], t.words["note"],
             *[x for _, x in t.words["footnotes"]]]
    # code spans that name a model or variant (file names such as `rung2_state.json` are not names)
    names |= {m for s in spans for m in re.findall(r"`([a-z][a-z0-9]*)`", s)}
    return [f"{x}: not in report_style.GLOSSARY" for x in sorted(names) if x not in rs.GLOSSARY]


# ------------------------------------------------------------------ build one table, with its checks
def resolve(text):
    import report_print_figures as pf

    def sub(m):
        kind, k = m.group(1), m.group(2)
        if kind == "tab":
            if k not in NUMBER:
                raise KeyError(f"[[tab:{k}]]: not in TABLES")
            return f"Table {rs.roman(NUMBER[k])}"
        if k not in pf.NUMBER:
            raise KeyError(f"[[fig:{k}]]: not in report_print_figures.FIGURES")
        return f"Fig. {pf.NUMBER[k]}"
    return rs.PLACEHOLDER_RE.sub(sub, text)


def render_all(t):
    return {"md": t.md(), "csv": t.csv_rows(), "tex": t.tex(), "html": t.html()}


def build(key, ctx):
    t = BUILDERS[key](ctx)
    t2 = BUILDERS[key](Ctx2(ctx))  # C7: a second build from the same loaded data must render identically
    r1, r2 = render_all(t), render_all(t2)
    checks, probs = {}, []
    checks["C7_determinism"] = "pass" if r1 == r2 else "FAIL"
    if r1 != r2:
        probs.append("C7 two builds differ")
    w = t.words
    all_text = " ".join([w["title"], w["note"], *[x for _, x in w["footnotes"]], w["does"], *w["say"],
                         *w["limits"]])
    left = rs.unregistered_numbers(all_text, t.numbers.texts(), rc.STRUCTURAL)
    checks["C3_words"] = {"unregistered": left, "numbers": len(t.numbers.items)}
    probs += [f"C3 number not from a source: {x}" for x in left]
    c14 = check_width(t)
    checks["C14_width"] = c14
    if c14["result"] != "pass":
        probs.append(f"C14 too wide: {c14['with_margin_pt']} pt > {TEXT_WIDTH_PT} pt")
    c15 = check_text(t) + [f"British spelling in the words: {x}" for x in rs.british_hits(all_text)]
    checks["C15_text"] = c15 or "pass"
    probs += [f"C15 {x}" for x in c15]
    c16 = []
    if f"[[tab:{key}]]" not in " ".join(w["say"]):
        c16.append("no lead-in sentence cites the table")
    for x in re.findall(r"\[\[(?:fig|tab):[a-z0-9_]+\]\]", all_text):
        try:
            resolve(x)
        except KeyError as e:
            c16.append(str(e))
    checks["C16_numbering"] = c16 or "pass"
    probs += [f"C16 {x}" for x in c16]
    c17 = check_names(t)
    checks["C17_names"] = c17 or "pass (glossary; Table variants not built yet)"
    probs += [f"C17 {x}" for x in c17]
    return {"table": t, "render": r1, "checks": checks, "problems": probs}


class Ctx2(Ctx):
    """The same loaded runs and files, with its own C11 list (the second build's comparisons are not counted)."""

    def __init__(self, base):
        super().__init__()
        self._runs, self._j, self._t2, self.inputs = base._runs, base._j, base._t2, set()


# ------------------------------------------------------------------ assembly
def rel(p):
    return Path(p).resolve().relative_to(REPO).as_posix()


def stem(key):
    return f"{'appendix' if PRIORITY[key] == 'appendix' else 'body'}/{NUMBER[key]:02d}_{key}"


def write_text(p, s, enc="utf-8"):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding=enc, newline="\n") as f:
        f.write(s)


def table_captions_md(parts):
    out = ["# Report tables: titles, notes and talking points (M8)", "",
           "Generated by `Luminance-GS/examples/report_tables.py`; a rerun overwrites this file. Every number below "
           "is read from the file named under \"Numbers used\" (check C3); every table value equals its source to "
           "1e-9 (check C11).", "",
           "## How to use it", "",
           "- **Word:** open `tables_word.html` in Word and copy a table into the draft (or save it as `.docx`). "
           "Then References → Insert Caption → New Label \"TABLE\"; Numbering → \"I, II, III\"; Position "
           "\"Above selected item\". Center the caption and put the title on the next line in Small Caps. Paste the "
           "notes below the table.",
           "- **LaTeX:** `\\input{tables_preamble.tex}` in the preamble and `\\input{tables.tex}` (or one "
           "`body/NN_key.tex`) in the text; IEEEtran prints \"TABLE N\" and sets the title in small caps.",
           "- Code names are monospace in every format (`\\texttt{}`, Consolas).", "",
           "## Name glossary", "", "| Code name | Readable name |", "|---|---|"]
    out += [f"| `{k}` | {v} |" for k, v in rs.GLOSSARY.items()]
    out += ["", "## Nomenclature", "", "pending (batch TD writes the symbols and abbreviations, each with the "
            "section that defines it).", "",
            "## Tables", "", "| Table | Key | Section | Priority | Files | Status |", "|---|---|---|---|---|---|"]
    for k in ORDER:
        status = "built" if k in parts else f"not built yet (batch {BATCH[k]})"
        files = f"`{stem(k)}.tex`, `.html`, `.csv`, `.md`" if k in parts else "—"
        out.append(f"| {rs.roman(NUMBER[k])} | `{k}` | {SECTION[k]} | {PRIORITY[k]} | {files} | {status} |")
    for k in ORDER:
        if k not in parts:
            continue
        p = parts[k]
        w = p["words"]
        out += ["", "---", "", f"#### TABLE {rs.roman(NUMBER[k])}: `{k}` · Section {SECTION[k]} · {PRIORITY[k]}", "",
                f"**Files:** `{stem(k)}.tex`, `.html`, `.csv`, `.md`", "",
                f"**Title** (above the table): {w['title']}", "",
                "**Notes** (below the table):", "", f"- Note: {resolve(w['note'])}"]
        out += [f"- <sup>{a}</sup> {resolve(x)}" for a, x in w["footnotes"]]
        out += ["", f"**What the title and notes do:** {resolve(w['does'])}", "",
                "**What to say about it in the text:**", ""]
        out += [f"- {resolve(s)}" for s in w["say"]]
        out += ["", "**Numbers used:**", ""]
        seen = set()
        for x in p["numbers"]:
            tag = (x["text"], x["key"])
            if tag in seen:
                continue
            seen.add(tag)
            v = x["value"]
            val = "" if v is None or isinstance(v, list) else f" (= {v:.6g})"
            out.append(f"- {x['text']}{val}: `{x['source']}`, `{x['key']}`")
        out += ["", f"**Sources of the table's values:** " + ", ".join(f"`{s}`" for s in p["sources"]), "",
                "**Limits:**", ""] + [f"- {resolve(s)}" for s in w["limits"]]
    return "\n".join(out) + "\n"


PREAMBLE = ("% Packages for tables.tex (generated by Luminance-GS/examples/report_tables.py, M8)\n"
            "\\usepackage{booktabs}\n\\usepackage{threeparttable}\n\\usepackage{longtable}\n\\usepackage{array}\n")


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", metavar="KEY")
    ap.add_argument("--batch", choices=["TA", "TB", "TC", "TD", "TE"])
    ap.add_argument("--appendix", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.list:
        for k in ORDER:
            print(f"TABLE {rs.roman(NUMBER[k]):>6}  {k:<18} {SECTION[k]:<7} {PRIORITY[k]:<8} {BATCH[k]}  "
                  f"{'builder ready' if k in BUILDERS else 'not built yet'}")
        return 0
    t0 = time.time()
    snap0 = rs.snapshot_finished()
    for k in ORDER:
        if not rs.section_ok(SECTION[k]):
            raise SystemExit(f"[report_tables] {k}: section {SECTION[k]} not in report_style.SECTIONS")
    if a.only:
        keys = a.only
    elif a.batch:
        keys = [k for k in ORDER if BATCH[k] == a.batch]
    elif a.appendix:
        keys = [k for k, _ in APPENDIX]
    elif a.selftest:
        keys = ["main"]
    else:
        keys = ORDER
    unknown = [k for k in keys if k not in NUMBER]
    if unknown:
        raise SystemExit(f"[report_tables] not in TABLES: {unknown}")
    for k in keys:
        if k not in BUILDERS:
            print(f"[report_tables] TABLE {rs.roman(NUMBER[k])} {k}: not built yet")
    todo = [k for k in keys if k in BUILDERS]

    ctx = Ctx()
    if a.selftest:
        r = ctx.runs()[("LOM", "rung2id")][("bike", 1)]
        r["val"] = {**r["val"], "psnr_gtmean": fnum(r["val"]["psnr_gtmean"]) + 1e-6}
    built = {k: build(k, ctx) for k in todo}
    bad11 = [x for x in ctx.c11 if not x["ok"]]
    n_num = sum(1 for x in ctx.c11 if x["abs_diff"] is not None)
    worst = max((x["abs_diff"] for x in ctx.c11 if x["abs_diff"] is not None), default=0.0)
    print(f"[report_tables] C11: {len(ctx.c11)} comparisons ({n_num} numbers, max |Δ| {worst:.1e}; "
          f"{len(ctx.c11) - n_num} printed cells against the protected CSVs); {len(bad11)} differ")
    if a.selftest:
        ok = len(bad11) > 0
        print(f"[report_tables] --selftest: one value moved by 1e-6 -> C11 "
              f"{'fails, as it must' if ok else 'still passes: the check is broken'}; nothing written")
        return 0 if ok else 1
    c12 = check_paper()
    print(f"[report_tables] C12 (paper_reported.csv): {c12['result']}; {c12['rows']} rows, "
          f"{c12['five_scene_mean_checks']} five-scene means, {c12['table1_vs_table6']} Table 1 rows checked")
    for x in c12["warnings"]:
        print(f"[report_tables] C12 warning: {x}")
    problems = [f"{k}: {p}" for k, b in built.items() for p in b["problems"]]
    problems += [f"C11 {x['table']} {x['what']}: {x['mine']!r} vs {x['theirs']!r}" for x in bad11]
    bad13 = [x for x in ctx.c13 if not x["ok"]]
    print(f"[report_tables] C13: {len(ctx.c13)} printed verdicts against T2; {len(bad13)} differ")
    problems += [f"C13 {x['table']} {x['id']}: prints {x['printed']!r}, T2 says {x['T2']!r}" for x in bad13]
    problems += [f"C12 {p}" for p in c12["problems"]]
    if problems:
        raise SystemExit("[report_tables] checks failed; nothing written:\n  " + "\n  ".join(problems))

    out = refuse_finished(a.out, "report_tables")
    if not (out.parent == RESULTS.resolve() and out.name.startswith("report_tables")):
        raise SystemExit(f"[report_tables] refusing to write to {out}: only results/report_tables*/")
    for k, b in built.items():
        t, r = b["table"], b["render"]
        s = out / stem(k)
        write_text(s.with_suffix(".md"), r["md"])
        write_text(s.with_suffix(".tex"), r["tex"])
        write_text(s.with_suffix(".html"), html_page(f"TABLE {t.number}", r["html"]))
        s.parent.mkdir(parents=True, exist_ok=True)
        with open(s.with_suffix(".csv"), "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(r["csv"])
        part = {"key": k, "number": NUMBER[k], "words": t.words, "numbers": t.numbers.items, "sources": t.sources,
                "checks": b["checks"], "tex": r["tex"], "html": r["html"], "built": time.strftime("%Y-%m-%d")}
        write_text(out / "parts" / f"{k}.json", json.dumps(part, indent=1, ensure_ascii=False, default=float))

    parts, c16 = {}, []
    for p in sorted((out / "parts").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if d["key"] not in NUMBER:
            c16.append(f"{d['key']}: no longer in TABLES (delete its files)")
        elif d["number"] != NUMBER[d["key"]]:
            c16.append(f"{d['key']}: built as TABLE {rs.roman(d['number'])}, now {rs.roman(NUMBER[d['key']])}: rerun")
        else:
            parts[d["key"]] = d
    built_order = [k for k in ORDER if k in parts]
    write_text(out / "tables.tex", "% Generated by Luminance-GS/examples/report_tables.py (M8); a rerun overwrites "
               "it. Needs tables_preamble.tex.\n\n" + "\n".join(parts[k]["tex"] for k in built_order))
    write_text(out / "tables_preamble.tex", PREAMBLE)
    write_text(out / "tables_word.html", html_page("Report tables (M8)", "\n".join(parts[k]["html"]
                                                                                   for k in built_order)))
    write_text(out / "table_captions.md", table_captions_md(parts))

    snap1 = rs.snapshot_finished()
    c1 = "pass" if snap1 == snap0 else "FAIL"
    outputs = sorted(p for p in out.rglob("*") if p.is_file() and p.name not in ("manifest.json", "checks.json"))
    manifest = {
        "script": rel(__file__), "date": time.strftime("%Y-%m-%d %H:%M"),
        "code_sha256": {f: rs.sha256_file(EXAMPLES / f) for f in
                        ["report_tables.py", "report_style.py", "report_captions.py", "report_print_figures.py"]
                        + REUSED if (EXAMPLES / f).exists()},
        "inputs_sha256": {rel(p): rs.sha256_file(p) for p in sorted(ctx.inputs | {PAPER}, key=str)},
        "outputs_sha256": {p.relative_to(out).as_posix(): rs.sha256_file(p) for p in outputs},
    }
    checks = {
        "C1_protected_unchanged": {"result": c1, "files": len(snap0),
                                   "method": "size and mtime of every file in protected.FINISHED, before and after; "
                                             "sha256 of every input in manifest.json"},
        "C11_values": {"n": len(ctx.c11), "numbers": n_num, "max_abs_diff": worst, "tol": TOL, "result": "pass"},
        "C12_paper": c12,
        "C13_verdicts": {"n": len(ctx.c13), "result": "pass" if ctx.c13 else "n/a (no built table prints a verdict)",
                         "checked": ctx.c13},
        "C16_numbering": c16 or "pass",
        "tables": {k: parts[k]["checks"] for k in built_order},
    }
    write_text(out / "manifest.json", json.dumps(manifest, indent=1, ensure_ascii=False))
    write_text(out / "checks.json", json.dumps(checks, indent=1, ensure_ascii=False, default=float))
    print(f"[report_tables] wrote {len(built)} table(s); assembled {len(parts)} of {len(ORDER)} into {rel(out)} in "
          f"{time.time() - t0:.0f} s; C1 {c1}; C16 {'pass' if not c16 else c16}")
    return 0 if c1 == "pass" and not c16 else 1


if __name__ == "__main__":
    sys.exit(main())
