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
          "vexp_analyze.py", "paths.py", "utils.py", "run_rung0.py", "e10_runs.py", "rung2.py",
          "simple_trainer_ours.py", "final_figures.py", "rung05_analyze.py"]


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
    """width: a wrapped column of that many points (LaTeX p{}, ragged right; HTML width); None: as wide as its text.
    ident: the column holds identifiers (flags, field names, hashes, file names), not model names (check C17 skips
    it)."""

    def __init__(self, head, align="c", code=False, foot=None, nd=None, width=None, ident=False):
        self.head, self.align, self.code, self.foot, self.nd, self.width = head, align, code, foot, nd, width
        self.ident = ident

    def spec(self):
        if self.width is None:
            return self.align
        return f">{{\\raggedright\\arraybackslash}}p{{{self.width:g}pt}}"


class RTable:
    """Columns, rows (a row is {"group": label} or {"cells": [...], "foot": {col: letter}}), and the words."""

    def __init__(self, key, cols, rows, words, numbers, sources, long=False):
        self.key, self.cols, self.rows, self.words, self.numbers, self.sources = key, cols, rows, words, numbers, \
            sources
        self.number = rs.roman(NUMBER[key])
        self.title = words["title"]
        self.long = long  # LaTeX: a longtable (it breaks across pages, the header repeated), notes below it

    def mark(self, foot, fmt):
        if fmt == "tex":
            return f"\\textsuperscript{{{foot}}}" if self.long else f"\\tnote{{{foot}}}"
        return {"md": f"<sup>{foot}</sup>", "html": f"<sup>{foot}</sup>", "csv": ""}[fmt]

    # -- inline text: `code` spans, footnote marks
    @staticmethod
    def inline(text, fmt):
        out = []
        for p in re.split(r"(`[^`]*`)", text):
            if p.startswith("`"):
                c = p[1:-1]
                out.append({"md": f"`{c}`", "tex": "\\texttt{" + tex(c) + "}",
                            "html": '<span class="code">' + " ".join(  # a browser breaks at "-": keep "--flag value" whole
                                f'<span style="white-space:nowrap">{html.escape(g)}</span>' if g.startswith("--")
                                else html.escape(g) for g in re.split(r" (?=--)", c)) + "</span>",
                            "csv": c}[fmt])
            else:
                out.append({"md": p, "tex": tex(p), "html": html.escape(p), "csv": p}[fmt])
        return "".join(out)

    def cell(self, text, code, foot, fmt):
        s = f"`{text}`" if code else text
        s = self.inline(s, fmt)
        if foot:
            s += self.mark(foot, fmt)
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
            s += self.mark(c.foot, fmt)
        return s

    def note_lines(self, fmt):
        lines = [("", f"Note: {self.words['note']}")] + [(a, t) for a, t in self.words["footnotes"]]
        return [(a, self.inline(resolve(t), fmt)) for a, t in lines]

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

    def tex_rows(self):
        out, first = [], True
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
        return out

    def tex_long(self):
        """A longtable (needs one-column mode, as LaTeX appendices usually are): the caption and header on the first
        page, the header again on every later page, the notes after the table."""
        spec = "@{}" + "".join(c.spec() for c in self.cols) + "@{}"
        nc = len(self.cols)
        head = " & ".join(self.head(c, "tex") for c in self.cols) + " \\\\"
        out = [f"% TABLE {self.number}: {self.key} (generated by Luminance-GS/examples/report_tables.py, M8; "
               "a longtable)", "\\begingroup", "\\footnotesize", f"\\begin{{longtable}}{{{spec}}}",
               f"\\caption{{{tex(self.title)}}}\\label{{tab:{self.key}}} \\\\", "\\toprule", head, "\\midrule",
               "\\endfirsthead",
               f"\\multicolumn{{{nc}}}{{@{{}}l}}{{\\textit{{Table {self.number}, continued}}}} \\\\", "\\toprule", head,
               "\\midrule", "\\endhead",
               "\\midrule", f"\\multicolumn{{{nc}}}{{@{{}}r}}{{\\textit{{Continued on the next page}}}} \\\\",
               "\\endfoot", "\\bottomrule", "\\endlastfoot"]
        out += self.tex_rows()
        out += ["\\end{longtable}"]
        for a, t in self.note_lines("tex"):
            out.append("\\par\\noindent " + ("\\textsuperscript{" + a + "}~" if a else "") + t)
        out += ["\\par", "\\endgroup"]
        return "\n".join(out) + "\n"

    def tex(self):
        if self.long:
            return self.tex_long()
        spec = "@{}" + "".join(c.spec() for c in self.cols) + "@{}"
        out = [f"% TABLE {self.number}: {self.key} (generated by Luminance-GS/examples/report_tables.py, M8)",
               "\\begin{table}[!t]", "\\centering", "\\begin{threeparttable}", f"\\caption{{{tex(self.title)}}}",
               f"\\label{{tab:{self.key}}}", "\\footnotesize", f"\\begin{{tabular}}{{{spec}}}", "\\toprule",
               " & ".join(self.head(c, "tex") for c in self.cols) + " \\\\", "\\midrule"]
        out += self.tex_rows()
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
                    f'<td style="text-align:{al[c.align]};{last}vertical-align:top;">'  # rows read from their top line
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
def near_threshold(k, e):
    """A rule check (H1 rule, M2 plan 6.5) on the worse side but within 2× noise whose one-decimal × would read as the
    threshold itself ('−2.0×' with no † looks like a failure that was missed: buu's SSIM in H1, Bart's answer 9 to the
    G1 guide, 2026-12-14). Such a × is printed to two decimals."""
    worse = e["diff"] > 0 if k == "lpips" else e["diff"] < 0
    return worse and not e["real"] and abs(float(f"{e['x_noise']:.1f}")) >= 2.0


def eff_near(e, nd):
    """eff() with the × to two decimals (no * : such an effect is not real)."""
    e = ft.norm(e)
    if e["real"]:
        raise SystemExit(f"[eff_near] a real effect is never printed this way: {e}")
    return f"{ft.fnd(e['diff'], nd)} ({rs.uminus(format(e['x_noise'], '+.2f'))}×)"


def h1_panel(ctx, key, effs, decide_only=False):
    """Rows for one panel: each scene's effects, † on a failed check (decision scenes only); returns rows, fails and
    the checks printed to two decimals (near_threshold)."""
    import report_print_figures as pf
    rows, fails, near = [], {}, []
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
            if g in DECIDE and k in RULE_NAME and near_threshold(k, ft.norm(e[k])):
                if RULE_NAME[k] in f:
                    raise SystemExit(f"[{key}] {g} {k}: within 2× noise but marked as a failed check")
                near.append((g, k))
                cells.append(eff_near(e[k], nd))
                continue
            cells.append(eff(e[k], nd) + ("†" if RULE_NAME.get(k) in f else ""))
        rows.append({"cells": cells, "foot": foot})
    return rows, fails, near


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
    rows_a, fails_a, near_a = h1_panel(ctx, key, r1)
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
    rows_b, fails_b, near_b = h1_panel(ctx, key, effs_b)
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
    rows_c, fails_c, near_c = h1_panel(ctx, key, effs_c, decide_only=True)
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
         "H1_verdict": t2_field(n, ctx, "H1", "Verdict"), "H1b_verdict": t2_field(n, ctx, "H1b", "Verdict"),
         "near": bool(near_a or near_b or near_c)}  # a flag for the note's sentence on two-decimal ×, not a number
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
    rows, fails, near = h1_panel(ctx, key, effs)
    if near:  # this table's note does not explain a two-decimal ×; h1_checks' does
        raise SystemExit(f"[{key}] checks near the 2× threshold {near}: add the h1_checks note's sentence here")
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


# ------------------------------------------------------------------ batch TB: sections V and VI
TRAINER = EXAMPLES / "simple_trainer_ours.py"
LOG = REPO / "docs" / "RESEARCH_LOG.md"
GUIDES = EXAMPLES.parent / "Implementation_guides"
DATA = EXAMPLES.parent / "data"
SRC_TR = "Luminance-GS/examples/simple_trainer_ours.py"


def source_hits(ctx, path, pattern):
    text = Path(path).read_text(encoding="utf-8")
    ctx.inputs.add(Path(path))
    return re.findall(pattern, text, re.M)


def source_one(ctx, path, pattern, what):
    hits = source_hits(ctx, path, pattern)
    if len(hits) != 1:
        raise SystemExit(f"[report_tables] {what}: {len(hits)} matches of {pattern!r} in {Path(path).name}")
    return hits[0]


def thousands(x):
    return f"{x:,}"


def lom_rung2_state(ctx, scene, seed=0):
    p = RESULTS / "rung2" / f"{scene}_rung2id_seed{seed}" / "diagnostics" / "rung2_state.json"
    ctx.inputs.add(p)
    return json.loads(p.read_text(encoding="utf-8"))


def train_views(ctx, root, scene):
    p = root / scene / "transforms_train.json"
    ctx.inputs.add(p)
    return [Path(f["file_path"]).name for f in json.loads(p.read_text(encoding="utf-8"))["frames"]]


def test_views(ctx, root, scene):
    p = root / scene / "transforms_test.json"
    ctx.inputs.add(p)
    return [Path(f["file_path"]).name for f in json.loads(p.read_text(encoding="utf-8"))["frames"]]


# ------------------------------------------------------------------ TABLE: params
def tab_params(ctx):
    """Official counts from the modules built on the CPU as Runner.__init__ builds them (no training), the global curve
    and color basis sizes parsed from the trainer; OneCurve-GS from each LOM run's rung2_state.json; all checked
    against T1's per-scene counts and rung2_analyze.OFFICIAL_CURVE_PARAMS."""
    from utils import CrossAttention, CrossAttention_Curve
    key, n = "params", rs.Numbers()
    ctx.inputs.add(EXAMPLES / "utils.py")
    g = int(source_one(ctx, TRAINER, r"curve = torch\.linspace\(0, 1, (\d+)\)\.unsqueeze\(0\)\.cuda\(\)\s+# Luminance "
                                     r"Curve", "the official global curve"))
    a1 = source_one(ctx, TRAINER, r"self\.axis1_para = \[torch\.nn\.Parameter\(torch\.tensor\(\[([\d., ]+)\]\)",
                    "axis1")
    a2 = source_one(ctx, TRAINER, r"self\.axis2_para = \[torch\.nn\.Parameter\(torch\.tensor\(\[([\d., ]+)\]\)",
                    "axis2")
    basis = len(a1.split(",")) + len(a2.split(","))
    bias = sum(p.numel() for p in CrossAttention().parameters())
    shape = sum(p.numel() for p in CrossAttention_Curve().parameters())
    fixed = g + bias + shape
    ctx.cmp(key, "official fixed part = rung2_analyze.OFFICIAL_CURVE_PARAMS", fixed, OFFICIAL_CURVE_PARAMS)
    ftj = ctx.J("final_tables")
    t1 = ftj["T1"]["LOM"]
    lom, one = [], []
    for i, sc in enumerate(ft.SCENES):
        N = len(train_views(ctx, DATA / "LOM_full", sc))
        lom.append(fixed + basis * N)
        ctx.cmp(key, f"{sc}: official count vs T1", lom[-1], t1["official"]["pooled"]["params"][i])
        for s in ft.SEEDS:
            st = lom_rung2_state(ctx, sc, s)
            if st["N"] != N or st["n_params"] != st["K"] + st["N"] + 1:
                raise SystemExit(f"[params] {sc} seed {s}: rung2_state.json K {st['K']} N {st['N']} "
                                 f"n_params {st['n_params']} (training views {N})")
        one.append(st["n_params"])
        ctx.cmp(key, f"{sc}: rung2id count vs T1", one[-1], t1["rung2id"]["pooled"]["params"][i])
        ctx.cmp(key, f"{sc}: rung2 count vs T1", one[-1], t1["rung2"]["pooled"]["params"][i])
    K = st["K"]
    mins = {m: t1[m]["pooled"]["minutes_mean"] for m in ft.MODELS}
    src_t1 = "results/final_tables/numbers.json"
    cols = [Col("Component", "l"), Col("Luminance-GS\n(`official`, `detach`)", "r"), Col("OneCurve-GS\n(`rung2`, "
                                                                                          "`rung2id`)", "r")]
    rows = [{"group": "Curve parameters"},
            {"cells": ["global curve (one value per level)", thousands(g), "—"]},
            {"cells": ["bias network", thousands(bias), "—"]},
            {"cells": ["shape network", thousands(shape), "—"]},
            {"cells": ["color basis, per training view", str(basis), "—"]},
            {"cells": [f"shared curve F (K increments)", "—", str(K)]},
            {"cells": ["exposure s_k, per training view", "—", "1"]},
            {"cells": ["shape prior γ", "—", "1"]},
            {"cells": ["total for N training views", f"{thousands(fixed)} + {basis}N", f"{K} + N + 1"]},
            {"cells": ["total on LOM (five scenes)", f"{thousands(min(lom))}–{thousands(max(lom))}",
                       f"{min(one)}–{max(one)}"]},
            {"group": "Cost (LOM, mean of the runs)"},
            {"cells": ["minutes per 10k-step run", f"{mins['official']:.1f}, {mins['detach']:.1f}",
                       f"{mins['rung2']:.1f}, {mins['rung2id']:.1f}"]}]
    w = {"ratio": n.add(f"{round(min(a / b for a, b in zip(lom, one)), -2):,.0f}–"
                        f"{round(max(a / b for a, b in zip(lom, one)), -2):,.0f}", None, src_t1,
                        "T1/LOM params per scene: official / rung2id, rounded to hundreds"),
         "lom": n.add(f"{thousands(min(lom))}–{thousands(max(lom))}", lom, src_t1, "T1/LOM/official/pooled/params"),
         "one": n.add(f"{min(one)}–{max(one)}", one, src_t1, "T1/LOM/rung2id/pooled/params"),
         "K": n.add(str(K), K, "results/rung2/<scene>_rung2id_seed<s>/diagnostics/rung2_state.json", "K"),
         "basis": n.add(str(basis), basis, SRC_TR, "axis1_para (3) + axis2_para (2)"),
         "fixed": n.add(thousands(fixed), fixed, "CrossAttention, CrossAttention_Curve built on the CPU; "
                                                  "the trainer's global curve", "sum of numel")}
    for m in ft.MODELS:
        w[f"min_{m}"] = n.add(f"{mins[m]:.1f}", mins[m], src_t1, f"T1/LOM/{m}/pooled/minutes_mean")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src_t1, SRC_TR, "Luminance-GS/examples/utils.py",
                                              "results/rung2/*_rung2id_seed*/diagnostics/rung2_state.json"])


