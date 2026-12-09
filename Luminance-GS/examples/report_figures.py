"""M7 step 5 (Implementation_guides/M7_plan.md, section 7.4 step 5): the proposed figure set for the final report.
Copies only: no figure is re-rendered or changed, and Bart picks the final set.

Writes:
    results/final_figures/report/            numbered copies of the proposed figures (PNG, and the PDF where one
                                             exists), plus contact_sheet.png; git-ignored, since every source is
                                             tracked where it was made (local only, for Word)
    results/final_figures/report_figures.md  the tracked index: number, section, copy name, source path (linked),
                                             sha256, what the figure shows, the limits its caption must carry, and the
                                             results doc that discusses it; plus the appendix sources (not copied
                                             unless --appendix)

Checks (it stops before writing if one fails): every source exists; no output is in a protected folder
(protected.py); after copying, every copy's sha256 equals its source's.

Run from Luminance-GS/examples:
    python report_figures.py              # the proposed set
    python report_figures.py --appendix   # also copy the appendix figures (about 30 MB more)
"""

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from protected import refuse_finished  # noqa: E402

RESULTS = EXAMPLES.parent / "results"
REPO = EXAMPLES.parent.parent
OUT = RESULTS / "final_figures" / "report"
INDEX = RESULTS / "final_figures" / "report_figures.md"
GUIDES = "Luminance-GS/Implementation_guides"

ONE_SEED = "One seed (0)."
V1_STILL = ("Seed 0 and the first test view only (every test view is in the appendix). Row 2 is brightness-matched "
            "with the bm PSNR definition: a display aid, not a correction of the model.")
V1_PATH = ("No GT on a novel path: the frames show consistency across views, not accuracy. The dark × gain panel is a "
           "display aid (one gain per scene, from rung2id).")

