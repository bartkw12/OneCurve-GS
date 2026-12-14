"""M8 (Implementation_guides/M8_figures_plan.md, sections 2, 4 and 12): the report's print style, shared by
report_print_figures.py and report_tables.py. Stdlib, numpy and matplotlib only; it reads and writes nothing itself.

What lives here (one source for each):
    sizes        US Letter, 1 in margins: full 6.5 in, two-thirds 4.3 in, half 3.15 in; at most 8 in tall
    RC           the matplotlib settings (Arial, mathtext in Arial, white, TrueType fonts in the PDF). Draw and save
                 every figure inside style(): rung0_analyze sets rcParams at import (plan 12.3, finding 16)
    palette      the four core models (one color, marker and line each), the exposure-aware variants (hollow,
                 dotted), the non-model set, the band and the neutral gray (plan 4.3; 12.3 and the step 1 log entry
                 for the gray -> dark red change)
    names        the glossary (code name -> readable name) and LEGEND_NAMES
    SECTIONS     the report's section map I-XI (plan 12.4, D4)
    spelling     the British-spelling patterns (checks C6, C15) and the map to American spelling
    numbers      Numbers: every number a caption, talking point or table note prints, with its source (check C3)
    checks       legibility (C4), embedded fonts (C5), palette (C8), and the protected-folder snapshot (C1)
"""

import hashlib
import io
import re
from contextlib import contextmanager
from pathlib import Path

import numpy as np

EXAMPLES = Path(__file__).resolve().parent
RESULTS = EXAMPLES.parent / "results"
REPO = EXAMPLES.parent.parent

# ------------------------------------------------------------------ sizes (plan 4.1)
TEXT_WIDTH_IN = 6.5
WIDTHS = {"full": 6.5, "2/3": 4.3, "half": 3.15}
MAX_HEIGHT_IN = 8.0
MIN_PT = 7.0                       # check C4: no text below this at final size
TICK_PT, LABEL_PT, LETTER_PT = 8, 9, 10
CHART_DPI, PHOTO_DPI = 600, 300    # PNG resolution: charts and diagrams, photo figures

# ------------------------------------------------------------------ colors (plan 4.3)
INK = "#000000"        # all text
INK2 = "#404040"       # direct labels on reference lines
NEUTRAL = "#7f7f7f"    # reference lines (zero, identity), test cameras: never a data series
GRID = "#d9d9d9"
BAND = "#e6e6e6"       # the ±2× seed-noise band
SHADE = "#f2f2f2"      # a panel that does not decide (shrub in Fig. h1_lom): lighter than the band
WHITE = "#ffffff"

FONT = "Arial"
RC = {
    "font.family": "sans-serif", "font.sans-serif": [FONT, "DejaVu Sans"], "font.size": TICK_PT,
    "mathtext.fontset": "custom", "mathtext.rm": FONT, "mathtext.it": f"{FONT}:italic", "mathtext.bf": f"{FONT}:bold",
    "mathtext.sf": FONT, "mathtext.fallback": "stixsans",
    "axes.labelsize": LABEL_PT, "axes.titlesize": LABEL_PT, "axes.titleweight": "normal", "axes.titlelocation": "left",
    "xtick.labelsize": TICK_PT, "ytick.labelsize": TICK_PT, "legend.fontsize": LABEL_PT,
    "legend.title_fontsize": LABEL_PT, "legend.frameon": False, "legend.handlelength": 2.6,
    "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 3,
    "ytick.major.size": 3, "xtick.minor.size": 1.5, "ytick.minor.size": 1.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.4, "axes.axisbelow": True,
    "lines.linewidth": 1.2, "lines.markersize": 4.5, "errorbar.capsize": 2.5,
    "figure.facecolor": WHITE, "axes.facecolor": WHITE, "savefig.facecolor": WHITE, "savefig.transparent": False,
    "figure.dpi": 100, "figure.constrained_layout.use": True,
    "figure.constrained_layout.h_pad": 0.03, "figure.constrained_layout.w_pad": 0.03,
    "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none", "axes.unicode_minus": True,
    "image.interpolation": "none", "hatch.linewidth": 0.5,
}


@contextmanager
def style():
    """Draw and save every figure inside this (the settings above, over whatever an import set)."""
    import matplotlib.pyplot as plt
    with plt.rc_context(RC):
        yield plt