# ------------------------------------------------------------------ TABLE: variants
# One phrase per variant: what it changes, and the flags it must have (checked against run_rung0.VARIANTS, or E10's
# runner) so a phrase cannot drift from the code.
VARIANT_CHANGE = {
    "official": ("nothing: the reference", []),
    "detach": ("the pseudo-target is detached from the image loss", ["--detach_pseudo_target"]),
    "frozenbasis": ("the per-view color basis frozen at RGB", ["--freeze_color_basis"]),
    "detachcurve": ("only the curve detached inside the pseudo-target", ["--detach_curve_in_target"]),
    "detachexp": ("`detach`, with the dark render scaled by the measured exposure",
                  ["--detach_pseudo_target", "--dark_branch", "measured"]),
    "rung2": ("one shared curve F and one exposure per view; F starts at the HE-CDF", ["--curve_model", "rung2"]),
    "rung2exp": ("`rung2`, with the dark render scaled by 2^(−s_k)", ["--curve_model", "rung2", "--dark_branch",
                                                                       "model"]),
    "rung2id": ("`rung2`, with F starting at the identity", ["--curve_model", "rung2", "--rung2_F_init", "identity"]),
    "rung2idexp": ("`rung2id`, with the dark render scaled by 2^(−s_k)",
                   ["--curve_model", "rung2", "--rung2_F_init", "identity", "--dark_branch", "model"]),
    "rung2att": ("`rung2`, with the image loss reaching the s_k", ["--curve_model", "rung2", "--rung2_attach", "s"]),
    "rung2noprior": ("`rung2` without the γ shape prior", ["--curve_model", "rung2", "--rung2_prior", "none"]),
    "rung2idlum": ("`rung2id`, F on the gray level, RGB scaled by the ratio",
                   ["--curve_model", "rung2", "--rung2_F_init", "identity", "--rung2_color", "luminance"]),
    "rung2idmix": ("`rung2id`, half RGB and half luminance",
                   ["--curve_model", "rung2", "--rung2_F_init", "identity", "--rung2_color", "mix"]),
    "rung3": ("`rung2id`, with two zone curves mixed per pixel",
              ["--curve_model", "rung2", "--rung2_F_init", "identity", "--rung3_zones", "2"]),
    "rung3b": ("`rung3`, with anchored zone targets",
               ["--curve_model", "rung2", "--rung2_F_init", "identity", "--rung3_zones", "2", "--rung3_target",
                "anchored"]),
    "rung3bt": ("`rung3b`, with the two curves tied (control)",
                ["--curve_model", "rung2", "--rung2_F_init", "identity", "--rung3_zones", "2", "--rung3_target",
                 "anchored", "--rung3_curves", "tied"]),
    "enhraw": ("`rung2id` trained on raw Zero-DCE outputs as fixed targets", "raw"),
    "enhfit": ("`rung2id` trained on Zero-DCE fitted through the shared curve", "fit"),
    "enhfitrgb": ("as `enhfit`, fitted per channel", "fitrgb"),
    "r2idfix": ("`rung2id` trained on its own targets, frozen (control)", "r2idfix_seed{seed}"),
}


def tab_variants(ctx):
    import e10_runs
    import run_rung0
    key, n = "variants", rs.Numbers()
    ctx.inputs |= {EXAMPLES / "run_rung0.py", EXAMPLES / "e10_runs.py"}
    used = {}
    for eid, _, roots, _ in ft.EXPERIMENTS:
        for _, vs in roots:
            for v in vs:
                code = "official" if v == "baseline" else v
                used.setdefault(code, [])
                if eid not in used[code]:
                    used[code].append(eid)
    if set(used) != set(VARIANT_CHANGE):
        raise SystemExit(f"[variants] EXPERIMENTS and VARIANT_CHANGE differ: {set(used) ^ set(VARIANT_CHANGE)}")
    rows = [{"group": "Luminance-GS and its cells"}]
    groups = {"rung2": "OneCurve-GS (Rung 2) and its ablations", "rung3": "Two-zone curves (Rung 3 and 3b)",
              "enhraw": "Future-work pilot (E10): fixed targets on `rung2id`"}
    for code, (what, flags) in VARIANT_CHANGE.items():
        if code in groups:
            rows.append({"group": groups[code]})
        run_name = rs.RUN_NAME.get(code, code)
        if isinstance(flags, str):
            ctx.cmp(key, f"{code}: e10_runs.KIND", e10_runs.KIND[code], flags)
        else:
            ctx.cmp(key, f"{code}: run_rung0.VARIANTS", " ".join(run_rung0.VARIANTS[run_name]), " ".join(flags))
        if code not in rs.GLOSSARY:
            raise SystemExit(f"[variants] {code}: not in the glossary")
        rows.append({"cells": [code, rs.GLOSSARY[code], what, ", ".join(used[code])]})
    cols = [Col("Code name", "l", code=True), Col("Readable name", "l", width=118), Col("What it changes", "l",
                                                                                        width=128),
            Col("Used in", "l", width=62)]
    w = {"n": n.add(str(len(VARIANT_CHANGE)), len(VARIANT_CHANGE), "Luminance-GS/examples/final_tables.py",
                    "EXPERIMENTS: distinct variants")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, ["Luminance-GS/examples/final_tables.py (EXPERIMENTS)",
                                              "Luminance-GS/examples/run_rung0.py (VARIANTS)",
                                              "Luminance-GS/examples/e10_runs.py (KIND)",
                                              "Luminance-GS/examples/report_style.py (GLOSSARY)"])


# ------------------------------------------------------------------ TABLE: hypotheses
# One short sentence per confirmatory reading, written from the text T2's "Pre-registered" names; the second field is
# a phrase that must occur in that text (the plan section, or the log entry of that date), so the source exists.
RULES = {
    "old H3": ("If freezing the basis explains most", "Supported if freezing the color basis explains about 75% or "
               "more of the bm detach gain where that gain is real, or removes the hue flips."),
    "H1": ("**H1 (LOM):** supported if", "Supported if, in each of buu, chair, sofa and bike, bm PSNR is not below "
           "−2× noise and SSIM and LPIPS are not worse beyond 2× noise (12 checks)."),
    "H2": ("**Supported:** the pooled curve-model main effect", "Supported if the pooled curve-model main effect on "
           "bm PSNR is real and positive, LPIPS is not worse beyond noise, and the effect is positive in most "
           "informative scenes; between 1× and 2× noise, more seeds before concluding."),
    "H1b": ("**H1b (E3;", "The H1 rule's 12 checks, with the noise of seeds 3–5 only; it does not change H1."),
    "H1-over": ("**H1-over (E6;", "The H1 rule for `rung2` − `detach` on the overexposed photos, reported next to "
                "the low-light verdict, never merged with it."),
    "H2b(a)": ("(a) the init main effect", "Confirmed if the init main effect (four-cell noise) on pooled bm PSNR is "
               "real and positive with LPIPS not worse; within 2×: not confirmed; real and negative: reversed."),
    "H2b(b)": ("(b) the H2 rule with the identity cells", "H2's rule with the identity-init cells; between 1× and "
               "2× noise reads \"inconclusive\", with no extra seeds."),
    "H3": ("**H3 (E2;", "Helps: on either set, pooled bm PSNR higher or LPIPS lower beyond 2× noise. Harm signals: a "
           "decision scene's bm PSNR, bike's hue, the leak, the s_k slope. Verdict: helps, hurts, mixed or no "
           "effect."),
    "E5": ("**\"Fixes\"** if both hold", "Fixes: bike's hue error on the ±1 set falls beyond 2× noise and no "
           "decision scene loses bm PSNR beyond 2× on LOM or ±1; fixes at a cost: the hue falls but a scene loses; "
           "otherwise no fix."),
    "E5 adopt": ("**Adoption into M6's base:**", "`rung2idlum` replaces `rung2id` as M6's base only if E5 fixes and "
                 "pooled SSIM and LPIPS are not worse beyond 2× noise on either set."),
    "H4": ("**Help:** on either set", "Help: on either set, pooled bm PSNR higher or LPIPS lower beyond 2× noise; "
           "four harm signals (a decision scene's bm PSNR, the pooled metrics, the pseudo-targets' error, the leak "
           "and s_k slope). Verdict as for H3."),
    "H4b": ("M6's help rule and harms 1–4, applied to L_a", "H4's help rule and four harm signals, applied to "
            "L_a = `rung3b` − `rung3bt`."),
    "H4c": ("**Explained:** on both sets", "Explained: on both sets, the interaction I = L_a − L_z exceeds 2× its "
            "four-arm noise and R′ = 1 − L_a/L_z is at least 0.75; partly: I beyond 2× on one set; not explained: "
            "on neither."),
    "E8 R1": ("closes: |Δ50| ≤ 2× noise and < 0.27 dB", "Δ50 against Δ10 = +0.540 dB: closes if Δ50 is within "
              "±2× noise and smaller than 0.27 dB in size; otherwise inconclusive, shrinks, persists or reverses."),
    "H2 ±2": ("**Replication:** H2's rule at ±2", "H2's rule at ±2 stops, on the shared dark-branch column."),
    "E9 I": ("**Primary:** I = ", "Grows if I exceeds 2× its four-arm noise; shrinks if below −2×; otherwise no "
             "change."),
}
# T2's Metric names the number its effect column shows (for H1, the check that failed: an outcome); a rule over the
# 12 checks is described by its metrics instead, so this table shows no outcome
HYP_METRIC = {rid: "bm PSNR, SSIM and LPIPS per decision scene" for rid in ("H1", "H1b", "H1-over")}
PLAN_WRITTEN = {"Rung0.5_diagnostics_plan.md": r"Wrote the Rung 0\.5 plan"}  # plan -> the log title that wrote it
HYP_GROUPS = [("Rung 0.5", ["old H3"]), ("M3", ["H1", "H2"]), ("M5", ["H1b", "H1-over", "H2b(a)", "H2b(b)", "H3"]),
              ("E5", ["E5", "E5 adopt"]), ("M6", ["H4"]), ("M6b", ["H4b", "H4c"]), ("E8 and E9", ["E8 R1", "H2 ±2",
                                                                                                    "E9 I"])]


# Where the report cites a different source than T2's "Pre-registered" (T2 is protected): Bart, 2026-12-14, after
# Table prereg showed that the log entry T2 cites for E5 was committed after E5's first run while the plan section
# holding the same rules was committed before it. Checked in tab_hypotheses and tab_prereg.
PREREG_CITE = {"E5": "E5_luminance_plan.md 4 (2026-11-25)", "E5 adopt": "E5_luminance_plan.md 4 (2026-11-25)"}


def prereg_cite(ctx, rid):
    return PREREG_CITE.get(rid, ctx.t2(rid)["Pre-registered"])


def log_entries(ctx):
    ctx.inputs.add(LOG)
    out = []
    for block in re.split(r"(?m)^### ", LOG.read_text(encoding="utf-8"))[1:]:
        m = re.match(r"(\d{4}-\d{2}-\d{2})(?: to \d{4}-\d{2}-\d{2})?: ([^\n]*)", block)
        if m:
            out.append((m.group(1), m.group(2), block))
    return out


def tab_hypotheses(ctx):
    key, n = "hypotheses", rs.Numbers()
    t2 = ctx.t2()
    conf = [r for r in t2.values() if r["Class"] == "confirmatory"]
    placed = [rid for _, ids in HYP_GROUPS for rid in ids]
    if sorted(placed) != sorted(r["ID"] for r in conf) or set(RULES) != set(placed):
        raise SystemExit("[hypotheses] the groups or RULES do not cover T2's confirmatory rows exactly")
    entries = log_entries(ctx)
    rows, src_check = [], {}
    for label, ids in HYP_GROUPS:
        pre = {prereg_cite(ctx, rid) for rid in ids}
        if len(pre) != 1:
            raise SystemExit(f"[hypotheses] {label}: readings fixed in different places: {pre}")
        pre = pre.pop()
        m_log = re.match(r"log (\d{4}-\d{2}-\d{2}) \((.+)\)$", pre)
        m_plan = re.match(r"(\S+\.md)(?: ([\d.]+))?(?: \((\d{4}-\d{2}-\d{2})\))?$", pre)
        if m_log:
            date = m_log.group(1)
            texts = [b for d, _, b in entries if d == date]
            where = f"log {date}, \"{m_log.group(2)}\""
        elif m_plan:
            p = GUIDES / m_plan.group(1)
            ctx.inputs.add(p)
            texts = [p.read_text(encoding="utf-8")]
            if m_plan.group(2) and not re.search(rf"(?m)^#+ {re.escape(m_plan.group(2))}\b", texts[0]):
                raise SystemExit(f"[hypotheses] {p.name}: no section {m_plan.group(2)}")
            date = m_plan.group(3)
            if date is None:  # old H3: the plan was written on the date of the log entry that wrote it
                hits = [d for d, title, _ in entries if re.match(PLAN_WRITTEN[m_plan.group(1)], title)]
                if len(hits) != 1:
                    raise SystemExit(f"[hypotheses] {label}: no single log entry dates {m_plan.group(1)}")
                date = hits[0]
            sec = f" {m_plan.group(2)}" if m_plan.group(2) else ""
            where = f"`{m_plan.group(1)}`{sec}, {date}"
        else:
            raise SystemExit(f"[hypotheses] {label}: cannot read {pre!r}")
        for rid in ids:
            phrase = PREREG_ALSO[rid][2] if rid in PREREG_CITE else RULES[rid][0]
            if not any(phrase in t for t in texts):
                raise SystemExit(f"[hypotheses] {rid}: {phrase!r} not in {pre}")
            src_check[rid] = pre
        rows.append({"group": f"{label}: fixed in {where}"})
        for rid in ids:
            r = t2[rid]
            metric = HYP_METRIC.get(rid, r["Metric"])
            comp = rs.codeify(rs.americanize(f"{r['Comparison']}; {metric}"))
            pred = "—" if r["Logged prediction"] == "none logged" else r["Logged prediction"]
            rows.append({"cells": [rid, rs.americanize(rs.codeify(r["Claim"])), comp, RULES[rid][1], pred],
                         "foot": {0: "a"} if rid in PREREG_CITE else {}})
    cols = [Col("ID", "l"), Col("Claim", "l", width=88), Col("Comparison; metric", "l", width=84),
            Col("Decision rule", "l", width=132), Col("Logged\nprediction", "l", width=40)]
    w = {"n": n.add(str(len(conf)), len(conf), SRC_T2, "rows with Class = confirmatory"),
         "n_pred": n.add(str(sum(r["Logged prediction"] != "none logged" for r in conf)), None, SRC_T2,
                         "confirmatory rows with a logged prediction")}
    t2_cites = {t2[rid]["Pre-registered"] for rid in PREREG_CITE}
    if len(t2_cites) != 1:
        raise SystemExit(f"[hypotheses] the overridden readings cite different T2 sources: {t2_cites}")
    w["cite_ids"] = " and ".join(PREREG_CITE)
    w["cite_t2"] = n.add(t2_cites.pop(), None, SRC_T2, "E5/Pre-registered")
    ctx.rules_checked = src_check
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [SRC_T2, "docs/RESEARCH_LOG.md",
                                              "Luminance-GS/Implementation_guides/M2_rung2_plan.md",
                                              "Luminance-GS/Implementation_guides/Rung0.5_diagnostics_plan.md"])