# (section, source relative to results/, what it shows, caption limits, results doc)
FIGS = [
    ("Motivation: the official curve (Rung 0, 0.5)", "rung0/summary/figures/q1_curve_shapes.png",
     "The official method's learned curves at step 10k, per scene: the per-view curves, the global curve, the HE-CDF "
     "target and the pseudo curve (view means), and the identity. The shaded bins are the input levels that pixels "
     "use. The per-view curves sit close together, near the HE-CDF target.",
     ONE_SEED + " The official model (baseline) only.", "Rung0_results.md"),
    ("Motivation: the official curve (Rung 0, 0.5)", "rung0/summary_rung05/figures/factorial_effects.png",
     "Rung 0.5's 2×2, colour basis frozen × curve detached: the factorial effects on bm PSNR, LPIPS, hue error and "
     "saturation ratio, per scene and pooled. The bar is the mean over seeds, the whisker the sd, and the grey band "
     "±2× seed noise. Detaching the curve, not the colour basis, carries the detach gain (old H3 not supported).",
     "Three seeds; an effect counts only beyond the grey band.", "Rung0.5_results.md"),
    ("H1: LOM", "rung2/summary/figures/fig1_H1_lom.png",
     "H1 as pre-registered: validation bm PSNR and LPIPS per run for official, detach and rung2 (cdf init) on LOM. "
     "Dots are seeds 0–2 and the bar is the mean. Bike's bm PSNR is the one check that fails.",
     "The H1 rule is per scene (buu, chair, sofa, bike); shrub is shown but does not decide.", "Rung2_results.md"),
    ("H1: LOM", "rung2/summary_rung2id/figures/fig1_H1_lom.png",
     "The same with rung2id (F initialised at the identity), which meets all 12 checks on seeds 0–2. H1b re-tested "
     "it on fresh seeds 3–5 (supported, 12/12).",
     "The identity variant was chosen after seeing seed-0 results; seeds 0–2 here are exploratory, and H1b's seeds "
     "3–5 are the pre-registered test.", "M5_results.md"),
    ("H2: varying exposure", "rung2/summary/figures/fig2_2x2_interaction.png",
     "M3's 2×2 on the ±1 set: curve model (colour: detach, rung2) × dark branch (x: shared, exposure-aware), per "
     "scene and pooled. Dots are seeds; lines join the cell means. The curve model's main effect is H2 (+2.11 dB "
     "pooled, +5.3×).",
     "The ±1 set is LOM with known per-view gains applied to the training photos (M1); the test views are "
     "unchanged.", "Rung2_results.md"),
    ("H2: varying exposure", "rung2/summary/figures/fig3_leak.png",
     "Pseudo-target leak, seed 0: the change in a view's log2 mean pseudo-target brightness against its applied "
     "gain u_k. Slope 1 passes the gain through and slope 0 compensates it. Rung 2 is flat (pooled paired leak "
     "0.012); official and detach pass about half (0.512).",
     ONE_SEED + " The pooled numbers are over seeds 0–2 (Rung2_results.md).", "Rung2_results.md"),
    ("H2: varying exposure", "vexp2/summary/figures/dose_response_pooled.png",
     "E9's dose-response: pooled bm PSNR against the exposure spread (LOM, ±1, ±2 stops) for detach, rung2 and "
     "rung2id (left), and the paired advantage over detach with ±2× noise bars (right). The advantage grows with the "
     "spread (I = +1.98 dB, +3.0×).",
     "Pooled over five scenes; ±2 has no official runs.", "E9_results.md"),
    ("H2: varying exposure", "vexp2/summary/figures/s_recovery_seed0.png",
     "The learned exposures s_k (centred, against LOM's) against the applied gains u_k, per scene, on the ±1 and ±2 "
     "sets, for rung2 and rung2id. The ideal is −u_k (slope −1); the pooled slopes are −1.00 to −1.01.",
     ONE_SEED, "E9_results.md"),
    ("The learned model", "rung2/summary_rung2id/figures/fig6_curves.png",
     "Sofa, seed 0: the views' HE-CDF targets (grey), detach's per-view curves, rung2id's composed curves "
     "F(min(1, 2^{s_k} x)) and its one shared F (black), on LOM and the ±1 set.",
     ONE_SEED + " One scene (sofa).", "M5_results.md"),
    ("Rung 3: a negative result", "rung3b/summary/figures/two_by_two_bm_psnr.png",
     "M6b's decomposition per scene, in bm PSNR with ±2× noise bars, on LOM and the ±1 set: L_z = rung3 − rung2id "
     "(M6's loss), L_a = rung3b − rung3bt (H4b: the two curves free against tied, both with anchored targets) and "
     "A = rung3bt − rung2id. L_z is large and negative, L_a is small: the loss comes from the zone targets, not from "
     "locality (H4c explained).",
     "Three seeds; the interaction's noise is the four-arm noise.", "M6b_results.md"),
    ("Rung 3: a negative result", "rung3b/summary/figures/lit_shadow_ratio_m6b.png",
     "Pseudo-target contrast from the photo-only previews (LOM): the lit/shadow brightness ratio of the photo, the "
     "GT (computed post hoc in M6), rung2id, rung3, rung3bt and rung3b. M6's zone targets flatten the ratio below the "
     "GT's; the anchored targets keep rung2id's.",
     "The previews use the photos only; the GT ratio is post hoc and decides nothing.", "M6b_results.md"),
    ("Qualitative", "final_figures/v1a/main_bike_val0000.png",
     "Bike, first test view: input | official | detach | rung2 | rung2id | GT. Row 1 as rendered, row 2 "
     "brightness-matched, each panel with that view's raw and bm PSNR. Bike is E5's hue scene.",
     V1_STILL, "V1_figures.md"),
    ("Qualitative", "final_figures/v1a/main_buu_val0000.png",
     "Buu, first test view, the same layout. Buu is E5's cost scene: the luminance variant loses bm PSNR there.",
     V1_STILL, "V1_figures.md"),
    ("Qualitative", "final_figures/v1c/gaussians_all_scenes.png",
     "\"Is it really 3D?\": rung2id's Gaussian centres (opacity above 0.5) with the training and test cameras, "
     "oblique view, all five scenes.",
     "Centres only, not the Gaussians' extent or view-dependent colour; opacity above 0.5; cropped to the 1st–99th "
     "percentile box; black points fade on the dark panel.", "V1_figures.md"),
    ("Qualitative", "final_figures/v1c/bike_rung2id_P1_keyframes.png",
     "Bike rung2id along P1 (through the captured views): four keyframes of the dark render × gain, the enhanced "
     "render and the depth.", V1_PATH, "V1_figures.md"),
    ("Qualitative", "final_figures/v1c/bike_compare_P1_keyframes.png",
     "Bike along P1: three keyframes of the four main models' enhanced renders (official, detach, rung2, rung2id), "
     "aligned frame by frame.", V1_PATH + " " + ONE_SEED, "V1_figures.md"),
    ("Future work", "oracle/summary/figures/oracle_budget_bm_psnr.png",
     "A3's oracle error budget: curve-model classes fitted to the GT (O-R2, O-view, O-R3, O-RGB, O-lum) against the "
     "actual method's pseudo-targets (top), and LOM's 2D enhancers scored the same way (bottom). The target, not "
     "the curve class, holds most of the remaining error.",
     "Oracle fits use the GT, so they are bounds, not methods; deterministic, no seed noise.",
     "A3: results/oracle/summary/tables.md and the log, \"A3 results\""),
    ("Future work", "enhfit/summary/figures/enhfit_bm_psnr.png",
     "A4: the Zero-DCE output, anchored to rung2id's brightness, as a target through each curve-model class (top), "
     "and the shared-curve fit to each anchored enhancer (bottom).",
     "Pseudo-target scores, not 3D renders (E10 trains them into 3DGS); the anchor uses no GT; deterministic.",
     "E10_results.md (A4 in brief)"),
    ("Summary figures (M7 step 4)", "final_tables/figures/F_score.png",
     "Every reading with a seed-noise test as effect ÷ noise (symmetric log axis), by class, with the ±2× band and "
     "each verdict.",
     "H1's dot is bike's check. E10 R0 and R2 read \"hurts\" from per-scene harm signals while their pooled dot is "
     "within the band. For hue error, negative is better.", "results/final_tables/tables.md (T2)"),
    ("Summary figures (M7 step 4)", "final_tables/figures/F_hue.png",
     "Bike's hue error per model, LOM and ±1, mean ± sd over seeds 0–2.",
     "Bike only (the scene with the hue flip); saturated pixels only.", "results/final_tables/tables.md (T4d)"),
    ("Summary figures (M7 step 4)", "final_tables/figures/F_params.png",
     "Pooled bm PSNR against curve parameters for the four core models, LOM next to ±1: the Rung 2 models hold "
     "across exposure with 55–76 parameters; official and detach (about 255k) drop.",
     "Models with the same parameter count are drawn side by side; the printed counts are exact.",
     "results/final_tables/tables.md (T1)"),
]
APPENDIX = (["vexp2/summary/figures/dose_response_per_scene.png"]
            + [f"final_figures/v1a/main_{s}_val0000.png" for s in ("chair", "sofa", "shrub")])