# the four core models: hue = family (blue Luminance-GS, orange OneCurve-GS); lightness, marker and line = variant
MODEL_STYLE = {
    "official": {"color": "#1f4e8c", "marker": "o", "linestyle": "-"},
    "detach":   {"color": "#6fa8dc", "marker": "s", "linestyle": "--"},
    "rung2":    {"color": "#f4a261", "marker": "D", "linestyle": "-."},
    "rung2id":  {"color": "#d35400", "marker": "^", "linestyle": "-"},
}
MARKER_SIZE = {"o": 4.5, "s": 4.2, "D": 3.8, "^": 4.8}
EXP_BASE = {"detachexp": "detach", "rung2exp": "rung2", "rung2idexp": "rung2id"}  # exposure-aware dark branch

# every other series: one non-model set (gray replaced by dark red: gray against teal fails the normal-vision floor,
# log 2026-12-13 "M8 step 1"). Gray stays for neutral uses only (NEUTRAL).
NONMODEL = [
    {"color": "#000000", "marker": "o", "linestyle": "-"},
    {"color": "#7b3294", "marker": "s", "linestyle": "--"},
    {"color": "#1b9e77", "marker": "^", "linestyle": "-."},
    {"color": "#b2182b", "marker": "D", "linestyle": ":"},
]

USED_STYLES = {}  # name -> style, every series drawn in this process (check C8: one style per model everywhere)


def model_style(name):
    """Line and marker keywords for a model, for ax.plot and ax.errorbar. The exposure-aware variants (*exp) take
    their base model's color with hollow markers and dotted lines."""
    base = EXP_BASE.get(name, name)
    if base not in MODEL_STYLE:
        raise KeyError(f"{name}: not one of the core models; use nonmodel_style()")
    s = MODEL_STYLE[base]
    hollow = name in EXP_BASE
    out = {"color": s["color"], "marker": s["marker"], "linestyle": ":" if hollow else s["linestyle"],
           "markerfacecolor": WHITE if hollow else s["color"], "markeredgecolor": s["color"],
           "markersize": MARKER_SIZE[s["marker"]], "markeredgewidth": 0.9 if hollow else 0.5}
    prev = USED_STYLES.setdefault(name, out)
    if prev != out:
        raise RuntimeError(f"{name}: two styles in one run")
    return dict(out)


def nonmodel_style(i, name):
    """The i-th non-model series (0-3), for a variant or an effect that is not one of the core models."""
    s = NONMODEL[i]
    out = {"color": s["color"], "marker": s["marker"], "linestyle": s["linestyle"], "markerfacecolor": s["color"],
           "markeredgecolor": s["color"], "markersize": MARKER_SIZE[s["marker"]], "markeredgewidth": 0.5}
    USED_STYLES.setdefault(f"nonmodel:{name}", out)
    return dict(out)


def panel_letter(ax, letter, heading=None):
    """'(a)' in bold at the panel's top left; an optional short heading (a scene, a data set) centered."""
    ax.set_title(f"({letter})", loc="left", fontsize=LETTER_PT, fontweight="bold", pad=4)
    if heading:
        ax.set_title(heading, loc="center", fontsize=LABEL_PT, pad=4)


# ------------------------------------------------------------------ names (plan 2, 12.1 and 12.3 finding 18)
LEGEND_NAMES = "code"  # "code" | "readable": one switch for every legend
GLOSSARY = {
    "official": "Luminance-GS (official code); its runs are named baseline",
    "detach": "Luminance-GS with a detached pseudo-target",
    "detachexp": "Luminance-GS with a detached pseudo-target and the exposure-aware dark branch",
    "frozenbasis": "Luminance-GS with a frozen color basis (Rung 0.5)",
    "detachcurve": "Luminance-GS with the curve detached in the pseudo-target (Rung 0.5)",
    "rung2": "OneCurve-GS, HE-CDF initialization",
    "rung2id": "OneCurve-GS, identity initialization",
    "rung2exp": "OneCurve-GS (HE-CDF initialization) with the exposure-aware dark branch",
    "rung2idexp": "OneCurve-GS (identity initialization) with the exposure-aware dark branch",
    "rung2att": "OneCurve-GS with attached exposures",
    "rung2noprior": "OneCurve-GS without the shape prior",
    "rung2idlum": "OneCurve-GS, luminance color mode",
    "rung2idmix": "OneCurve-GS, half-blend color mode",
    "rung3": "two-zone curves (Rung 3)",
    "rung3b": "two-zone curves with anchored targets, free (Rung 3b)",
    "rung3bt": "two-zone curves with anchored targets, tied (Rung 3b)",
    "enhraw": "E10's fixed target: raw Zero-DCE",
    "enhfit": "E10's fixed target: Zero-DCE through the shared curve",
    "enhfitrgb": "E10's fixed target: Zero-DCE through the shared curve, per channel",
    "r2idfix": "E10's fixed target: rung2id's own target, frozen",
}
RUN_NAME = {"official": "baseline"}  # code name -> the variant name in run folders