# ------------------------------------------------------------------ TABLE: datasets
def tab_datasets(ctx):
    from PIL import Image
    import final_figures as ff
    key, n = "datasets", rs.Numbers()
    g1 = ctx.csv("vexp/dataset/gains.csv")
    g2 = ctx.csv("vexp2/dataset/gains.csv")
    paths_p = RESULTS / "final_figures" / "v1c" / "paths.json"
    ctx.inputs.add(paths_p)
    paths = json.loads(paths_p.read_text(encoding="utf-8"))
    rows, tot_tr, tot_te, errs = [], 0, 0, {}
    for sc in ft.SCENES:
        tr, te = train_views(ctx, DATA / "LOM_full", sc), test_views(ctx, DATA / "LOM_full", sc)
        r1 = [r for r in g1 if r["scene"] == sc]
        r2 = [r for r in g2 if r["scene"] == sc]
        if sorted(r["view"] for r in r1) != sorted(tr) or sorted(r["view"] for r in r2) != sorted(tr):
            raise SystemExit(f"[datasets] {sc}: the manifests' views are not the training views")
        # the overexposure photos are the same views (same file names in over_exp/ as in low/; the extension's case
        # differs on disk, and Windows opens either)
        low = {p.name.lower() for p in (DATA / "LOM_full" / sc / "low").iterdir()}
        over = {p.name.lower() for p in (DATA / "LOM_full" / sc / "over_exp").iterdir()}
        views = {v.lower() for v in tr + te}
        if not views <= low or not views <= over:
            raise SystemExit(f"[datasets] {sc}: a training or test view missing from low/ or over_exp/")
        mean_in = float(np.mean([float(r["mean_in"]) for r in r1]))
        ctx.cmp(key, f"{sc}: mean_in equal in both manifests", mean_in,
                float(np.mean([float(r["mean_in"]) for r in r2])))
        u1 = [float(r["u"]) for r in r1]
        u2 = [float(r["u"]) for r in r2]
        e = max(max(abs(float(r["log2_ratio"]) - float(r["u"])) for r in rr) for rr in (r1, r2))
        errs[sc] = e
        az = paths[sc]["P1"]["azimuth_span_deg"]
        rows.append({"cells": [sc, str(len(tr)), str(len(te)), f"{mean_in:.3f}", f"{az:.1f}",
                               f"{rs.f_num(min(u1), 2)} to {rs.f_num(max(u1), 2, True)}",
                               f"{rs.f_num(min(u2), 2)} to {rs.f_num(max(u2), 2, True)}", f"{e:.3f}",
                               "decides" if sc in DECIDE else "never decides"]})
        tot_tr, tot_te = tot_tr + len(tr), tot_te + len(te)
    rows.append({"cells": ["total", str(tot_tr), str(tot_te), "", "", "", "", "", ""]})
    # image sizes: one stored photo, and one render (what the loader trains and scores on)
    ph = DATA / "LOM_full" / "bike" / "low" / train_views(ctx, DATA / "LOM_full", "bike")[0]
    rd = ff.run_dir("bike", "rung2id", ff.MAIN) / "renders" / "val_0000_enh.png"
    ctx.inputs |= {ph, rd}
    with Image.open(ph) as im:
        pw, phh = im.size
    with Image.open(rd) as im:
        rw, rh = im.size
    m1 = json.loads((RESULTS / "vexp" / "dataset" / "gains.json").read_text(encoding="utf-8"))["meta"]
    src_g = "results/vexp/dataset/gains.json"
    cols = [Col("Scene", "l"), Col("Training\nviews", "r"), Col("Test\nviews", "r"), Col("Mean input\nlevel", "r",
                                                                                         nd=3),
            Col("Azimuth\nspan (°)", "r", nd=1), Col("u_k range,\n±1 set", "c"), Col("u_k range,\n±2 set", "c"),
            Col("Max error\n(stops)", "r", nd=3), Col("Role", "l")]
    w = {"photo": n.add(f"{pw} × {phh}", (pw, phh), rel(ph), "PIL size (W × H)"),
         "render": n.add(f"{rh} × {rw}", (rh, rw), rel(rd), "PIL size, written H × W"),
         "seed": n.add(str(m1["seed"]), m1["seed"], src_g, "meta/seed"),
         "sub": n.add("4:4:4", m1["jpeg"]["subsampling"], src_g, "meta/jpeg/subsampling = 0"),
         "scale": n.add("0–1", None, "results/vexp/dataset/gains.csv", "mean_in: the mean of the 8-bit values / 255"),
         "q": n.add(str(m1["jpeg"]["quality"]), m1["jpeg"]["quality"], src_g, "meta/jpeg/quality"),
         "tr": n.add(str(tot_tr), tot_tr, "data/LOM_full/<scene>/transforms_train.json", "frames"),
         "te": n.add(str(tot_te), tot_te, "data/LOM_full/<scene>/transforms_test.json", "frames")}
    if m1["jpeg"]["subsampling"] != 0 or m1["sampling"] != "stratified":
        raise SystemExit("[datasets] the note says stratified gains and 4:4:4 JPEG")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, ["data/LOM_full/<scene>/transforms_{train,test}.json",
                                              "results/vexp/dataset/gains.csv", "results/vexp2/dataset/gains.csv",
                                              "results/final_figures/v1c/paths.json"])


# ------------------------------------------------------------------ TABLE: training
def tab_training(ctx):
    """Config defaults and the loss line, parsed from the trainer; one cfg.json per core variant (buu, seed 0) checked
    field by field against them."""
    import rung2
    key, n = "training", rs.Numbers()
    runs = ctx.runs()
    cfgs = {}
    for m in ft.MODELS:
        p = runs[("LOM", m)][("buu", 0)]["dir"] / "cfg.json"
        ctx.inputs.add(p)
        cfgs[m] = json.loads(p.read_text(encoding="utf-8"))
    loss_line = source_one(ctx, TRAINER, r"^\s*(loss = loss_regress_low \+ [\d.]+\*loss_regress_enh \+ loss_co \+ "
                                         r"[\d.]+ \* hist_loss)\s*$", "the loss line")
    w_enh, w_curve = re.match(r"loss = loss_regress_low \+ ([\d.]+)\*loss_regress_enh \+ loss_co \+ ([\d.]+) \* "
                              r"hist_loss", loss_line).groups()
    src_text = TRAINER.read_text(encoding="utf-8")
    line_no = 1 + src_text[:src_text.index(loss_line)].count("\n")
    n_levels = int(source_one(ctx, TRAINER, r"curve = torch\.linspace\(0, 1, (\d+)\)\.unsqueeze\(0\)\.cuda\(\)\s+# "
                                            r"Luminance Curve", "the official global curve"))
    step_w = int(source_one(ctx, EXAMPLES / "rung2.py", r"^\s*if step < (\d+):", "curve_weight's step"))

    def same(field, models=ft.MODELS):
        v = {cfgs[m][field] for m in models}
        if len(v) != 1:
            raise SystemExit(f"[training] {field} differs across {models}: {v}")
        return v.pop()

    steps, bs, ssim = same("max_steps"), same("batch_size"), same("ssim_lambda")
    sh, opa = same("sh_degree"), same("init_opa")
    for f, typ in (("max_steps", "int"), ("ssim_lambda", "float")):  # sh_degree is also a function argument
        dflt = source_one(ctx, TRAINER, rf"^\s*{f}: {typ} = ([\d_.e-]+)", f"Config.{f}")
        ctx.cmp(key, f"Config.{f} default = cfg.json", float(dflt.replace("_", "")), float(same(f)))
    # the Gaussians' learning rates (create_splats_with_optimizers)
    glr = {name: source_one(ctx, TRAINER, rf"\(\"{name}\", torch\.nn\.Parameter\({name}\), ([^)]+)\)",
                            f"lr of {name}") for name in ("scales", "quats", "opacities")}
    glr["means3d"] = source_one(ctx, TRAINER, r"\(\"means3d\", torch\.nn\.Parameter\(points\), ([^)]+)\)",
                                "means lr").replace(" * scene_scale", " × scene scale")
    glr["sh0"] = source_one(ctx, TRAINER, r"\(\"sh0\", torch\.nn\.Parameter\(colors\[:, :1, :\]\), ([^)]+)\)", "sh0")
    glr["shN"] = source_one(ctx, TRAINER, r"\(\"shN\", torch\.nn\.Parameter\(colors\[:, 1:, :\]\), ([^)]+)\)", "shN")
    glr["adjust"] = source_one(ctx, TRAINER, r"params\.append\(\(\"adjust_k\", adjust_k, ([^)]+)\)\)", "adjust_k")
    off_lr = re.findall(r"lr=([\d.e-]+) \* math\.sqrt\(cfg\.batch_size\),\s*\n\s*weight_decay=([\d.e-]+)",
                        TRAINER.read_text(encoding="utf-8"))
    if len(off_lr) != 3:
        raise SystemExit(f"[training] the official curve optimizers: {off_lr}")
    (lr_curve, wd_curve), (lr_net, wd_net), (lr_basis, wd_basis) = off_lr
    r2 = {m: cfgs[m] for m in ("rung2", "rung2id")}
    for f in ("rung2_knots", "rung2_knot_spacing", "rung2_s_init", "rung2_lr_F", "rung2_lr_s", "rung2_smooth_lambda",
              "rung2_prior", "rung2_attach", "dark_branch"):
        same(f, ("rung2", "rung2id"))
        dflt = source_one(ctx, TRAINER, rf"^\s*{f}: [^=]+= \"?([\w.e-]+)\"?", f"Config.{f}")
        got = same(f, ("rung2", "rung2id"))
        if isinstance(got, (int, float)):
            ctx.cmp(key, f"Config.{f} default = rung2 cfg.json", float(dflt), float(got))
        else:
            ctx.cmp(key, f"Config.{f} default = rung2 cfg.json", str(dflt), str(got))
    for m in ("official", "detach"):  # the Rung 0 runs predate the M2 flags: their cfg.json has none of them
        if any(k.startswith("rung2_") or k in ("curve_model", "dark_branch") for k in cfgs[m]):
            if cfgs[m].get("curve_model", "official") != "official" or cfgs[m].get("dark_branch", "shared") != \
                    "shared":
                raise SystemExit(f"[training] {m}: not the official curve or the shared dark branch")
    det = {m: cfgs[m].get("detach_pseudo_target", False) for m in ft.MODELS}
    if det != {"official": False, "detach": True, "rung2": False, "rung2id": False}:
        raise SystemExit(f"[training] detach_pseudo_target: {det}")
    F_init = {m: cfgs[m]["rung2_F_init"] for m in ("rung2", "rung2id")}
    if F_init != {"rung2": "cdf", "rung2id": "identity"}:
        raise SystemExit(f"[training] F init: {F_init}")
    seeds = ", ".join(str(s) for s in ft.SEEDS)
    rows = [{"group": "Shared by every model"},
            {"cells": ["training steps; batch size", f"{steps:,}; {bs}", f"{steps:,}; {bs}"]},
            {"cells": ["seeds", f"{seeds} (and 3–5 for H1b)", f"{seeds} (and 3–5 for H1b)"]},
            {"cells": ["SSIM weight λ in L_low and L_enh", f"{ssim:g}", f"{ssim:g}"]},
            {"cells": ["loss weights: L_low, L_enh, L_spa, curve loss", f"1, {w_enh}, 1, {w_curve}",
                       f"1, {w_enh}, 1, {w_curve}"]},
            {"cells": ["Gaussians: SH degree; initial opacity", f"{sh}; {opa:g}", f"{sh}; {opa:g}"]},
            {"cells": ["learning rates: means; scales; rotations; opacities",
                       f"{glr['means3d']}; {glr['scales']}; {glr['quats']}; {glr['opacities']}",
                       f"{glr['means3d']}; {glr['scales']}; {glr['quats']}; {glr['opacities']}"]},
            {"cells": ["learning rates: SH base; SH rest; k and b", f"{glr['sh0']}; {glr['shN']}; {glr['adjust']}",
                       f"{glr['sh0']}; {glr['shN']}; {glr['adjust']}"]},
            {"group": "The curve"},
            {"cells": ["curve learning rate (weight decay)",
                       f"global curve {lr_curve} ({wd_curve}); networks {lr_net} ({wd_net}); color basis {lr_basis} "
                       f"({wd_basis})",
                       f"F and γ {r2['rung2']['rung2_lr_F']:g}; s_k {r2['rung2']['rung2_lr_s']:g} (none)"]},
            {"cells": ["curve shape", f"{n_levels} values plus two networks",
                       f"K = {r2['rung2']['rung2_knots']} increments, {r2['rung2']['rung2_knot_spacing']} knots"]},
            {"cells": ["curve initialization", "identity", "HE-CDF (`rung2`); identity (`rung2id`)"]},
            {"cells": ["exposure initialization", "—", "log2 of the mean brightness ratio, mean zero"]},
            {"cells": ["curve-loss weights: fit w; smoothness; prior",
                       f"w = {rung2.curve_weight(0):g}, then {rung2.curve_weight(step_w):g} from step {step_w:,}; "
                       f"{r2['rung2']['rung2_smooth_lambda']:g}; {rung2.PRIOR_WEIGHT:g} (a network per view)",
                       f"same; {r2['rung2']['rung2_smooth_lambda']:g}; {rung2.PRIOR_WEIGHT:g} (one γ on F)"]},
            {"cells": ["pseudo-target in L_enh", "attached (`official`); detached (`detach`)",
                       "detached (computed without gradient)"]},
            {"cells": ["dark branch", "shared", r2["rung2"]["dark_branch"]]}]
    # the official curve weights come from losses.HistogramPriorLoss; Rung 2 reuses them (rung2.curve_weight)
    cols = [Col("Setting", "l", width=130), Col("Luminance-GS (`official`, `detach`)", "l", width=150),
            Col("OneCurve-GS (`rung2`, `rung2id`)", "l", width=118)]
    w = {"line": n.add(str(line_no), line_no, SRC_TR, "the loss line"),
         "steps": n.add(f"{steps:,}", steps, "results/<root>/buu_<variant>_seed0/cfg.json", "max_steps")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [SRC_TR, "Luminance-GS/examples/rung2.py",
                                              "results/{rung0,rung2}/buu_<variant>_seed0/cfg.json"])


# ------------------------------------------------------------------ TABLE: index
INDEX_SECTION = {"Rung 0": "IV-D", "Rung 0.5": "IV-E", "M1": "IV-F", "M2": "V, VII-C", "M3": "VII-A–C",
                 "M3 5.3": "VII-B", "M5": "VII-B–D, VII-G", "E5": "VII-E", "M6": "VII-F", "M6b": "VII-F",
                 "E7": "VII-E", "E8": "VII-B", "E9": "VII-C", "E10": "X", "A1": "VII-B", "A2": "VII-F",
                 "A3": "VIII", "A4": "X", "A4+": "X"}


def tab_index(ctx):
    key, n = "index", rs.Numbers()
    idx = ctx.csv("final_tables/index.csv")
    if {r["ID"] for r in idx} != set(INDEX_SECTION):
        raise SystemExit("[index] INDEX_SECTION does not cover index.csv")
    for sec in INDEX_SECTION.values():
        for part in re.split(r", ", sec):
            top = part.split("-")[0]
            if top not in rs.SECTIONS:
                raise SystemExit(f"[index] section {part}: not in report_style.SECTIONS")
    rows, gpu, runs, slept = [], 0.0, 0, 0
    for r in idx:
        m = re.match(r"([\d.]+)(?: \(\+(\d+) slept\))?$", r["GPU-h"])
        foot = {}
        if m:
            gpu += float(m.group(1))
            if m.group(2):
                slept += int(m.group(2))
                foot = {3: "a"}
            g = m.group(1)
        elif r["GPU-h"] == "—":
            g = "—"
        else:
            raise SystemExit(f"[index] GPU-h {r['GPU-h']!r}")
        if r["Runs"] != "CPU":
            runs += int(r["Runs"])
        rows.append({"cells": [r["ID"], rs.codeify(rs.americanize(r["Question"])), r["Runs"], g,
                               INDEX_SECTION[r["ID"]]], "foot": foot})
    tot = ctx.J("final_tables")["index_totals"]
    ctx.cmp(key, "runs = index_totals.runs", runs, tot["runs"])
    rows.append({"cells": ["total", "", str(runs), f"{gpu:.1f}", ""], "foot": {3: "b"}})
    src = "results/final_tables/index.csv"
    cols = [Col("ID", "l"), Col("Question", "l", width=210), Col("Runs", "r"), Col("GPU-h", "r", nd=1),
            Col("Section", "l")]
    w = {"logged": n.add(f"{tot['gpu_h_as_logged']:.1f}", tot["gpu_h_as_logged"],
                         "results/final_tables/numbers.json", "index_totals/gpu_h_as_logged"),
         "gpu": n.add(f"{gpu:.1f}", gpu, src, "sum of GPU-h"),
         "runs": n.add(str(runs), runs, src, "sum of Runs"),
         "slept": n.add({1: "one", 2: "two"}.get(slept, str(slept)), slept, src, "(+N slept) notes")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src, "results/final_tables/numbers.json"])