APPENDIX_GLOB = ["final_figures/v1a/appendix_*.png"]
NOT_COPIED = [
    ("docs/explainers/pipeline_before_official_explained.pdf", "Bart's interview explainer of the official method "
     "(2026-11-23, frozen at M3). Not proposed for the body: the method figure comes from step 7a's diagram."),
    ("docs/explainers/pipeline_after_rung2_explained.pdf", "Bart's interview explainer of Rung 2 (frozen at M3)."),
    ("final_figures/v1c/*_keyframes.png", "The other 36 keyframe sheets (every scene and model; P2 beyond the "
     "captured views)."),
]


def copy_tag(rel: str) -> str:
    """Where a copy came from, in its name: rung2/summary_rung2id/figures/x.png -> 'rung2_rung2id_'."""
    parts = rel.split("/")
    if parts[0] in ("final_figures", "final_tables"):
        return ""
    return parts[0] + ("" if parts[1] == "summary" else "_" + parts[1].replace("summary_", "")) + "_"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def contact_sheet(items, out):
    from PIL import Image, ImageDraw
    W, H = 640, 470
    cols = 3
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W, rows * H), "white")
    for i, (num, p) in enumerate(items):
        im = Image.open(p).convert("RGB")
        im.thumbnail((W - 20, H - 40))
        x, y = (i % cols) * W, (i // cols) * H
        sheet.paste(im, (x + 10, y + 32))
        ImageDraw.Draw(sheet).text((x + 10, y + 10), f"{num}  {p.name}", fill=(25, 25, 25))
    sheet.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--appendix", action="store_true")
    a = ap.parse_args()

    missing = [f[1] for f in FIGS if not (RESULTS / f[1]).exists()] + [p for p in APPENDIX if not (RESULTS / p).exists()]
    if missing:
        raise SystemExit("[report_figures] missing sources:\n  " + "\n  ".join(missing))
    out = refuse_finished(OUT, "report_figures")
    refuse_finished(INDEX, "report_figures")
    out.mkdir(parents=True, exist_ok=True)
    for old in list(out.glob("F[0-9][0-9]_*")) + list(out.glob("A[0-9][0-9]_*")):  # this script's own earlier copies
        old.unlink()

    rows, sheet_items, bad = [], [], []
    for i, (section, rel, what, limits, doc) in enumerate(FIGS, 1):
        src = RESULTS / rel
        num = f"F{i:02d}"
        copies = []
        for s in [src] + ([src.with_suffix(".pdf")] if src.with_suffix(".pdf").exists() else []):
            dst = out / f"{num}_{copy_tag(rel)}{s.name}"
            shutil.copy2(s, dst)
            if sha256(dst) != sha256(s):
                bad.append(f"{dst.name} differs from {s}")
            copies.append(dst.name)
        rows.append((num, section, copies, rel, sha256(src), what, limits, doc))
        sheet_items.append((num, src))
    app_rows = []
    app_srcs = [RESULTS / p for p in APPENDIX] + sorted(p for g in APPENDIX_GLOB for p in RESULTS.glob(g))
    for j, s in enumerate(app_srcs, 1):
        num = f"A{j:02d}"
        name = "—"
        if a.appendix:
            dst = out / f"{num}_{s.name}"
            shutil.copy2(s, dst)
            if sha256(dst) != sha256(s):
                bad.append(f"{dst.name} differs from {s}")
            name = dst.name
        app_rows.append((num, name, s.relative_to(RESULTS).as_posix(), sha256(s)))
    if bad:
        raise SystemExit("[report_figures] copy check failed:\n  " + "\n  ".join(bad))
    contact_sheet(sheet_items, out / "contact_sheet.png")

    link = lambda rel: f"[{rel}]({rel})"  # noqa: E731  (the index sits in results/final_figures/)
    rel_up = lambda rel: "../" + rel  # noqa: E731
    lines = ["# Report figures: the proposed set (M7 step 5)", "",
             "Written by `Luminance-GS/examples/report_figures.py`. Copies only: no figure is re-rendered or changed. "
             "Bart picks the final set.", "",
             "- **Local copies:** `results/final_figures/report/` holds numbered copies for Word, with "
             "`contact_sheet.png` for browsing. The folder is git-ignored, because each source below is tracked where "
             "it was made. Regenerate it from `Luminance-GS/examples/` with `python report_figures.py` (add "
             "`--appendix` for the A-list).",
             "- **Checked:** every copy's sha256 equals its source's (sha256 below, first 16 hex digits).",
             "- **Captions:** each figure's limits come from its results doc and, for V1, from `V1_figures.md` "
             "(\"What the figures cannot show\").",
             "- **PDF:** the step 4 figures (F19–F21) also come as PDF, for LaTeX. The analysis figures exist as PNG "
             "only.", ""]
    section = None
    for num, sec, copies, rel, h, what, limits, doc in rows:
        if sec != section:
            lines += [f"## {sec}", "", "| No. | Source | What it shows | The caption must say | Discussed in |",
                      "|---|---|---|---|---|"]
            section = sec
        src_txt = f"[{Path(rel).name}]({rel_up(rel)})<br>`{Path(rel).parent.as_posix()}`<br>sha256 `{h[:16]}`"
        doc_txt = doc if (" " in doc or "/" in doc) else f"[{doc}](../../Implementation_guides/{doc})"
        cell = lambda s: s.replace("|", "\\|")  # noqa: E731  (a pipe inside a cell would split the row)
        lines.append(f"| **{num}** | {src_txt} | {cell(what)} | {cell(limits)} | {doc_txt} |")
        if rows[-1][0] == num or rows[[r[0] for r in rows].index(num) + 1][1] != sec:
            lines.append("")
    lines += ["## Appendix (listed; copied only with `--appendix`)", "", "| No. | Source | sha256 |", "|---|---|---|"]
    lines += [f"| {num} | [{rel}]({rel_up(rel)}) | `{h[:16]}` |" for num, name, rel, h in app_rows]
    lines += ["", "## Not copied", ""]
    for rel, why in NOT_COPIED:
        target = f"../../../{rel}" if rel.startswith("docs/") else rel_up(rel)
        lines.append(f"- [`{rel}`]({target}): {why}" if "*" not in rel else f"- `{rel}`: {why}")
    lines += ["", "## Suggested use", "",
              "- **Body:** F01–F02 (motivation); F03 (H1); F05–F07 (H2); F09 (the model); F10–F11 (Rung 3); F12 and "
              "F14 or F15 (qualitative); F19 (the scorecard); F21 (parameters).",
              "- **Appendix or supplementary:** F04, F08, F13, F16, F17–F18 (future work), F20, and the A-list.",
              "- This is a suggestion; the plan leaves the choice to Bart.", ""]
    with open(INDEX, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    n_files = len(list(out.iterdir()))
    print(f"[report_figures] {len(rows)} figures ({n_files} files with PDFs and the contact sheet) -> "
          f"{out.relative_to(REPO)}; index {INDEX.relative_to(REPO)}; every copy equals its source"
          + (f"; appendix {len(app_rows)} copied" if a.appendix else f"; appendix {len(app_rows)} listed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