def legend_name(code):
    return code if LEGEND_NAMES == "code" else GLOSSARY[code]


# code names inside running text from the protected files (T2's comparisons, T3's changes): wrapped in backticks so
# every format sets them in monospace. "official" stays a word; "curve detach" (Rung 0.5's factor) is not a variant.
_CODE = sorted((k for k in GLOSSARY if k != "official"), key=len, reverse=True)
CODE_NAME_RE = re.compile(r"(?<![\w`])(?<!curve )(" + "|".join(_CODE) + r")(?![\w`])")


def codeify(text):
    return CODE_NAME_RE.sub(r"`\1`", text)


# ------------------------------------------------------------------ the report's sections (plan 12.4, D4)
# The top-level titles come from the plan's batch headings; IX and XI are not named in the plan: "pending (Bart)".
SECTIONS = {
    "I": "Introduction", "II": "Background", "III": "Related work",
    "IV": "The upstream method (Luminance-GS) and its diagnostics", "V": "Method (OneCurve-GS)",
    "VI": "Experimental design", "VII": "Results", "VIII": "Discussion", "IX": "pending (Bart)",
    "X": "Future work", "XI": "pending (Bart)", "App.": "Appendices",
}


def section_ok(label):
    top = label.split(" ")[0] if label.startswith("App.") else label.split("-")[0]
    return top in SECTIONS


ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
         (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def roman(n):
    out = ""
    for v, s in ROMAN:
        while n >= v:
            out, n = out + s, n - v
    return out


# ------------------------------------------------------------------ spelling (checks C6 and C15)
BRITISH = re.compile(r"colour|\bgrey|centre|normalis|initialis|behaviour|optimis|artefact|modelling|labelled|"
                     r"favour|analys(?:e|ed|es|ing)\b|organis|recognis|visualis|summaris|quantis|travell",
                     re.IGNORECASE)
SPELLING_MAP = [("Colour", "Color"), ("colour", "color"), ("Grey", "Gray"), ("grey", "gray"),
                ("Centres", "Centers"), ("centres", "centers"), ("Centre", "Center"), ("centre", "center"),
                ("Normalis", "Normaliz"), ("normalis", "normaliz"), ("Initialis", "Initializ"),
                ("initialis", "initializ"), ("Behaviour", "Behavior"), ("behaviour", "behavior"),
                ("optimis", "optimiz"), ("artefact", "artifact"), ("modelling", "modeling"), ("labelled", "labeled"),
                ("quantis", "quantiz")]


def americanize(s):
    for a, b in SPELLING_MAP:
        s = s.replace(a, b)
    return s


def british_hits(s):
    return sorted({m.group(0) for m in BRITISH.finditer(s)})


# ------------------------------------------------------------------ number formats (house rules, plan 4.5 and 7.2)
def uminus(s):
    return s.replace("-", "−")


def f_num(x, nd, sign=False):
    return uminus(f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")


def f_mult(x):
    """A seed-noise multiple as captions print it: '3.0×', '−3.8×' (no plus sign)."""
    return uminus(f"{x:.1f}×")


class Numbers:
    """Every number a caption, talking point or note prints: its text, value, source file and key (check C3)."""

    def __init__(self):
        self.items = []

    def add(self, text, value, source, key):
        self.items.append({"text": text, "value": value, "source": source, "key": key})
        return text

    def texts(self):
        return [x["text"] for x in self.items]


ID_RE = re.compile(r"\b(?:[A-Z][A-Za-z]?\d+[a-z]?(?:\.\d+)?|Rung \d+(?:\.\d+)?b?|M\d+b?)\b")
CODE_RE = re.compile(r"`[^`]*`")
PLACEHOLDER_RE = re.compile(r"\[\[(fig|tab):([a-z0-9_]+)\]\]")


def unregistered_numbers(text, registered, structural=()):
    """Check C3: the digits left in text after removing code spans, placeholders, experiment and hypothesis IDs,
    every registered number text and every structural string (seed ranges, data-set names). Empty = pass."""
    t = CODE_RE.sub(" ", text)
    t = PLACEHOLDER_RE.sub(" ", t)
    for s in sorted(set(registered) | set(structural), key=len, reverse=True):
        if s:
            t = t.replace(s, " ")
    t = ID_RE.sub(" ", t)
    return re.findall(r"\d[\d.,]*", t)


# ------------------------------------------------------------------ files
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def render(fig, kind="chart"):
    """The figure as PDF bytes (vector, TrueType fonts, no dates) and PNG bytes (600 dpi charts, 300 dpi photos).
    The figure is drawn at its own size: no bbox_inches='tight', so the saved size is the designed size."""
    pdf, png = io.BytesIO(), io.BytesIO()
    extra = {} if kind == "chart" else {"dpi": PHOTO_DPI}  # photo figures: rasterized parts at 300 dpi in the PDF too
    fig.savefig(pdf, format="pdf", metadata={"CreationDate": None, "ModDate": None}, **extra)
    fig.savefig(png, format="png", dpi=CHART_DPI if kind == "chart" else PHOTO_DPI)
    return pdf.getvalue(), png.getvalue()


# ------------------------------------------------------------------ check C4: legibility
def drawn_texts(fig):
    """The figure's visible, non-empty text objects that are drawn (tick labels only for drawn ticks)."""
    import matplotlib.text as mtext
    skip = set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            drawn = set()
            if ax.axison:
                for tk in axis._update_ticks():
                    drawn |= {id(tk.label1), id(tk.label2)}
            for tk in axis.get_major_ticks() + axis.get_minor_ticks():
                for lab in (tk.label1, tk.label2):
                    if id(lab) not in drawn:
                        skip.add(id(lab))
            if not ax.axison:
                skip |= {id(axis.label), id(axis.offsetText)}
    return [t for t in fig.findobj(mtext.Text)
            if t.get_visible() and t.get_text().strip() and id(t) not in skip]


def legibility(fig, width_in):
    """Check C4: size within the target width and 8 in; every drawn text at least 7 pt and inside the figure;
    no suptitle. Returns a list of problems (empty = pass) and the smallest font size."""
    probs = []
    w, h = fig.get_size_inches()
    if w > width_in + 1e-6:
        probs.append(f"width {w:.2f} in > {width_in} in")
    if h > MAX_HEIGHT_IN + 1e-6:
        probs.append(f"height {h:.2f} in > {MAX_HEIGHT_IN} in")
    if getattr(fig, "_suptitle", None) is not None and fig._suptitle.get_text():
        probs.append("suptitle present")
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    fb = fig.bbox
    sizes = []
    for t in drawn_texts(fig):
        sizes.append(t.get_fontsize())
        if t.get_fontsize() < MIN_PT - 1e-9:
            probs.append(f"text {t.get_text()[:30]!r} at {t.get_fontsize():.1f} pt")
        bb = t.get_window_extent(r)
        if bb.x0 < fb.x0 - 0.5 or bb.y0 < fb.y0 - 0.5 or bb.x1 > fb.x1 + 0.5 or bb.y1 > fb.y1 + 0.5:
            probs.append(f"text {t.get_text()[:30]!r} outside the figure")
    return probs, (min(sizes) if sizes else None)


# ------------------------------------------------------------------ check C5: fonts in the PDF
def pdf_fonts(pdf_bytes):
    """Check C5: TrueType font streams present, no Type 3 fonts, one family (Arial). Returns (problems, names)."""
    names = sorted({re.sub(rb"^[A-Z]{6}\+", b"", m).decode("latin-1")
                    for m in re.findall(rb"/BaseFont\s*/([A-Za-z0-9+\-_,]+)", pdf_bytes)})
    probs = []
    if b"/FontFile2" not in pdf_bytes:
        probs.append("no TrueType font stream (/FontFile2)")
    if re.search(rb"/Subtype\s*/Type3", pdf_bytes):
        probs.append("Type 3 font present")
    other = [n for n in names if not n.startswith("Arial")]
    if other:
        probs.append(f"fonts other than Arial: {other}")
    return probs, names


# ------------------------------------------------------------------ check C8: the palette
# Machado, Oliveira and Fernandes (2009) simulation matrices at severity 1.0, applied to linear sRGB; OKLab
# distances × 100 (the dataviz skill's validator, ported). Thresholds: normal vision 15 (fail below); CVD 8 target,
# 6 floor (6-8 legal only with secondary encoding: every series here also has its own marker and line style).
MACHADO = {
    "protan": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216],
                        [-0.003882, -0.048116, 1.051998]]),
    "deutan": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413],
                        [-0.011820, 0.042940, 0.968881]]),
    "tritan": np.array([[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602],
                        [0.004733, 0.691367, 0.303900]]),
}