# ------------------------------------------------------------------ batch TC (section IV)
RVP = REPO / "docs" / "repo_vs_paper.md"
DIFFS_KEY = [5, 7, 8, 12, 13, 14]   # the outline's six (plan 7.4)
# "Consequence here": short phrases written from repo_vs_paper.md's "Why each one matters"; every number in a phrase
# must occur in that file (checked)
CONSEQUENCE = {
    5: "Curves came out monotone anyway (shrub at most 5/255); OneCurve-GS makes F monotone by construction",
    7: "Lifts the black level, the inferred cause of the gray look on bike and shrub; OneCurve-GS fixes F(0) = 0",
    8: "With rows 9 and 10 and the ×10 weight, the curve priors dominate the loss; kept unchanged in every model",
    12: "The method section quotes 0.5·L_enh, not equal weights",
    13: "The image loss also trains the curve and the color basis; `detach` stops it (Rung 0, Rung 0.5)",
    14: "The reproduction's runs all used seed 42; every other run uses seeds 0–2",
}


def repo_vs_paper_rows(ctx):
    """The differences table of docs/repo_vs_paper.md: {number: [aspect, paper, repo, where]} (bold removed)."""
    text = RVP.read_text(encoding="utf-8")
    ctx.inputs.add(RVP)
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^\| (\d+) \| (.+) \|\s*$", line)
        if m:
            cells = [c.strip().replace("**", "") for c in m.group(2).split(" | ")]
            if len(cells) != 4:
                raise SystemExit(f"[diffs_key] row {m.group(1)}: {len(cells)} cells, not 4")
            rows[int(m.group(1))] = cells
    return rows, text


def tab_diffs_key(ctx):
    """Six of repo_vs_paper.md's 14 differences, parsed from its table (C11: every printed cell equals the parsed
    source after the American-spelling map); the consequences from CONSEQUENCE, whose numbers must occur in it."""
    key, n = "diffs_key", rs.Numbers()
    rows_src, text = repo_vs_paper_rows(ctx)
    if sorted(rows_src) != list(range(1, len(rows_src) + 1)):
        raise SystemExit(f"[diffs_key] repo_vs_paper.md's rows are not numbered 1..N: {sorted(rows_src)}")
    for k, phrase in CONSEQUENCE.items():
        for num in re.findall(r"\d+(?:\.\d+)?", phrase):
            if num not in text:
                raise SystemExit(f"[diffs_key] consequence {k}: {num} does not occur in repo_vs_paper.md")
    cols = [Col("No.", "c"), Col("Item", "l", width=50), Col("Paper [1]", "l", width=88),
            Col("Released code", "l", width=112), Col("Consequence here", "l", width=104)]
    rows = []
    for k in DIFFS_KEY:
        aspect, paper, repo, _ = (rs.americanize(c) for c in rows_src[k])
        for what, a, b in (("aspect", aspect, rows_src[k][0]), ("paper", paper, rows_src[k][1]),
                           ("repo", repo, rows_src[k][2])):
            ctx.cmp(key, f"row {k} {what}", a, rs.americanize(b))
        rows.append({"cells": [str(k), aspect, paper, repo, CONSEQUENCE[k]]})
    w = {"n": n.add(str(len(DIFFS_KEY)), len(DIFFS_KEY), "docs/repo_vs_paper.md", "rows shown"),
         "N": n.add(str(len(rows_src)), len(rows_src), "docs/repo_vs_paper.md", "rows in the differences table"),
         "rows": n.add(", ".join(str(k) for k in DIFFS_KEY), DIFFS_KEY, "docs/repo_vs_paper.md", "the rows shown")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, ["docs/repo_vs_paper.md"])


def paper_rows(ctx):
    ctx.inputs.add(PAPER)
    with open(PAPER, encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f)]


def tab_reproduction(ctx):
    """The paper's Tables 6 (low light) and 7 (overexposure) against official (runs named baseline), seeds 0-2, from
    the T1 runs; the mean row is T1's pooled value. C11: ours against T1_scenes.csv's printed cells and numbers.json;
    the paper's against paper_reported.csv (C12 checks that file)."""
    import rung0_analyze as r0
    key, n = "reproduction", rs.Numbers()
    ftj = ctx.J("final_tables")
    printed = {(r["Scene"], r["Data"], r["Model"]): r for r in ctx.csv("final_tables/T1_scenes.csv")}
    paper = {(r["condition"], r["scene"]): r for r in paper_rows(ctx) if r["method"] == "Luminance-GS"
             and r["table"] in ("6", "7")}
    mets = [("psnr", 2, "raw PSNR"), ("ssim", 3, "SSIM"), ("lpips", 3, "LPIPS")]
    cols = [Col("Scene", "l"), Col("PSNR (dB) ↑\n[1]", "r", nd=2), Col("\nours", "r", nd=2),
            Col("SSIM ↑\n[1]", "r", nd=3), Col("\nours", "r", nd=3), Col("LPIPS ↓\n[1]", "r", nd=3),
            Col("\nours", "r", nd=3), Col("bm PSNR (dB) ↑\nours", "r", nd=2)]
    rows, w = [], {}
    src_t1 = "results/final_tables/numbers.json"
    for cond, data, label in (("low", "LOM", "(a) Low light"), ("over", "over_exp", "(b) Overexposure")):
        rows.append({"group": label})
        t1 = ftj["T1"][data]["official"]
        for sc in ft.SCENES + ["mean"]:
            g = "pooled" if sc == "mean" else sc
            cells = [sc]
            p = paper[(cond, sc)]
            for k, nd, _ in mets:
                cell = t1[g][k]
                x = per_seed_t1(ctx, data, k, g)
                ctx.cmp(key, f"{data} {g} {k} mean", x.mean(), cell["mean"])
                ctx.cmp(key, f"{data} {g} {k} sd", x.std(ddof=1), cell["sd"])
                if g != "pooled":
                    want = printed[(sc, data, "official")][{"psnr": "raw PSNR", "ssim": "SSIM", "lpips": "LPIPS"}[k]]
                    ctx.cmp(key, f"{data} {sc} {k} vs T1_scenes", ft.pm(x.mean(), x.std(ddof=1), 4 if k != "psnr"
                                                                          else 2), want)
                cells += [f"{float(p[k]):.{nd}f}", ft.pm(x.mean(), x.std(ddof=1), nd)]
            x = per_seed_t1(ctx, data, "psnr_gtmean", g)
            ctx.cmp(key, f"{data} {g} bm mean", x.mean(), t1[g]["psnr_gtmean"]["mean"])
            cells.append(ft.pm(x.mean(), x.std(ddof=1), 2))
            rows.append({"cells": cells})
            if sc == "mean":
                for k, nd, _ in mets:
                    v = per_seed_t1(ctx, data, k, g).mean()
                    w[f"{cond}_{k}_ours"] = n.add(f"{v:.{nd}f}", v, src_t1, f"T1/{data}/official/pooled/{k}/mean")
                    w[f"{cond}_{k}_paper"] = n.add(f"{float(p[k]):.{nd}f}", float(p[k]), "report/paper_reported.csv",
                                                   f"table {p['table']}/Luminance-GS/mean/{k}")
        diffs = {sc: per_seed_t1(ctx, data, "psnr", sc).mean() - float(paper[(cond, sc)]["psnr"]) for sc in ft.SCENES}
        w[f"{cond}_dmin"] = n.add(rs.f_num(min(diffs.values()), 2, True), min(diffs.values()), src_t1,
                                  "ours − [1], raw PSNR, the smallest over scenes")
        w[f"{cond}_dmax"] = n.add(rs.f_num(max(diffs.values()), 2, True), max(diffs.values()), src_t1,
                                  "ours − [1], raw PSNR, the largest over scenes")
        w[f"{cond}_dmin_sc"] = min(diffs, key=diffs.get)
        w[f"{cond}_dmax_sc"] = max(diffs, key=diffs.get)
    # footnote: the seed-42 reproduction (rung0_analyze's reader, checked against the md's averages table)
    ref = r0.load_seed42_reference()
    md = (RESULTS / "reproduction" / "average_results.md").read_text(encoding="utf-8")
    ctx.inputs.add(RESULTS / "reproduction" / "average_results.md")
    rep = []
    for sc in ("buu", "chair", "sofa"):
        v = float(np.mean([x["psnr"] for x in ref[sc]]))
        m = re.search(rf"^\| {sc} \| ([\d.]+) ± ", md, re.M)
        ctx.cmp(key, f"seed-42 {sc} mean vs the averages table", f"{v:.2f}", m.group(1))
        rep.append(f"{sc} {v:.2f}")
        w["n42"] = n.add(str(len(ref[sc])), len(ref[sc]), "results/reproduction/average_results.md", "runs per scene")
    w["rep"] = n.add(", ".join(rep), None, "results/reproduction/average_results.md", "PSNR means, buu chair sofa")
    seed = re.findall(r"set_random_seed\((\d+)\)", md)
    if len(set(seed)) != 1:
        raise SystemExit(f"[reproduction] the seed in average_results.md: {seed}")
    w["seed42"] = n.add(seed[0], int(seed[0]), "results/reproduction/average_results.md", "set_random_seed(…)")
    for cond, t in (("low", "t_low"), ("over", "t_over")):
        tabs = {r["table"] for (c, _), r in paper.items() if c == cond}
        if len(tabs) != 1:
            raise SystemExit(f"[reproduction] {cond}: paper tables {tabs}")
        w[t] = n.add(tabs.pop(), None, "report/paper_reported.csv", f"table of the {cond} rows")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, ["report/paper_reported.csv", src_t1, "results/final_tables/T1_scenes.csv",
                                              "results/reproduction/average_results.md"])


def per_seed_t1(ctx, data, k, g):
    return ft.per_seed(ctx.runs(), (data, "official"), k, g)


def tab_rung0_diag(ctx):
    """Rung 0's per-run CSVs (official, runs named baseline, seeds 0-2, step 10k), aggregated as rung0_analyze does
    (mean over seeds; max for *_max) and checked against rung0/summary/numbers.json (C11). The monotone-fit column is
    dropped (plan 12.3, finding 10; D3)."""
    key, n = "rung0_diag", rs.Numbers()
    base = "rung0/summary/"
    src = {"pca": "pca_per_run.csv", "mono": "monotonicity_per_run_step.csv", "cover": "bin_coverage.csv",
           "spread": "cross_view_spread.csv"}
    data = {k: [r for r in ctx.csv(base + f) if r["variant"] == "baseline" and r.get("step", "10000") == "10000"]
            for k, f in src.items()}
    J = ctx.J("rung0/summary")
    agg_keys = {"pca": ("pca", ["n_views", "pc1_frac", "abs_r_pc1_brightness"]),
                "mono": ("mono_final", ["n_dec_max", "neg_mass_max"]),
                "cover": ("coverage", ["bins_hit_frac_mean"]), "spread": ("spread", ["perbin_std_hit_x255"])}
    vals = {}
    for k, (jk, fields) in agg_keys.items():
        for sc in ft.SCENES:
            rs_ = [r for r in data[k] if r["scene"] == sc]
            if len(rs_) != len(ft.SEEDS):
                raise SystemExit(f"[rung0_diag] {k} {sc}: {len(rs_)} runs")
            ref = next(r for r in J[jk] if r["scene"] == sc and r["variant"] == "baseline")
            for f in fields:
                xs = [float(r[f]) for r in rs_]
                v = max(xs) if f.endswith("_max") else float(np.mean(xs))
                ctx.cmp(key, f"{sc} {f}", v, ref[f])
                vals[(sc, f)] = v
    cols = [Col("Scene", "l"), Col("Training\nviews", "r", nd=0), Col("Decreasing\nsteps, max", "r", nd=0),
            Col("Negative mass,\nmax (1/255)", "r", nd=2), Col("PC1\nshare (%)", "r", nd=1),
            Col("PC1–brightness\ncorrelation (abs.)", "r", nd=3), Col("Cross-view\nspread (1/255)", "r", nd=1),
            Col("Levels\nused (%)", "r", nd=1)]
    rows = []
    for sc in ft.SCENES:
        rows.append({"cells": [sc, f"{vals[(sc, 'n_views')]:.0f}", f"{vals[(sc, 'n_dec_max')]:.0f}",
                               f"{vals[(sc, 'neg_mass_max')] * 255:.2f}", f"{vals[(sc, 'pc1_frac')] * 100:.1f}",
                               f"{vals[(sc, 'abs_r_pc1_brightness')]:.3f}", f"{vals[(sc, 'perbin_std_hit_x255')]:.1f}",
                               f"{vals[(sc, 'bins_hit_frac_mean')] * 100:.1f}"]})
    # the plan's check: Rung0_results.md's quoted ranges hold, per run
    pc = [float(r["pc1_frac"]) for r in data["pca"]]
    ar = [float(r["abs_r_pc1_brightness"]) for r in data["pca"]]
    if not (min(pc) >= 0.992 and max(pc) <= 0.998 and min(ar) >= 0.97):
        raise SystemExit(f"[rung0_diag] the quoted ranges do not hold: PC1 {min(pc)}-{max(pc)}, |r| {min(ar)}")
    s = base + "pca_per_run.csv"
    steps = {r["step"] for r in ctx.csv(base + src["mono"]) if r["variant"] == "baseline"}
    if max(steps, key=int) != "10000":
        raise SystemExit(f"[rung0_diag] the final step is {max(steps, key=int)}, not 10000")
    w = {"step": n.add("10k", 10000, base + src["mono"], "the final step"),
         "L": n.add("255", 255, "Luminance-GS/examples/rung0_analyze.py", "IDENTITY = np.linspace(0, 1, 255)"),
         "pc": n.add(f"{min(pc) * 100:.1f}–{max(pc) * 100:.1f}%", pc, s, "pc1_frac, 15 runs"),
         "r": n.add(f"{min(ar):.3f}", min(ar), s, "abs_r_pc1_brightness, the smallest of 15 runs"),
         "spread": n.add(f"{min(vals[(sc, 'perbin_std_hit_x255')] for sc in ft.SCENES):.1f}–"
                         f"{max(vals[(sc, 'perbin_std_hit_x255')] for sc in ft.SCENES):.1f}", None,
                         base + "cross_view_spread.csv", "perbin_std_hit_x255, scene means"),
         "used": n.add(f"{min(vals[(sc, 'bins_hit_frac_mean')] for sc in ft.SCENES) * 100:.1f}–"
                       f"{max(vals[(sc, 'bins_hit_frac_mean')] for sc in ft.SCENES) * 100:.1f}%", None,
                       base + "bin_coverage.csv", "bins_hit_frac_mean, scene means"),
         "shrub_mass": n.add(f"{vals[('shrub', 'neg_mass_max')] * 255:.1f}", vals[("shrub", "neg_mass_max")] * 255,
                             base + "monotonicity_per_run_step.csv", "shrub, neg_mass_max × 255"),
         "shrub_dec": n.add(f"{vals[('shrub', 'n_dec_max')]:.0f}", vals[("shrub", "n_dec_max")],
                            base + "monotonicity_per_run_step.csv", "shrub, n_dec_max")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [base + f for f in src.values()] + [base + "numbers.json"])


def tab_rung05_shares(ctx):
    """detach_gain_shares.csv, with every share recomputed from the per-run CSV with rung05_analyze.effects and the
    detach gain's × noise from factorial_effects.csv (C11). Shares only where the gain is real."""
    import report_print_figures as pf
    key, n = "rung05_shares", rs.Numbers()
    eff, fe, sh = pf.r05_effects(ctx, key)
    groups = ft.SCENES + ["pooled"]
    cols = [Col("Scene", "l"), Col("Detach gain\n(× noise)", "r"), Col("Curve,\ncut first (%)", "r", nd=0),
            Col("Basis,\nfrozen first (%)", "r", nd=0), Col("Basis,\nfrozen last (%)", "r", nd=0)]
    rows = []
    for m, label, nd in (("psnr_gtmean", "bm PSNR (dB)", 2), ("lpips", "LPIPS", 3)):
        rows.append({"group": label})
        for g in groups:
            e, row, s = eff[(g, m)], fe[(g, m)], sh[(g, m)]
            tot = e["eff"]["detach_total"].mean()
            real = abs(tot) > 2 * e["noise"]
            ctx.cmp(key, f"{g} {m} real", str(real), s["detach_gain_real"])
            x = tot / e["noise"]
            ctx.cmp(key, f"{g} {m} total x", x, float(row["detach_total_x_noise"]))
            v = e["vals"]
            shares = {"share_curve_first": (np.mean(v["detachcurve"]) - np.mean(v["baseline"])) / tot,
                      "share_freeze_first": e["eff"]["freeze_only"].mean() / tot,
                      "share_freeze_last": e["eff"]["basis_given_detached"].mean() / tot}
            cells = [g, f"{ft.fnd(tot, nd)} ({ft.fx(x)})" + ("*" if real else "")]
            for k, sv in shares.items():
                if real:
                    ctx.cmp(key, f"{g} {m} {k}", sv, float(s[k]))
                pct = f"{sv * 100:.0f}"
                cells.append(rs.uminus("0" if pct == "-0" else pct) if real else "—")
            rows.append({"cells": cells})
    src = "results/rung0/summary_rung05/detach_gain_shares.csv"
    p = sh[("pooled", "psnr_gtmean")]
    real = [g for g in ft.SCENES if sh[(g, "psnr_gtmean")]["detach_gain_real"] == "True"]
    cs = [float(sh[(g, "psnr_gtmean")]["share_curve_first"]) for g in real]
    w = {"cs": n.add(f"{min(cs) * 100:.0f}–{max(cs) * 100:.0f}%", cs, src, "share_curve_first, psnr_gtmean, real"),
         "real": ", ".join(real),
         "cs_pooled": n.add(f"{float(p['share_curve_first']) * 100:.0f}%", float(p["share_curve_first"]), src,
                            "pooled/psnr_gtmean/share_curve_first"),
         "bf": n.add(f"{float(p['share_freeze_first']) * 100:.0f}%", float(p["share_freeze_first"]), src,
                     "pooled/psnr_gtmean/share_freeze_first"),
         "bl": n.add(f"{float(p['share_freeze_last']) * 100:.0f}%", float(p["share_freeze_last"]), src,
                     "pooled/psnr_gtmean/share_freeze_last"),
         "full": n.add("100%", 1.0, "definition", "a share equal to the whole detach gain")}
    for sc in ("sofa",):
        w["sofa_lpips"] = n.add(f"{float(sh[(sc, 'lpips')]['share_curve_first']) * 100:.0f}%",
                                float(sh[(sc, "lpips")]["share_curve_first"]), src, "sofa/lpips/share_curve_first")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src, "results/rung0/summary_rung05/factorial_effects.csv",
                                              "results/rung0/summary_rung05/val_metrics_per_run.csv"])


# ------------------------------------------------------------------ batch TD
def approach(method):
    """[1]'s naming: "A + 3DGS" enhances the training photos first, "3DGS + A" the renders (plan 7.4)."""
    if method == "3DGS":
        return "3DGS on the dark photos"
    if method.startswith("3DGS + "):
        return "enhance the renders"
    if method.endswith(" + 3DGS"):
        return "enhance the photos first"
    if "NeRF" in method:
        return "NeRF-based"
    if method == "Luminance-GS":
        return "3DGS with per-view curves"
    raise SystemExit(f"[related_reported] no approach for {method!r}")


def tab_related_reported(ctx):
    """[1]'s Table 6 mean column, from report/paper_reported.csv (C12 checks that file): every row as printed there."""
    key, n = "related_reported", rs.Numbers()
    rows_ = [r for r in paper_rows(ctx) if r["table"] == "6" and r["scene"] == "mean"]
    t1 = {r["method"]: r for r in paper_rows(ctx) if r["table"] == "1"}
    cols = [Col("Method", "l"), Col("Approach", "l"), Col("PSNR (dB) ↑", "r", nd=2), Col("SSIM ↑", "r", nd=3),
            Col("LPIPS ↓", "r", nd=3)]
    rows = []
    for r in rows_:
        for k in ("psnr", "ssim", "lpips"):
            if r["method"] in t1:
                ctx.cmp(key, f"{r['method']} {k}: Table 6 = Table 1", float(r[k]), float(t1[r["method"]][k]))
        cells = [r["method"], approach(r["method"]), f"{float(r['psnr']):.2f}", f"{float(r['ssim']):.3f}",
                 f"{float(r['lpips']):.3f}"]
        for got, k in zip(cells[2:], ("psnr", "ssim", "lpips")):
            ctx.cmp(key, f"{r['method']} {k} printed", got, r[k])
        rows.append({"cells": cells})
    lum = next(r for r in rows_ if r["method"] == "Luminance-GS")
    best_other = max((r for r in rows_ if r["method"] != "Luminance-GS"), key=lambda r: float(r["psnr"]))
    src = "report/paper_reported.csv"
    w = {"n": n.add(str(len(rows)), len(rows), src, "table 6, scene mean: rows"),
         "t": n.add("6", 6, src, "table"), "page": n.add(lum["page"], None, src, "page of table 6"),
         "lum_psnr": n.add(f"{float(lum['psnr']):.2f}", float(lum["psnr"]), src, "table 6/Luminance-GS/mean/psnr"),
         "other": n.add(best_other["method"], None, src, "table 6: the best PSNR after Luminance-GS's"),
         "other_psnr": n.add(f"{float(best_other['psnr']):.2f}", float(best_other["psnr"]), src,
                             f"table 6/{best_other['method']}/mean/psnr"),
         "rep_psnr": n.add(f"{ctx.J('final_tables')['T1']['LOM']['official']['pooled']['psnr']['mean']:.2f}",
                           ctx.J("final_tables")["T1"]["LOM"]["official"]["pooled"]["psnr"]["mean"],
                           "results/final_tables/numbers.json", "T1/LOM/official/pooled/psnr/mean")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, [src])


def tab_oracle(ctx):
    """T4a: A3's pseudo-target bm PSNR per class, from oracle/summary/numbers.json, checked against final_tables'
    T4a.csv (printed) and numbers.json (C11); P1-P5 verdicts against A3's and T2's (C13)."""
    key, n = "oracle", rs.Numbers()
    o, ftj = ctx.J("oracle/summary"), ctx.J("final_tables")
    printed = {r["Class"]: r for r in ctx.csv("final_tables/T4a.csv")}
    groups = ft.SCENES + ["pooled", "pooled_no_shrub"]
    cols = [Col("Class", "l"), Col("What", "l")] + [Col(g, "r", nd=2) for g in ft.SCENES] + \
        [Col("Pooled", "r", nd=2), Col("W/o\nshrub", "r", nd=2)]
    rows = [{"group": "(a) Fitted to the ground truth (bounds)"}]
    what = {"O-R2": "one shared curve + exposure (Rung 2's class)", "O-view": "one curve per view",
            "O-R3": "two zone curves (Rung 3's class)", "O-RGB": "one curve per channel",
            "O-lum": "one curve on luminance", "actual": "`rung2id`'s own pseudo-targets"}
    for c in ("O-R2", "O-view", "O-R3", "O-lum", "O-RGB", "actual"):
        if c == "actual":
            rows.append({"group": "(b) Trained model (no ground truth)"})
        cells = [c, what[c]]
        for g in groups:
            v = o["bm"][c][g]
            ctx.cmp(key, f"{c} {g} vs final_tables", v, ftj["T4"]["T4a"][c][g])
            col = {"pooled": "pooled", "pooled_no_shrub": "w/o shrub"}.get(g, g)
            ctx.cmp(key, f"{c} {g} printed", f"{v:.2f}", printed[c][col])
            cells.append(f"{v:.2f}")
        rows.append({"cells": cells})
    w = {}
    for p in ("P1", "P2", "P3", "P4", "P5"):
        w[p] = ctx.verdict(key, f"A3 {p}", o["verdicts"][p])
    w["class"] = t2_field(n, ctx, "A3 P1", "Class")
    w["dO"] = n.add(f"{o['gaps_bm']['O-R2 − actual']['pooled']:.2f}", o["gaps_bm"]["O-R2 − actual"]["pooled"],
                    "results/oracle/summary/numbers.json", "gaps_bm/O-R2 − actual/pooled")
    w["d3"] = n.add(rs.f_num(o["gaps_bm"]["O-R3 − O-R2"]["pooled"], 2, True), o["gaps_bm"]["O-R3 − O-R2"]["pooled"],
                    "results/oracle/summary/numbers.json", "gaps_bm/O-R3 − O-R2/pooled")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, ["results/oracle/summary/numbers.json", "results/final_tables/T4a.csv"])


ENH_ROWS = [("enh_zerodce", "Zero-DCE", "enhfit/summary"), ("enh_SCI", "SCI", "enhfit/summary"),
            ("enh_MBLLEN", "MBLLEN", "enhfit/summary"), ("enh_IAT", "IAT", "enhfit/summary_more"),
            ("enh_LLVE", "LLVE", "enhfit/summary_more"), ("enh_RetiNexNet", "RetinexNet", "enhfit/summary_more")]


def tab_enhancers(ctx):
    """T4b: each enhancer's gaps recomputed from its summary's bm table (Q1 = O-R2(T_a) − actual; Q2a = O-R2(T_a) −
    T_a; Q2b = O-R2(T_a) − O-view(T_a); Q3 = O-RGB(T_a) − O-R2(T_a), chair; S1 = O-R2(T_a) − Zero-DCE's) against the
    stored gaps and T4b.csv's printed cells (C11); Zero-DCE's verdicts and S1's against T2 (C13)."""
    key, n = "enhancers", rs.Numbers()
    printed = {r["Enhancer"]: r for r in ctx.csv("final_tables/T4b.csv")}
    cols = [Col("Enhancer", "l"), Col("Year", "r", nd=0), Col("Q1\npooled", "l"), Col("Q2a\npooled", "l"),
            Col("Q2b\npooled", "l"), Col("Q3\nchair", "l"), Col("S1 vs\nZero-DCE", "l")]
    rows = []
    z = ctx.J("enhfit/summary_more")["bm"]["enh_zerodce:a:O-R2"]
    for e, name, src in ENH_ROWS:
        J = ctx.J(src)
        if e == "enh_zerodce":
            rows.append({"group": "(a) A4, pre-registered (Zero-DCE decides; SCI and MBLLEN reported the same way)"})
        if e == "enh_IAT":
            rows.append({"group": "(b) A4+ step 1, LOM's other enhancers"})
        b, rd = J["bm"], J["readings"]["by_enhancer"][e]
        gaps = {"Q1": b[f"{e}:a:O-R2"]["pooled"] - b["actual"]["pooled"],
                "Q2a": b[f"{e}:a:O-R2"]["pooled"] - b[f"{e}:a:raw"]["pooled"],
                "Q2b": b[f"{e}:a:O-R2"]["pooled"] - b[f"{e}:a:O-view"]["pooled"],
                "Q3": b[f"{e}:a:O-RGB"]["chair"] - b[f"{e}:a:O-R2"]["chair"]}
        cells = [name, printed[name]["Year"]]
        for q, v in gaps.items():
            ctx.cmp(key, f"{name} {q}", v, rd["gaps"][q]["chair" if q == "Q3" else "pooled"])
            txt = f"{ft.fnd(v, 2)} {rd['verdict'][q]}"
            ctx.cmp(key, f"{name} {q} printed", txt, printed[name][f"{q} ({'chair' if q == 'Q3' else 'pooled'})"])
            if e == "enh_zerodce":
                ctx.verdict(key, f"A4 {q}", rd["verdict"][q])
            cells.append(txt)
        if src.endswith("summary_more"):
            s1 = b[f"{e}:a:O-R2"]["pooled"] - z["pooled"]
            ctx.cmp(key, f"{name} S1", s1, J["S1"][e]["gaps"]["pooled"])
            txt = f"{ft.fnd(s1, 2)} {J['S1'][e]['verdict']}"
        else:
            txt = "—"
        ctx.cmp(key, f"{name} S1 printed", txt, printed[name]["S1 vs Zero-DCE"])
        cells.append(txt)
        rows.append({"cells": cells})
    beats = [nm for e, nm, s in ENH_ROWS if ctx.J(s)["readings"]["by_enhancer"][e]["verdict"]["Q1"] == "beats"]
    w = {"s1": ctx.verdict(key, "A4+ S1", ctx.t2("A4+ S1")["Verdict"]), "beats": " and ".join(beats),
         "class": t2_field(n, ctx, "A4 Q1", "Class"), "thr": n.add("0.5", 0.5, "A4_enhancer_target_plan.md",
                                                                   "±0.5 dB decides Q1, Q2a, Q2b, Q3")}
    for e, name, src in ENH_ROWS:
        w[f"year_{name}"] = n.add(printed[name]["Year"], None, "results/final_tables/T4b.csv", f"{name}/Year")
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, ["results/enhfit/summary/numbers.json",
                                              "results/enhfit/summary_more/numbers.json",
                                              "results/final_tables/T4b.csv"])