def _lin(hexs):
    c = np.array([int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _oklab(lin):
    lin = np.clip(lin, 0, 1)
    lms = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                    [0.0883024619, 0.2817188376, 0.6299787005]]) @ lin
    l_ = np.cbrt(lms)
    return np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                     [0.0259040371, 0.7827717662, -0.8086757660]]) @ l_


def _contrast_on_white(hexs):
    y = float(np.array([0.2126, 0.7152, 0.0722]) @ _lin(hexs))
    return 1.05 / (y + 0.05)


def _group(color):
    if color in {v["color"] for v in MODEL_STYLE.values()}:
        return "core"
    if color in {s["color"] for s in NONMODEL}:
        return "nonmodel"
    return None


def palette_report():
    """Check C8. Within the core four and within the non-model set, every pair must clear the normal-vision floor
    (15) and the CVD floor (6): FAIL otherwise; WARN for CVD 6-8 and for contrast on white below 3:1 (each series
    also has its own marker, line style and legend or direct label, and every figure's numbers are in a table).
    Across the two groups no set of four clears the floors against all four core colors (searched, log
    2026-12-13 "M8 step 1"), so a figure never puts both groups in one legend (legend_mix, checked per figure);
    where both are drawn (Fig. 17), the axis names each variant. The cross pairs are reported here."""
    cols = {k: v["color"] for k, v in MODEL_STYLE.items()}
    cols.update({f"nonmodel{i}": s["color"] for i, s in enumerate(NONMODEL)})
    names = list(cols)
    pairs, fails, warns = [], [], []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            la, lb = _lin(cols[a]), _lin(cols[b])
            grp = "core" if a in MODEL_STYLE and b in MODEL_STYLE else \
                "nonmodel" if a not in MODEL_STYLE and b not in MODEL_STYLE else "cross"
            row = {"a": a, "b": b, "group": grp, "normal": float(100 * np.linalg.norm(_oklab(la) - _oklab(lb))),
                   "gray_dL": float(100 * abs(_oklab(la)[0] - _oklab(lb)[0]))}
            for k, m in MACHADO.items():
                row[k] = float(100 * np.linalg.norm(_oklab(m @ la) - _oklab(m @ lb)))
            row["cvd_min"] = min(row[k] for k in MACHADO)
            pairs.append(row)
            if grp == "cross":
                continue
            if row["normal"] < 15:
                fails.append(f"{a}/{b}: normal-vision ΔE {row['normal']:.1f} < 15")
            if row["cvd_min"] < 6:
                fails.append(f"{a}/{b}: CVD ΔE {row['cvd_min']:.1f} < 6")
            elif row["cvd_min"] < 8:
                warns.append(f"{a}/{b}: CVD ΔE {row['cvd_min']:.1f} in 6-8 (legal: markers and line styles differ)")
    contrast = {k: round(_contrast_on_white(v), 2) for k, v in cols.items()}
    warns += [f"{k} ({cols[k]}): contrast on white {c:.2f} < 3 (markers, legend and tables carry it)"
              for k, c in contrast.items() if c < 3]

    def mn(g, k):
        return min(p[k] for p in pairs if p["group"] == g)
    return {"colors": cols, "pairs": pairs, "contrast_on_white": contrast,
            **{f"{g}_min_{k}": mn(g, k) for g in ("core", "nonmodel", "cross") for k in ("normal", "cvd_min",
                                                                                        "gray_dL")},
            "fails": fails, "warns": warns, "result": "FAIL" if fails else "pass"}


def legend_mix(fig):
    """Check C8, per figure: no legend holds both a core-model series and a non-model series."""
    probs = []
    for leg in [*fig.legends, *[ax.get_legend() for ax in fig.axes if ax.get_legend() is not None]]:
        groups = set()
        for h in leg.legend_handles:
            c = h.get_color() if hasattr(h, "get_color") else None
            if isinstance(c, str):
                g = _group(c)
                if g:
                    groups.add(g)
        if len(groups) > 1:
            probs.append("a legend mixes core-model and non-model series")
    return probs


# ------------------------------------------------------------------ check C1: protected folders unchanged
def snapshot_finished():
    """(size, mtime_ns) of every file in the protected folders (protected.FINISHED). Taken before and after a run;
    with the sha256 of every input the run reads, this is check C1 (hashing all of them takes too long on the HDD)."""
    from protected import FINISHED
    snap = {}
    for d in FINISHED:
        if d.exists():
            for p in d.rglob("*"):
                if p.is_file():
                    st = p.stat()
                    snap[p.relative_to(RESULTS).as_posix()] = (st.st_size, st.st_mtime_ns)
    return snap