def tab_e10(ctx):
    """T4c: E10's readings from enhfit/summary_e10/numbers.json, pooled over five scenes, printed as final_tables
    prints effects, checked against T4c.csv (C11) and T2 (effects and verdicts, C13)."""
    key, n = "e10", rs.Numbers()
    J = ctx.J("enhfit/summary_e10")
    printed = {r["Reading"]: r for r in ctx.csv("final_tables/T4c.csv")}
    mets = [("psnr_gtmean", "bm PSNR\n(dB)", 2), ("psnr", "PSNR\n(dB)", 2), ("ssim", "SSIM", 4), ("lpips", "LPIPS", 4)]
    cols = [Col("ID", "l"), Col("Comparison", "l", width=50)] + [Col(h, "r") for _, h, _ in mets] + \
        [Col("Verdict", "l"), Col("Logged\nguess", "l")]
    rows = []
    for rid in ("R0", "R1", "R1b", "R2", "R3"):
        rd, ef = J["readings"][rid], J["effects"][rid]["pooled"]
        cells = [rid, rs.codeify(rd["comparison"])]
        for m, h, nd in mets:
            txt = eff(ef[m], nd)
            ctx.cmp(key, f"{rid} {m} printed", txt, printed[rid][{"psnr_gtmean": "bm PSNR", "psnr": "raw PSNR",
                                                                   "ssim": "SSIM", "lpips": "LPIPS"}[m]])
            cells.append(txt)
        t2 = ctx.t2(f"E10 {rid}")
        ctx.cmp(key, f"{rid} effect vs T2", ft.fnd(ef["psnr_gtmean"]["diff"], 2), t2["Effect"])
        cells.append(ctx.verdict(key, f"E10 {rid}", rd["verdict"]))
        cells.append(printed[rid]["Guess"])
        rows.append({"cells": cells})
    r1 = J["effects"]["R1"]["pooled"]
    want = {"psnr_gtmean": 1, "psnr": -1, "ssim": -1, "lpips": -1}  # the talking point: bm and LPIPS better, raw and SSIM worse
    for m, sgn in want.items():
        e_ = ft.norm(r1[m])
        if not (abs(e_["diff"]) > 2 * e_["noise"] and e_["diff"] * sgn > 0):
            raise SystemExit(f"[e10] the talking point's direction for R1 {m} does not hold")
    w = {"class": t2_field(n, ctx, "E10 R1", "Class")}
    words = rc.TABLE_TEXT[key](w)
    return RTable(key, cols, rows, words, n, ["results/enhfit/summary_e10/numbers.json",
                                              "results/final_tables/T4c.csv", SRC_T2])


# ------------------------------------------------------------------ batch TE (appendix tables)
def break_code(s, limit=30):
    """A long `A.b` code span is split after its last dot into `A.` `b`, so a narrow column can wrap it."""
    def sub(m):
        c = m.group(1)
        if len(c) <= limit or "." not in c:
            return m.group(0)
        a, b = c.rsplit(".", 1)
        return f"`{a}.` `{b}`"
    return re.sub(r"`([^`]+)`", sub, s)


def tab_diffs_full(ctx):
    """All of repo_vs_paper.md's differences with their code locations (C11: every printed cell equals the parsed
    source after the American-spelling map, and the split of long code spans undone); diffs_key's rows marked (a)."""
    key, n = "diffs_full", rs.Numbers()
    rows_src, _ = repo_vs_paper_rows(ctx)
    if sorted(rows_src) != list(range(1, len(rows_src) + 1)):
        raise SystemExit(f"[diffs_full] repo_vs_paper.md's rows are not numbered 1..N: {sorted(rows_src)}")
    cols = [Col("No.", "c"), Col("Item", "l", width=44), Col("Paper [1]", "l", width=72),
            Col("Released code", "l", width=100), Col("Where in the code", "l", width=145, ident=True)]
    rows = []
    for k in sorted(rows_src):
        cells = [rs.americanize(c) for c in rows_src[k]]
        cells[3] = break_code(cells[3])
        for what, a, b in zip(("aspect", "paper", "repo", "where"), cells, rows_src[k]):
            ctx.cmp(key, f"row {k} {what}", a.replace("` `", ""), rs.americanize(b))
        rows.append({"cells": [str(k), *cells], "foot": {0: "a"} if k in DIFFS_KEY else {}})
    w = {"N": n.add(str(len(rows_src)), len(rows_src), "docs/repo_vs_paper.md", "rows in the differences table"),
         "n_key": n.add(str(len(DIFFS_KEY)), len(DIFFS_KEY), "docs/repo_vs_paper.md", "rows in Table diffs_key")}
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, ["docs/repo_vs_paper.md"])


def tab_variants_flags(ctx):
    """Every variant's flags, verbatim from run_rung0.VARIANTS (C11 against VARIANT_CHANGE) or, for E10's arms, from
    e10_runs (KIND, BASE, the --targets default)."""
    import e10_runs
    import run_rung0
    key, n = "variants_flags", rs.Numbers()
    ctx.inputs |= {EXAMPLES / "run_rung0.py", EXAMPLES / "e10_runs.py"}
    ctx.cmp(key, "e10_runs.BASE = run_rung0.VARIANTS['rung2id']", " ".join(e10_runs.BASE),
            " ".join(run_rung0.VARIANTS["rung2id"]))
    tdir = source_one(ctx, EXAMPLES / "e10_runs.py",
                      r'ap\.add_argument\("--targets", type=Path, default=ENHFIT / "(\w+)"\)', "--targets default")
    every = source_one(ctx, EXAMPLES / "run_rung0.py", r'("--data_dir", str\(data / scene\), "--exp_name", args\.exp_name, '
                                                       r'"--result_dir", str\(run_dir\),)', "the per-run flags")
    rest = source_one(ctx, EXAMPLES / "run_rung0.py", r'("--seed", str\(seed\), "--max_steps", str\(args\.max_steps\), '
                                                      r'"--diagnostics",)', "the per-run flags")
    per_run = re.findall(r'"(--\w+)"', every + rest)
    if per_run != ["--data_dir", "--exp_name", "--result_dir", "--seed", "--max_steps", "--diagnostics"]:
        raise SystemExit(f"[variants_flags] run_rung0's per-run flags: {per_run}")
    groups = {"rung2": "OneCurve-GS (Rung 2) and its ablations", "rung3": "Two-zone curves (Rung 3 and 3b)",
              "enhraw": "Future-work pilot (E10): fixed targets on `rung2id`"}
    rows = [{"group": "Luminance-GS and its cells"}]
    for code, (_, flags) in VARIANT_CHANGE.items():
        if code in groups:
            rows.append({"group": groups[code]})
        if isinstance(flags, str):
            kind = e10_runs.KIND[code]
            ctx.cmp(key, f"{code}: e10_runs.KIND", kind, flags)
            script = "e10_train.py"
            fl = (f"--pseudo_target_dir results/enhfit/{tdir} --e10_kind {kind.replace('{seed}', 'S')} "
                  + " ".join(e10_runs.BASE))
        else:
            got = run_rung0.VARIANTS[rs.RUN_NAME.get(code, code)]
            ctx.cmp(key, f"{code}: run_rung0.VARIANTS", " ".join(got), " ".join(flags))
            script = "simple_trainer_ours.py"
            fl = " ".join(got) or "(none)"
        rows.append({"cells": [code, script, fl]})
    cols = [Col("Code name", "l", code=True), Col("Script", "l", code=True, ident=True),
            Col("Flags", "l", code=True, ident=True, width=236)]
    w = {"n": n.add(str(len(VARIANT_CHANGE)), len(VARIANT_CHANGE), "Luminance-GS/examples/final_tables.py",
                    "EXPERIMENTS: distinct variants"),
         "per_run": ", ".join(f"`{f}`" for f in per_run)}
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, ["Luminance-GS/examples/run_rung0.py (VARIANTS)",
                                                              "Luminance-GS/examples/e10_runs.py (KIND, BASE)"])


def t1_cells(ctx, key, label, m, g, ref):
    """One T1-style row's value cells for a scene or a pool, recomputed from the runs and compared with the printed
    CSV row and numbers.json (C11)."""
    runs, ftj = ctx.runs(), ctx.J("final_tables")
    if (label, m) not in runs:
        cells = ["not run"] * len(METRICS) + ["—", "—"]
        for (k, _), t in zip(METRICS, cells):
            ctx.cmp(key, f"{label} {g} {m} {k}", t, ref[ft.MNAME[k]])
        return cells
    cells, j = [], ftj["T1"][label][m][g]
    for k, _ in METRICS:
        x = ft.per_seed(runs, (label, m), k, g)
        t = ft.pm(x.mean(), x.std(ddof=1), ft.MND[k])
        ctx.cmp(key, f"{label} {g} {m} {k} printed", t, ref[ft.MNAME[k]])
        ctx.cmp(key, f"{label} {g} {m} {k} mean", x.mean(), j[k]["mean"])
        cells.append(t)
    p = j["params"]
    cells.append(thousands(p[0]) if len(p) == 1 else f"{thousands(min(p))}–{thousands(max(p))}")
    cells.append(f"{j['minutes_mean']:.1f}")
    ctx.cmp(key, f"{label} {g} {m} params", cells[-2], ref["Curve params"])
    ctx.cmp(key, f"{label} {g} {m} minutes", cells[-1], ref["Min/run"])
    return cells


def t1_cols(first):
    return first + [Col(h, nd=ft.MND[k]) for k, h in METRICS] + [Col("Curve\nparams"), Col("Min/run", nd=1)]


def tab_main_scenes(ctx):
    key, n = "main_scenes", rs.Numbers()
    printed = {(r["Scene"], r["Data"], r["Model"]): r for r in ctx.csv("final_tables/T1_scenes.csv")}
    rows = []
    for (label, *_), letter in zip(ft.SETS, "abcd"):
        rows.append({"group": f"({letter}) {GROUP[label]}"})
        for sc in ft.SCENES:
            for m in ft.MODELS:
                rows.append({"cells": [sc, m] + t1_cells(ctx, key, label, m, sc, printed[(sc, label, m)])})
    n_rows = sum("cells" in r for r in rows)
    if n_rows != len(printed):
        raise SystemExit(f"[main_scenes] {n_rows} rows, T1_scenes.csv has {len(printed)}")
    w = {"n": n.add(str(n_rows), n_rows, "results/final_tables/T1_scenes.csv", "rows")}
    return RTable(key, t1_cols([Col("Scene", "l"), Col("Model", "l", code=True)]), rows, rc.TABLE_TEXT[key](w), n,
                  ["results/final_tables/T1_scenes.csv", "results/final_tables/numbers.json"], long=True)


def tab_main_no_shrub(ctx):
    key, n = "main_no_shrub", rs.Numbers()
    printed = {(r["Data"], r["Model"]): r for r in ctx.csv("final_tables/T1_no_shrub.csv")}
    rows = []
    for label, *_ in ft.SETS:
        rows.append({"group": GROUP[label]})
        for m in ft.MODELS:
            rows.append({"cells": [m] + t1_cells(ctx, key, label, m, "pooled_no_shrub",
                                                 printed[(ft.SET_NOTE[label], m)])})
    # the models' order by pooled bm PSNR, with and without shrub, per data set (for the talking point)
    runs, differ = ctx.runs(), []
    for label, *_ in ft.SETS:
        ms = [m for m in ft.MODELS if (label, m) in runs]
        order = {g: sorted(ms, key=lambda m: -ft.per_seed(runs, (label, m), "psnr_gtmean", g).mean())
                 for g in ("pooled", "pooled_no_shrub")}
        if order["pooled"] != order["pooled_no_shrub"]:
            differ.append(label)
    w = {"scenes": ", ".join(ft.MEMBERS["pooled_no_shrub"]), "differ": differ}
    return RTable(key, t1_cols([Col("Model", "l", code=True)]), rows, rc.TABLE_TEXT[key](w), n,
                  ["results/final_tables/T1_no_shrub.csv", "results/final_tables/numbers.json"])


CLASS_GROUP = [("confirmatory", "Confirmatory"), ("pre-registered exploratory", "Pre-registered exploratory"),
               ("post hoc", "Post hoc")]


def t2_rows(ctx, key):
    """T2's rows, each checked field by field against final_tables/numbers.json (C11)."""
    t2j = {r["ID"]: r for r in ctx.J("final_tables")["T2"]}
    every = list(ctx.t2().values())
    if sorted(r["Class"] for r in every) != sorted(r["Class"] for r in every if r["Class"] in dict(CLASS_GROUP)):
        raise SystemExit(f"[{key}] a class outside {list(dict(CLASS_GROUP))}")
    for r in every:
        j = t2j[r["ID"]]
        for f, v in r.items():
            if f in j:
                ctx.cmp(key, f"T2.csv = numbers.json: {r['ID']} {f}", v, j[f])
    return every, t2j


def tab_scorecard_full_a(ctx):
    key, n = "scorecard_full_a", rs.Numbers()
    every, t2j = t2_rows(ctx, key)
    rows, counts = [], {}
    for cls, label in CLASS_GROUP:
        sel = [r for r in every if r["Class"] == cls]
        counts[cls] = len(sel)
        rows.append({"group": label})
        for r in sel:
            if r["Effect"] != "—":
                e, nd = t2j[r["ID"]]["effect"], len(r["Effect"].split(".")[1])
                ctx.cmp(key, f"T2 {r['ID']} Effect from its diff", ft.fnd(e["diff"], nd), r["Effect"])
                ctx.cmp(key, f"T2 {r['ID']} × noise from its x_noise", ft.fx(e["x_noise"]), r["× noise"])
            rows.append({"cells": [r["ID"], rs.codeify(rs.americanize(r["Comparison"])), rs.americanize(r["Metric"]),
                                   r["Effect"], r["Noise"], r["× noise"], ctx.verdict(key, r["ID"], r["Verdict"])]})
    cols = [Col("ID", "l"), Col("Comparison", "l", width=98), Col("Metric", "l", width=78), Col("Effect", "r"),
            Col("Noise", "r"), Col("×", "r"), Col("Verdict", "l", width=56)]
    w = {"n_all": n.add(str(len(every)), len(every), SRC_T2, "rows")}
    for cls, p in (("confirmatory", "n_conf"), ("pre-registered exploratory", "n_expl"), ("post hoc", "n_post")):
        w[p] = n.add(str(counts[cls]), counts[cls], SRC_T2, f"rows with Class = {cls}")
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, [SRC_T2, "results/final_tables/numbers.json"], long=True)


def tab_scorecard_full_b(ctx):
    key, n = "scorecard_full_b", rs.Numbers()
    every, _ = t2_rows(ctx, key)
    rows, prev = [], None
    for r in every:
        if r["Source"] != prev:
            rows.append({"group": f"From `{r['Source']}`"})
            prev = r["Source"]
        if r["Logged prediction"] == "none logged":
            pred = "—"
        else:
            if r["Matched"] not in ("yes", "no"):
                raise SystemExit(f"[scorecard_full_b] {r['ID']}: Matched {r['Matched']!r}")
            pred = f"{r['Logged prediction']} ({'matched' if r['Matched'] == 'yes' else 'not matched'})"
        rows.append({"cells": [r["ID"], rs.codeify(rs.americanize(r["Claim"])), pred,
                               rs.codeify(rs.americanize(r["Note"])), rs.americanize(prereg_cite(ctx, r["ID"]))],
                     "foot": {4: "a"} if r["ID"] in PREREG_CITE else {}})
    cols = [Col("ID", "l"), Col("Claim", "l", width=88), Col("Logged prediction", "l", width=64),
            Col("Note", "l", width=86), Col("Pre-registered", "l", width=98)]
    preds = [r for r in every if r["Logged prediction"] != "none logged"]
    w = {"n_pred": n.add(str(len(preds)), len(preds), SRC_T2, "rows with a logged prediction"),
         "n_match": n.add(str(sum(r["Matched"] == "yes" for r in preds)), None, SRC_T2, "rows with Matched = yes"),
         "cite_t2": n.add(ctx.t2("E5")["Pre-registered"], None, SRC_T2, "E5/Pre-registered")}
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, [SRC_T2, "results/final_tables/numbers.json"], long=True)


T3_RID.update({"Rung 3: two zone curves (M6, H4)": "H4", "curves free vs tied (M6b, H4b)": "H4b"})


def tab_t3t4_rest(ctx):
    """Every T3 and T4 table is in the body except the Rung 3 rows of T3b, which [[tab:rung3]] shows as bm PSNR
    only: T3b in full (plan 7.4), every cell recomputed from its summary (C11)."""
    key = "t3t4_rest"
    _, rows_in = ft.T3["T3b"]
    cols, rows, n, _ = t3_grouped(ctx, key, "T3b", {r[0] for r in rows_in})
    if sum("cells" in r for r in rows) != len(rows_in):
        raise SystemExit("[t3t4_rest] not every T3b row is printed")
    w = {"n": n.add(str(len(rows_in)), len(rows_in), "results/final_tables/T3b.csv", "rows")}
    for rid in ("H4", "H4b", "E5", "E7"):
        w[f"{rid}_verdict"] = t2_field(n, ctx, rid, "Verdict")
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n,
                  sorted({f"results/{r[0]}/numbers.json" for r in rows_in}) + ["results/final_tables/T3b.csv"])


def tab_dose_scenes(ctx):
    """E9 per scene: each OneCurve-GS model minus detach at ±1 and ±2 and their interaction I, bm PSNR; the effects
    recomputed from the runs and the I's difference from the per-seed differences (C11)."""
    key, n = "dose_scenes", rs.Numbers()
    v2 = ctx.effects_csv("vexp2/summary/effects.csv")
    runs, k = ctx.runs(), "psnr_gtmean"
    rows, I = [], {}
    for arm, letter in (("rung2", "a"), ("rung2id", "b")):
        name_i = f"I[{arm}]: ({arm} − detach)@±2 − ({arm} − detach)@±1"
        rows.append({"group": f"({letter}) `{arm}` − `detach`"})
        for g in [*ft.SCENES, "pooled", "pooled_no_shrub"]:
            cells, d = ["pooled, no shrub" if g == "pooled_no_shrub" else g], {}
            for label in ("±1", "±2"):
                e = v2[(f"{label}: {arm} − detach", g, k)]
                a_, b_ = ft.per_seed(runs, (label, arm), k, g), ft.per_seed(runs, (label, "detach"), k, g)
                same_effect(ctx, key, f"{label} {arm} {g}: the runs -> effects.csv", ab.effect(a_, b_), e)
                d[label] = a_ - b_
                cells.append(eff(e, 2))
            e = v2[(name_i, g, k)]
            ctx.cmp(key, f"{name_i} {g}: diff from the runs", (d["±2"] - d["±1"]).mean(), e["diff"])
            I[(arm, g)] = e
            cells.append(eff(e, 2))
            rows.append({"cells": cells})
    e9 = ctx.t2("E9 I")
    e = I[("rung2", "pooled")]
    ctx.cmp(key, "T2 E9 I Effect", ft.fnd(e["diff"], 2), e9["Effect"])
    ctx.cmp(key, "T2 E9 I × noise", ft.fx(e["x_noise"]), e9["× noise"])
    src = "results/vexp2/summary/effects.csv"
    w = {"I": n.add(ft.fnd(e["diff"], 2), e["diff"], src, "I[rung2] ±2 − ±1/pooled/psnr_gtmean"),
         "I_x": t2_field(n, ctx, "E9 I", "× noise"), "verdict": ctx.verdict(key, "E9 I", e9["Verdict"])}
    big = max(ft.SCENES, key=lambda g: I[("rung2", g)]["diff"])
    w["big"], w["big_I"] = big, n.add(ft.fnd(I[("rung2", big)]["diff"], 2), None, src,
                                      f"I[rung2]/{big}/psnr_gtmean (the largest scene)")
    cols = [Col("Scene", "l"), Col("±1 stop", nd=2), Col("±2 stops", nd=2), Col("I = ±2 − ±1", foot="a", nd=2)]
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, [src, SRC_T2])


R05_ND = {"psnr_gtmean": 2, "psnr": 2, "ssim": 4, "lpips": 4, "hue_err_sat_deg": 2, "ang_err_deg": 2,
          "sat_ratio": 3}


def tab_rung05_factorial(ctx):
    """factorial_effects.csv in full: the effects recomputed from the per-run CSV with rung05_analyze.effects (C11)."""
    import report_print_figures as pf
    key, n = "rung05_factorial", rs.Numbers()
    effs, fe, _ = pf.r05_effects(ctx, key)
    parts = [*pf.R05_PARTS, ("detach_total", "detach total")]
    if [k for k, _ in pf.R05_PARTS] != ["basis", "curve", "interaction"] or set(R05_ND) != {m for m, _ in
                                                                                          pf.R05_METRICS}:
        raise SystemExit("[rung05_factorial] the parts or metrics changed")
    rows = []
    for m, lab in pf.R05_METRICS:
        rows.append({"group": lab if lab.startswith("bm") else lab[0].upper() + lab[1:]})
        for g in [*ft.SCENES, "pooled"]:
            e, row = effs[(g, m)], fe[(g, m)]
            ctx.cmp(key, f"{g} {m} noise", e["noise"], float(row["noise"]))
            cells = [g]
            for k, _ in parts:
                mean = e["eff"][k].mean()
                ctx.cmp(key, f"{g} {m} {k} mean", mean, float(row[f"{k}_mean"]))
                ctx.cmp(key, f"{g} {m} {k} x", mean / e["noise"], float(row[f"{k}_x_noise"]))
                cells.append(eff({"diff": mean, "noise": e["noise"], "x_noise": mean / e["noise"]}, R05_ND[m]))
            rows.append({"cells": cells})
    cols = [Col("Scene", "l")] + [Col(lab[0].upper() + lab[1:].replace(" ", "\n", 1), "r") for _, lab in parts]
    src = "results/rung0/summary_rung05/factorial_effects.csv"
    p = fe[("pooled", "psnr_gtmean")]
    w = {"n_metrics": n.add(str(len(pf.R05_METRICS)), len(pf.R05_METRICS), "Luminance-GS/examples/rung05_analyze.py",
                            "VAL_METRICS"),
         "curve": n.add(ft.fnd(float(p["curve_mean"]), 2), float(p["curve_mean"]), src, "pooled/psnr_gtmean/curve_mean"),
         "total": n.add(ft.fnd(float(p["detach_total_mean"]), 2), float(p["detach_total_mean"]), src,
                        "pooled/psnr_gtmean/detach_total_mean"),
         "oldH3": t2_field(n, ctx, "old H3", "Verdict")}
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, [src, "results/rung0/summary_rung05/"
                                                                   "val_metrics_per_run.csv"])


PER_RUN = {"data_dir", "result_dir", "seed"}


def config_fields(ctx):
    """Config's fields from the trainer's source (ast): name, default (source text and value) and comment (the lines
    of comments just above it, commented-out code left out, and any comment on its own line)."""
    import ast
    text = TRAINER.read_text(encoding="utf-8")
    ctx.inputs.add(TRAINER)
    lines = text.splitlines()
    cls = next(x for x in ast.parse(text).body if isinstance(x, ast.ClassDef) and x.name == "Config")
    out = []
    for node in cls.body:
        if not isinstance(node, ast.AnnAssign):
            continue
        v = node.value
        if isinstance(v, ast.Call) and getattr(v.func, "id", "") == "field":
            v = {k.arg: k.value for k in v.keywords}["default_factory"].body
        seg, val = ast.get_source_segment(text, v), ast.literal_eval(v)
        i = node.lineno - 1
        inline = lines[i].split("#", 1)[1].strip() if "#" in lines[i] else ""
        above, j = [], i - 1
        while j >= 0 and lines[j].strip().startswith("#"):
            c = lines[j].strip().lstrip("#").strip()
            if not re.match(r"\w+: [\w\[\], ]+ = ", c):  # commented-out code
                above.insert(0, c)
            j -= 1
        out.append((node.target.id, seg, val, " ".join(above + ([inline] if inline else []))))
    return out


def py_text(v):
    return "None" if v is None else str(v)


def tab_hyper_full(ctx):
    """Every Config field: its default (parsed), what the four main models' LOM runs set (every cfg.json, 60 runs:
    a field must hold one value per model, except the per-run ones) and its comment."""
    key, n = "hyper_full", rs.Numbers()
    fields = config_fields(ctx)
    runs = ctx.runs()
    cfg, n_cfg = {m: {} for m in ft.MODELS}, 0
    for m in ft.MODELS:
        for (sc, s), run in runs[("LOM", m)].items():
            p = run["dir"] / "cfg.json"
            ctx.inputs.add(p)
            c = json.loads(p.read_text(encoding="utf-8"))
            n_cfg += 1
            for f, v in c.items():
                if f in PER_RUN:
                    continue
                if f in cfg[m] and cfg[m][f] != v:
                    raise SystemExit(f"[hyper_full] {m} {sc} seed {s}: {f} = {v!r}, other runs {cfg[m][f]!r}")
                cfg[m][f] = v
    names = [f for f, *_ in fields]
    extra = {f for m in ft.MODELS for f in cfg[m]} - set(names)
    if extra:
        raise SystemExit(f"[hyper_full] cfg.json fields not in Config: {sorted(extra)}")
    rows, n_abs = [], 0
    for f, seg, val, meaning in fields:
        absent = [m for m in ft.MODELS if f not in cfg[m] and f not in PER_RUN]
        foot = {(): {}, ("official", "detach"): {0: "a"}, tuple(ft.MODELS): {0: "b"}}.get(tuple(absent))
        if foot is None:
            raise SystemExit(f"[hyper_full] {f}: absent from {absent}")
        n_abs += bool(absent)
        if f in PER_RUN:
            used = "per run"
        else:
            diff = {m: cfg[m][f] for m in ft.MODELS if f in cfg[m] and cfg[m][f] != val}
            if not diff:
                used = "default"
            elif len(diff) == len(ft.MODELS) and len({json.dumps(v) for v in diff.values()}) == 1:
                used = f"all: {py_text(next(iter(diff.values())))}"
            else:
                used = "; ".join(f"`{m}`: {py_text(v)}" for m, v in diff.items())
        dflt = "a path" if isinstance(val, str) and "/" in val else seg
        rows.append({"cells": [f, dflt, used, rs.americanize(meaning) or "—"], "foot": foot})
    cols = [Col("Field", "l", code=True, ident=True), Col("Default", "l", code=True, ident=True, width=56),
            Col("Our runs", "l", width=56), Col("Meaning (the code's comment)", "l", width=164)]
    w = {"n": n.add(str(len(fields)), len(fields), SRC_TR, "Config: annotated fields"),
         "n_cfg": n.add(str(n_cfg), n_cfg, "results/{rung0,rung2}/<scene>_<variant>_seed<s>/cfg.json",
                        "LOM runs of the four main models"),
         "n_abs": n.add(str(n_abs), n_abs, SRC_TR, "fields absent from the Rung 0 runs' cfg.json")}
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n,
                  [SRC_TR, "results/{rung0,rung2}/<scene>_<variant>_seed<s>/cfg.json"], long=True)


ENV = REPO / "environment"


def tab_environment(ctx):
    """environment/system.md's tables, each version checked against pip_freeze_windows.txt and, where the package is
    loaded here, against the running interpreter (the same conda env)."""
    import platform
    import matplotlib
    import numpy
    import torch
    key, n = "environment", rs.Numbers()
    sysmd, frz = ENV / "system.md", ENV / "pip_freeze_windows.txt"
    ctx.inputs |= {sysmd, frz}
    text = sysmd.read_text(encoding="utf-8")
    cells = {m.group(1): [c.strip() for c in m.group(2).split(" | ")]
             for m in re.finditer(r"(?m)^\| ([^|]+?) \| (.+?) \|\s*$", text)}
    t = {k: v[0] for k, v in cells.items()}
    freeze = dict(re.findall(r"(?m)^([A-Za-z0-9_.-]+)==(\S+)$", frz.read_text(encoding="utf-8")))
    mpl = re.search(r"matplotlib ([\d.]+)", " ".join(cells["Others"])).group(1)
    torch_v = t["PyTorch"].split(",")[0]
    cuda = re.search(r"CUDA ([\d.]+) build", t["PyTorch"]).group(1)
    gs = t["gsplat"].split()[0]
    for what, a, b in (("torch: system.md = pip freeze", torch_v, freeze["torch"]),
                       ("torch: = running", torch_v, torch.__version__.split("+")[0]),
                       ("CUDA build: = running", cuda, torch.version.cuda),
                       ("Python: = running", t["Python"], platform.python_version()),
                       ("gsplat: system.md = pip freeze", gs, freeze["gsplat"]),
                       ("numpy: = pip freeze", t["numpy"], freeze["numpy"]),
                       ("numpy: = running", t["numpy"], numpy.__version__),
                       ("matplotlib: = pip freeze", mpl, freeze["matplotlib"]),
                       ("matplotlib: = running", mpl, matplotlib.__version__),
                       ("torchmetrics: = pip freeze", t["torchmetrics"], freeze["torchmetrics"])):
        ctx.cmp(key, what, a, b)
    both, run_ = "pip freeze; this run", "pip freeze"
    rows = [{"group": "Hardware and OS"},
            {"cells": ["operating system", t["OS"], "—"]},
            {"cells": ["GPU", t["GPU"], "—"]},
            {"cells": ["GPU driver", t["Driver"], "—"]},
            {"group": "Software (one conda environment)"},
            {"cells": ["Python", t["Python"], "this run"]},
            {"cells": ["PyTorch", torch_v, both]},
            {"cells": ["CUDA (PyTorch's build)", cuda, "this run"]},
            {"cells": ["gsplat (built from source)", gs, run_]},
            {"cells": ["NumPy", t["numpy"], both]},
            {"cells": ["Matplotlib (the figures)", mpl, both]},
            {"cells": ["torchmetrics (SSIM, LPIPS)", t["torchmetrics"], run_]}]
    date = re.search(r"measured\* on (\d{4}-\d{2}-\d{2})", text).group(1)
    w = {"date": n.add(date, None, "environment/system.md", "measured on")}
    cols = [Col("Component", "l"), Col("Version", "l"), Col("Also checked against", "l")]
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, ["environment/system.md",
                                                              "environment/pip_freeze_windows.txt"])


def tab_release(ctx):
    """download_pretrained.CKPTS: each file's size and sha256; its run's seed-0 bm PSNR from the runs; both checked
    against docs/release_notes_v2.0.md's table (C11)."""
    import download_pretrained as dp
    key, n = "release", rs.Numbers()
    notes = REPO / "docs" / f"release_notes_{dp.TAG}.md"
    ctx.inputs |= {notes, EXAMPLES / "download_pretrained.py"}
    text = notes.read_text(encoding="utf-8")
    table = {(m.group(1), m.group(2)): {"mib": m.group(3), "bm": m.group(4)} for m in re.finditer(
        r"(?m)^\| (\w+) \(\d+\) \| (\w+) \| [\d,]+ \| ([\d.]+) \| [\d.]+ \| ([\d.]+) \|", text)}
    asset = {m.group(1): m.group(2) for m in re.finditer(r"(?m)^\| (\w+) \| [^|]+ \| `<scene>_(\w+)_seed0\.pt` \|",
                                                         text)}
    runs = ctx.runs()
    rows, prev = [], None
    for sc, variant, size, sha in dp.CKPTS:
        m = dp.ALIASES.get(variant, variant)
        ctx.cmp(key, f"{m}: asset name", variant, asset[m])
        if dp.MODELS[m][1] != variant:
            raise SystemExit(f"[release] {m}: MODELS says {dp.MODELS[m]}")
        mib = size / 2 ** 20
        bm = ft.run_value(runs[("LOM", m)][(sc, 0)], "psnr_gtmean")
        ctx.cmp(key, f"{sc} {m} MiB", f"{mib:.1f}", table[(sc, m)]["mib"])
        ctx.cmp(key, f"{sc} {m} bm PSNR", f"{bm:.2f}", table[(sc, m)]["bm"])
        if sc != prev:
            rows.append({"group": sc})
            prev = sc
        rows.append({"cells": [m, f"{sc}_{variant}_seed0.pt", f"{mib:.1f}", sha[:16], f"{bm:.2f}"]})
    if len(table) != len(dp.CKPTS):
        raise SystemExit(f"[release] the notes list {len(table)} models, CKPTS {len(dp.CKPTS)}")
    commit = re.search(r"\(commit `(\w+)`", text).group(1)
    w = {"n": n.add(str(len(dp.CKPTS)), len(dp.CKPTS), "Luminance-GS/examples/download_pretrained.py", "CKPTS"),
         "tag": n.add(dp.TAG, None, "Luminance-GS/examples/download_pretrained.py", "TAG"),
         "commit": n.add(commit, None, f"docs/release_notes_{dp.TAG}.md", "the tag's commit"),
         "step": n.add(f"{dp.STEP:,}", dp.STEP, "Luminance-GS/examples/download_pretrained.py", "STEP"),
         "hex": n.add("16", 16, "Luminance-GS/examples/report_tables.py", "tab_release: sha[:16]")}
    cols = [Col("Model", "l", code=True), Col("File", "l", code=True, ident=True),
            Col("MiB", "r", nd=1), Col("sha256, first 16", "l", code=True, ident=True), Col("bm PSNR\n(dB) ↑", nd=2)]
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, ["Luminance-GS/examples/download_pretrained.py (CKPTS)",
                                                              f"docs/release_notes_{dp.TAG}.md"])


# the runs each confirmatory reading's experiment added (cells reused from earlier experiments are not counted):
# an experiment of final_tables.EXPERIMENTS, or, for M5's several readings, the reading's own arms
PREREG_RUNS = {"old H3": "Rung 0.5", "H1": "M3", "H2": "M3", "E5": "E5", "E5 adopt": "E5", "H4": "M6",
               "H4b": "M6b", "H4c": "M6b", "E8 R1": "E8", "H2 ±2": "E9", "E9 I": "E9",
               "H1b": [("h1b", ["detach", "rung2id"])],
               "H1-over": [("overexp", ["baseline", "detach", "rung2", "rung2id"])],
               "H2b(a)": [("vexp", ["rung2id", "rung2idexp"])], "H2b(b)": [("vexp", ["rung2id", "rung2idexp"])],
               "H3": [("vexp", ["rung2att"]), ("rung2", ["rung2att"])]}


# where T2 names a log entry committed after the first run, the plan section that holds the same rule (found by
# checking, 2026-12-13): plan file, section heading, a phrase of the rule in that section
PREREG_ALSO = {"E5": ("E5_luminance_plan.md", "4", "**Fixes bike's hue:**"),
               "E5 adopt": ("E5_luminance_plan.md", "4", "**Adoption into M6's base.**")}


def git_exe():
    g = shutil.which("git")
    if g is None and Path(r"I:\Install\Git\Git\cmd\git.exe").exists():
        g = r"I:\Install\Git\Git\cmd\git.exe"
    if g is None:
        raise SystemExit("[prereg] git not found")
    return g


def first_commit(path, phrase):
    """The oldest commit whose diff adds or removes phrase in path (git log -S, read-only), in local time."""
    import subprocess
    out = subprocess.run([git_exe(), "-C", str(REPO), "log", "--reverse", "--format=%h|%ad",
                          "--date=format-local:%Y-%m-%d %H:%M", "-S", phrase, "--", path],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout.split("\n")
    out = [x for x in out if x]
    if not out:
        raise SystemExit(f"[prereg] no commit holds {phrase!r} in {path}")
    return out[0].split("|")


def first_run(ctx, spec):
    """The earliest start (finish time minus minutes) of the runs in each root's runs.csv, all attempts counted."""
    from datetime import datetime, timedelta
    if isinstance(spec, str):
        roots = next(r for eid, _, r, _ in ft.EXPERIMENTS if eid == spec)
    else:
        m5 = {(root, v) for root, vs in next(r for eid, _, r, _ in ft.EXPERIMENTS if eid == "M5") for v in vs}
        if not {(root, v) for root, vs in spec for v in vs} <= m5:
            raise SystemExit(f"[prereg] {spec}: not M5's runs")
        roots = spec
    starts = []
    for root, vs in roots:
        for r in ctx.csv(f"{root}/runs.csv"):
            if r["variant"] in vs:
                fin = datetime.strptime(r["finished"], "%Y-%m-%d %H:%M:%S")
                starts.append(fin - timedelta(minutes=float(r["minutes"])))
    if not starts:
        raise SystemExit(f"[prereg] no runs for {spec}")
    return min(starts).strftime("%Y-%m-%d %H:%M")


def tab_prereg(ctx):
    key, n = "prereg", rs.Numbers()
    t2 = ctx.t2()
    if set(PREREG_RUNS) != set(RULES):
        raise SystemExit("[prereg] PREREG_RUNS does not cover the confirmatory readings")
    rows, late, plan_note = [], [], []
    for label, ids in HYP_GROUPS:
        rows.append({"group": label})
        for rid in ids:
            pre = t2[rid]["Pre-registered"]
            m_plan = re.match(r"(\S+\.md)", pre)
            path = "docs/RESEARCH_LOG.md" if pre.startswith("log ") else \
                f"Luminance-GS/Implementation_guides/{m_plan.group(1)}"
            phrase = RULES[rid][0]
            src = REPO / path
            ctx.inputs.add(src)
            if phrase not in src.read_text(encoding="utf-8"):
                raise SystemExit(f"[prereg] {rid}: {phrase!r} not in {path}")
            h, when = first_commit(path, phrase)
            start = first_run(ctx, PREREG_RUNS[rid])
            commit, foot = f"`{h}`, {when}", {}
            if rid in PREREG_ALSO:  # the same rule in a plan section, committed separately
                pf_, sec, ph = PREREG_ALSO[rid]
                ppath = f"Luminance-GS/Implementation_guides/{pf_}"
                ptext = (REPO / ppath).read_text(encoding="utf-8")
                ctx.inputs.add(REPO / ppath)
                part = re.split(rf"(?m)^## {sec}\. ", ptext)
                if len(part) != 2 or ph not in re.split(r"(?m)^## ", part[1])[0]:
                    raise SystemExit(f"[prereg] {rid}: {ph!r} not in {pf_} section {sec}")
                ph_h, ph_when = first_commit(ppath, ph)
                commit = f"plan: `{ph_h}`, {ph_when}; log: `{h}`, {when}"
                plan_note.append((rid, pf_, sec, ph_h, ph_when, h, when))
                if rid in PREREG_CITE:  # the report cites the plan: its date must be the plan commit's day
                    m_c = re.match(rf"{re.escape(pf_)} {re.escape(sec)} \((\d{{4}}-\d{{2}}-\d{{2}})\)$",
                                   PREREG_CITE[rid])
                    if not m_c or m_c.group(1) != ph_when[:10]:
                        raise SystemExit(f"[prereg] {rid}: PREREG_CITE {PREREG_CITE[rid]!r} vs the plan's commit "
                                         f"{ph_when}")
                when = min(when, ph_when)
                foot = {1: "b"}
            ok = when <= start
            if not ok:
                late.append((rid, when, start))
                foot[4] = "a"
            rows.append({"cells": [rid, rs.americanize(prereg_cite(ctx, rid)), commit, start,
                                   "before" if ok else "after"],
                         "foot": foot})
    for rid, when, start in late if not isinstance(ctx, Ctx2) else []:  # once, not again for check C7's rebuild
        print(f"[report_tables] prereg: {rid}: the first commit holding its rule ({when}) is later than its first "
              f"run's start ({start}); reported in the table, as the plan says")
    w = {"n": n.add(str(sum(len(i) for _, i in HYP_GROUPS)), None, SRC_T2, "confirmatory rows"),
         "n_late": n.add(str(len(late)), len(late), "git log -S; results/<root>/runs.csv", "readings committed after "
                                                                                           "their first run"),
         "late": ", ".join(r for r, *_ in late) or "none"}
    for rid, when, start in late:
        w[f"when_{rid}"] = n.add(when, None, "git log -S", f"{rid}: first commit")
        w[f"start_{rid}"] = n.add(start, None, "results/<root>/runs.csv", f"{rid}: first run's start")
    w["late_list"] = late
    pn = {(pf_, sec, ph_h, ph_when, h, when) for _, pf_, sec, ph_h, ph_when, h, when in plan_note}
    if len(pn) != 1:
        raise SystemExit(f"[prereg] the footnote expects one plan commit and one log commit: {pn}")
    pf_, sec, ph_h, ph_when, h, when = pn.pop()
    w |= {"also_ids": " and ".join(r for r, *_ in plan_note), "also_plan": pf_,
          "also_sec": n.add(sec, None, f"Luminance-GS/Implementation_guides/{pf_}", "the section heading"),
          "also_when": n.add(ph_when, None, "git log -S", "the plan's first commit"),
          "also_log": n.add(when, None, "git log -S", "the log entry's first commit"),
          "also_start": n.add(first_run(ctx, PREREG_RUNS[plan_note[0][0]]), None, "results/<root>/runs.csv",
                              "the first run's start")}
    w["also_t2"] = n.add(t2[plan_note[0][0]]["Pre-registered"], None, SRC_T2, f"{plan_note[0][0]}/Pre-registered")
    cols = [Col("ID", "l"), Col("Fixed in", "l", width=100), Col("First commit holding it", "l", width=104,
                                                                    ident=True),
            Col("First run started", "l"), Col("Commit vs\nfirst run", "l")]
    ctx.prereg_late = late
    return RTable(key, cols, rows, rc.TABLE_TEXT[key](w), n, [SRC_T2, "docs/RESEARCH_LOG.md (git log -S)",
                                                              "results/<root>/runs.csv"])


BUILDERS = {"main": tab_main, "scorecard": tab_scorecard, "h1_checks": tab_h1_checks, "budget50k": tab_budget50k,
            "h2_scenes": tab_h2_scenes, "ablations": tab_ablations, "color_variants": tab_color_variants,
            "hue": tab_hue, "rung3": tab_rung3, "overexp": tab_overexp, "params": tab_params,
            "variants": tab_variants, "hypotheses": tab_hypotheses, "datasets": tab_datasets,
            "training": tab_training, "index": tab_index, "diffs_key": tab_diffs_key,
            "reproduction": tab_reproduction, "rung0_diag": tab_rung0_diag, "rung05_shares": tab_rung05_shares,
            "related_reported": tab_related_reported, "oracle": tab_oracle, "enhancers": tab_enhancers, "e10": tab_e10,
            "diffs_full": tab_diffs_full, "variants_flags": tab_variants_flags, "main_scenes": tab_main_scenes,
            "main_no_shrub": tab_main_no_shrub, "scorecard_full_a": tab_scorecard_full_a,
            "scorecard_full_b": tab_scorecard_full_b, "t3t4_rest": tab_t3t4_rest, "dose_scenes": tab_dose_scenes,
            "rung05_factorial": tab_rung05_factorial, "hyper_full": tab_hyper_full, "environment": tab_environment,
            "release": tab_release, "prereg": tab_prereg}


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
            # a word's width: monospace for a code column or a `code` span, Times otherwise
            words = [w for r in t.rows if "cells" in r for w in r["cells"][i].split()]
            widest = max([text_width(w.replace("`", ""), code=c.code or "`" in w) for w in words] +
                         [text_width(w) for w in c.head.split()])
            if widest > c.width:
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
    """C17: every code name in the table is in the glossary (Table `variants` is checked once it is built). Columns
    of identifiers (Col.ident: flags, field names, hashes) are not names and are skipped."""
    names = {r["cells"][i] for r in t.rows if "cells" in r for i, c in enumerate(t.cols) if c.code and not c.ident}
    spans = [*[x for r in t.rows
               for x in ([x for x, c in zip(r["cells"], t.cols) if not c.ident] if "cells" in r else [r["group"]])],
             t.words["note"], *[x for _, x in t.words["footnotes"]]]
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


NOMENCLATURE = [  # (item, meaning, section): symbols first, then abbreviations (plan 7.3 "Front matter")
    ("x", "an input pixel level (RGB value) of a dark training photo, in [0, 1]", "V-A"),
    ("k", "the index of a training view", "V-A"),
    ("N", "the number of training views of a scene", "V-A"),
    ("s_k", "view k's learned exposure, in stops; its mean over the views is held at 0", "V-A"),
    ("F", "the one shared monotone curve, with F(0) = 0 and F(1) = 1", "V-A"),
    ("K", "the number of F's increments (K = 32, on K + 1 quadratically spaced knots)", "V-A"),
    ("γ", "the one learned shape-prior exponent on F", "V-A"),
    ("L_k(x)", "view k's curve, F(min(1, 2^(s_k) x)): it maps the dark photo to its pseudo-target", "V-A"),
    ("u_k", "the gain, in stops, applied to view k's photo to build a varying-exposure set", "VI-B"),
    ("L_low, L_enh, L_spa, L_curve", "the training losses: the dark render against the photo, the enhanced render "
     "against the pseudo-target, spatial consistency, and the curve's fit to its histogram target; the total is "
     "L_low + 0.5 L_enh + L_spa + 10 L_curve", "V"),
    ("bm PSNR", "brightness-matched PSNR: PSNR after scaling the render to the ground truth's mean brightness",
     "pending (Bart); first used in [[tab:reproduction]]"),
    ("HE-CDF", "the cumulative histogram of a photo's levels (the histogram-equalization curve)", "IV-D"),
    ("LOM", "the low-light multi-view dataset (five scenes: buu, chair, sofa, bike, shrub)", "VI-B"),
    ("sd", "sample standard deviation over seeds 0–2 (ddof = 1)", "pending (Bart); first used in [[tab:reproduction]]"),
]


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
           "`body/NN_key.tex`) in the text; IEEEtran prints \"TABLE N\" and sets the title in small caps. The four "
           "long appendix tables (`main_scenes`, `scorecard_full_a`, `scorecard_full_b`, `hyper_full`) are "
           "`longtable`s, which break across pages only in one-column mode: put them after `\\onecolumn` (or in a "
           "one-column appendix).",
           "- Code names are monospace in every format (`\\texttt{}`, Consolas).", "",
           "## Name glossary", "", "| Code name | Readable name |", "|---|---|"]
    out += [f"| `{k}` | {v} |" for k, v in rs.GLOSSARY.items()]
    out += ["", "## Nomenclature", "",
            resolve("An unnumbered list for the front matter. \"Section\" is where the report defines the item, from "
                    "the figure and table section map (`report_style.SECTIONS`); where no figure or table fixes it, "
                    "it says pending. Variant (code) names are in [[tab:variants]] and the glossary above."), "",
            "| Item | Meaning | Section |", "|---|---|---|"]
    out += [f"| {a} | {resolve(b)} | {resolve(c)} |" for a, b, c in NOMENCLATURE]
    out += ["", "## Tables", "", "| Table | Key | Section | Priority | Files | Status |", "|---|---|---|---|---|---|"]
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
