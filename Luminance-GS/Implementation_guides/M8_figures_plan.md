# M8 step 1: the report's print-ready figures and tables, with their captions

Written 2026-12-13 for Bart, as a plan for Claude Code on his PC. The tables part (section 7) was added the same day, at Bart's request. **Draft: step 0 (a review against the code) comes before any code.** "M8" is a suggested label for the report milestone; rename it freely.

It follows the report plan agreed in the project chat on 2026-12-13 (single-column IEEE-style report, sections I–XI). The audit behind section 3 was read-only, on Bart's PC, on 2026-12-13.

---

## 0. How to use this plan (for Claude Code)

- **Read first:** `CLAUDE.md` (rules 1–8), this plan, `results/final_figures/report_figures.md` (F01–F21 and their caption limits), `Implementation_guides/V1_figures.md` ("What the figures cannot show"), `docs/report_outline.md`, `results/final_tables/tables.md`, `docs/repo_vs_paper.md` and `docs/experiment_protocol.md` (the noise formula).
- **Step 0 is a review.** Check every data source, loader and claim below against the code. Report findings as a numbered list, and wait for Bart's OK before writing code (as M7 did).
- **Rules that bind here:**
  - rule 1: never commit, push, merge or switch branches; list the changed files and propose a commit message at the end;
  - rule 2: everything here is CPU and reads existing files. Ask before any single job over about 30 minutes;
  - rule 4: log the work (`/log-experiment`);
  - rule 5: no number is typed by hand. Every number in a figure or caption is read from a summary or run file, and its source is recorded;
  - rule 6: protected folders are read-only. All output goes to the new folder in section 1;
  - rule 8: where this plan and the code disagree, the code wins; record the discrepancy.
- **House conventions:** new scripts use `pathlib` and an `if __name__ == "__main__":` guard, run in the `luminancegs` env, and read any path recorded in a `cfg.json` or re-score through `paths.portable()` (M7 step 7b).
- **Work in batches** (sections 6 and 7), in the order Bart writes the report, so he can write while the rest is made. Each figure batch comes with its table batch (A with TA, B with TB, and so on). After each batch, update `captions.md` and `table_captions.md` and tell Bart what is ready.

## 1. Goal and deliverables

**Goal:** every figure and table the report needs, made for a single-column IEEE-style report on US Letter, in one consistent style, plus Markdown files of captions and talking points that Bart can paste from. This section covers the figures; section 7 covers the tables.

**New code** (in `Luminance-GS/examples/`; every old script stays unchanged):

- `report_style.py`: page sizes, fonts, palette, model names and encodings, the save function, and the legibility checks.
- `report_print_figures.py`: one function per figure, the batch order, `captions.md`, `figures.tex`, the contact sheet, the manifest and the checks. Options: `--only KEY [KEY ...]`, `--batch A|B|C|D|E`, `--appendix`, `--list`, `--width` (default 6.5 in), `--out`.
- Captions and talking points as structured templates (a `CAPTIONS` dict in a `report_captions.py`, or inside the main script; the reviewer decides). Their numbers are filled from the source files at build time.

**New output folder:** `Luminance-GS/results/final_figures/print/` (a new subfolder, allowed by rule 6: only `v1a/`, `v1c/` and `videos/` are protected there).

| Path | What |
|---|---|
| `body/NN_key.pdf`, `body/NN_key.png` | the body figures, `NN` = figure number in report order |
| `appendix/NN_key.pdf`, `.png` | appendix figures; IEEE numbers them on from the body (Fig. 25, 26, …) |
| `captions.md` | **for Bart:** per figure, the caption, what it does, what to say about it, its numbers and their sources (section 5) |
| `figures.tex` | one LaTeX `figure` block per figure (`\includegraphics`, `\caption`, `\label{fig:key}`), for the later move to LaTeX |
| `contact_sheet.pdf` | every figure at its print size on Letter pages, for review at 100% zoom |
| `manifest.json` | every input's and output's sha256, the script's sha256, the settings |
| `checks.json` | the results of the checks in section 9 |

The figure order lives in one list (`FIGURES`). If Bart drops or moves a figure, a rerun renumbers the files, `captions.md`, `figures.tex` and every "Fig. N" inside the captions and talking points.

## 2. Decisions already made (Bart, 2026-12-13)

- **Layout:** single-column report in IEEE style. The rough copy is written in Word, then moved to LaTeX (IEEEtran, `onecolumn`, 11 pt).
- **Voice:** "I" in the text. Captions are impersonal.
- **Spelling:** American, everywhere, including text inside figures: color, gray, center, normalized, initialization, behavior.
- **Names:** readable names in the text, code names in tables (section 7.2 for the table rules).
  - **Figures** are exhibits like tables, so legends use code names (`rung2id`) by default. One switch, `LEGEND_NAMES = "code" | "readable"`, flips every legend at once.
  - **Captions** give the readable name with the code name at its first mention, for example "OneCurve-GS with identity initialization (`rung2id`)".
- **Scope:** all new figures (teaser, training-step diagram, roadmap, background sketch, PC1 figure) and a print re-render of every data figure.
- **Tables (added 2026-12-13):** every table each section could use, made as a menu with priorities; Bart drops what he does not need (section 7).

**The name glossary** (put it in `report_style.py` and at the top of `captions.md`; Bart confirms it in step 0):

| Code name | Readable name |
|---|---|
| `official` (runs: `baseline`) | Luminance-GS (official code) |
| `detach` | Luminance-GS with a detached pseudo-target |
| `detachexp` | the same, with the exposure-aware dark branch |
| `rung2` | OneCurve-GS, HE-CDF initialization |
| `rung2id` | OneCurve-GS, identity initialization |
| `rung2exp`, `rung2idexp` | OneCurve-GS with the exposure-aware dark branch |
| `rung2att` | OneCurve-GS with attached exposures |
| `rung2noprior` | OneCurve-GS without the shape prior |
| `rung2idlum` | OneCurve-GS, luminance color mode |
| `rung2idmix` | OneCurve-GS, half-blend color mode |
| `rung3` | two-zone curves (Rung 3) |
| `rung3b`, `rung3bt` | two-zone curves with anchored targets, free and tied (Rung 3b) |
| `enhraw`, `enhfit`, `enhfitrgb`, `r2idfix` | E10's fixed targets: raw Zero-DCE, Zero-DCE through the shared curve, the same per channel, `rung2id`'s own target frozen |

## 3. What exists, and why it needs redoing (audit, 2026-12-13)

- **Resolution:** `rung0_analyze.savefig` writes PNG only, at 150 dpi. Most analysis figures go through it. IEEE asks for at least 300 dpi for photos and 600 dpi for line art, or vector.
- **Text too small in print:** the figures were designed 10–20 in wide. Placed at 6.5 in, their text shrinks to about 4–5 pt. F12's labels are about 20 px tall on a 3,070 px image, which is about 3 pt at 6.5 in.
- **Titles inside the images:** `suptitle` or `set_title` in F01–F11, F14 and F19–F21. IEEE puts the title in the caption.
- **Off-white background:** `SURFACE = "#fcfcfb"` (rung0_analyze) and `SURF` (final_tables) print as a tinted box on white paper.
- **Colors differ between figures:** `rung2_analyze.COLOR` makes official blue, `detach` orange and `rung2` pink. `rung2_ablation.figures_dose` makes `rung2` blue and `rung2id` green. A reader sees blue mean two different models.
- **British spelling inside figures:** "colour-basis channel" (curves_bike), "Gaussian centres" (F14), and others.
- **README diagrams** (`method_*.svg`, `curves_bike_*.svg`): transparent backgrounds, designed 10.5–11 in wide, light and dark themes.
- **A trap:** importing `rung0_analyze` (directly, or through `rung2_analyze`, `vexp_analyze`, `oracle_budget`, `enhancer_fit`, `render_3d`) sets global `rcParams` at import time. `report_style` must apply its own settings after all imports, or draw each figure inside `plt.rc_context(report_style.RC)`.

## 4. Style rules (IEEE)

### 4.1 Size

- US Letter with 1 in margins gives a **6.5 in** text width. Design every figure at its final size, so Word places it at 100%.
- Widths: full **6.5 in**, two-thirds **4.3 in**, half **3.15 in**. Height at most **8.0 in**, leaving room for the caption.
- If the LaTeX text width differs (IEEEtran's default one-column width is wider), scaling by up to about 10% is fine. Beyond that, rerun with `--width`.

### 4.2 Text

- One sans-serif family in every figure: Arial or Helvetica, falling back to DejaVu Sans.
- Sizes at final size: tick labels 8 pt; axis labels, legends and panel headings 9 pt; panel letters 10 pt bold. **Nothing under 7 pt** (check C4).
- No figure titles and no `suptitle`. Short panel headings only where a panel needs a name (a scene, "LOM", "±1 stop").
- Panel letters "(a)", "(b)", … at the top left of each panel or panel group. The caption describes each one.
- Axis labels carry units in parentheses: "bm PSNR (dB)", "hue error (°)", "applied gain $u_k$ (stops)". "↑ better" or "↓ better" may follow a metric name; the caption explains it once.
- Math through mathtext: $s_k$, $u_k$, $2^{s_k}$, $F$, $\mathcal{L}_{\mathrm{low}}$.

### 4.3 Color and encodings

- White background and no transparency.
- **The four core models look the same in every figure.** Hue gives the family (blue = Luminance-GS, orange = OneCurve-GS), and lightness, marker and line style give the variant, so the figures also work in grayscale:

| Model | Color | Marker | Line |
|---|---|---|---|
| `official` | `#1f4e8c` dark blue | circle | solid |
| `detach` | `#6fa8dc` light blue | square | dashed |
| `rung2` | `#f4a261` light orange | diamond | dash-dot |
| `rung2id` | `#d35400` dark orange | triangle | solid |

- Exposure-aware dark-branch cells (`detachexp`, `rung2exp`): their row's color, hollow markers, dotted lines.
- Every other variant appears only in its own figures. Draw it from one non-model set, registered once in `report_style`: black `#000000`, purple `#7b3294`, teal `#1b9e77`, gray `#7f7f7f`, with distinct markers. Effects and differences (F10's L_z, L_a, A; Rung 0.5's factors) use the same non-model set, never the model colors.
- The ±2× noise band is always light gray `#e6e6e6`. Lines are at least 0.75 pt, markers 4–5 pt, and error bars have caps.
- Gains $u_k$: a diverging blue–gray–red map, as in `curves_bike`. Sequential data: `cividis`.
- If the dataviz skill is available, run its palette validator. Either way, check the core four under deuteranopia and protanopia simulations and in grayscale (check C8).

### 4.4 Files

- **PDF:** vector, `pdf.fonttype = 42` (fonts embedded as TrueType), and `metadata={"CreationDate": None, "ModDate": None}` so reruns are byte-identical (as `final_tables.py` does).
- **PNG:** 600 dpi for charts and diagrams, 300 dpi for photo figures. RGB on white. Never upsample a photo beyond its native resolution.
- **Photo figures** (stills, examples, Gaussian centers): draw them in matplotlib, one `imshow` per panel with `interpolation="none"`, and the labels as matplotlib text. Labels are then vector text in the PDF, at the same sizes as every other figure.

### 4.5 Captions (IEEE)

- The caption goes below the figure, as "Fig. N." followed by the text. In the text, write "Fig. 16", "Figs. 14 and 15". IEEE uses the abbreviation even at the start of a sentence.
- The first phrase is a short title in sentence case, ending with a period. Then:
  1. what each panel shows, by its letter;
  2. the encodings (dots = seeds 0–2, bar = mean, whiskers = sd or ±2× seed noise, gray band = ±2× seed noise);
  3. the data (set, scenes, seeds, view, training step);
  4. one sentence with the takeaway and its number;
  5. the limits, from `report_figures.md` and `V1_figures.md` (for example "seed 0 only").
- Each caption stands alone: it defines the abbreviations it uses (bm PSNR, LPIPS, HE-CDF) briefly.
- Code names in monospace (Markdown backticks, LaTeX `\texttt{}`), with the readable name at the first mention.
- Body captions run 40–110 words. Appendix captions may be shorter.
- Where a verdict is quoted, give its class: confirmatory, pre-registered exploratory or post hoc (T2's "Class" column).
- Effects come with their seed-noise multiple: "+1.98 dB (3.0× noise)". Never write "significant"; write "beyond 2× seed noise".
- American spelling; SI units with a space ("23.25 dB"); en dashes in ranges ("seeds 0–2"); "±" and "×" as characters.
- Figures are numbered in order of first citation, and the appendix continues the numbering.

## 5. `captions.md`: what Bart gets

**Top of the file:**

- How to use it:
  - **Word:** References → Insert Caption, with a new label "Fig." (Word's default label is "Figure"). Paste the text after the number.
  - **LaTeX:** use `figures.tex`; IEEEtran prints "Fig. N." itself.
- The name glossary from section 2.
- A table of every figure: number, key, report section, width, file.

**For each figure:**

1. **Heading:** `Fig. N: key` · report section · width.
2. **Files.**
3. **Caption**, ready to paste (Markdown). The LaTeX version is in `figures.tex`.
4. **What the caption does**, in plain words (2–3 sentences): why each part is there.
5. **What to say about it in the text** (3–6 bullets):
   - what it shows;
   - what it means for the project (which hypothesis or question it answers);
   - the result, with effect, noise multiple, class and verdict;
   - the caveats;
   - a suggested lead-in sentence that cites "Fig. N".
6. **Numbers used:** each number with its source file and key, so Bart can check it.
7. **Limits** (from `report_figures.md` and `V1_figures.md`).

**Sources for the words:**

- **Numbers:** `results/final_tables/*.csv` and `numbers.json`, and each experiment's `summary*/numbers.json`. Use `CLAUDE.md`'s prose only to cross-check.
- **Verdicts and classes:** `T2.csv`.
- **Talking points:** the results docs' "What the final report says" sections (M5, E5, M6, M6b, E7, E8, E9, E10), the "Short answers" of the older ones, and `docs/report_outline.md`.

### Worked example (the standard every entry meets)

> #### Fig. 16: `dose` · Section VII-C · full width
>
> **Files:** `body/16_dose.pdf`, `body/16_dose.png`
>
> **Caption:** Fig. 16. Dose response to the exposure spread (E9). (a) Brightness-matched PSNR (bm PSNR), pooled over the five LOM scenes, of Luminance-GS with a detached pseudo-target (`detach`) and of OneCurve-GS with HE-CDF (`rung2`) and identity (`rung2id`) initialization. It is shown on LOM and on the varying-exposure sets, whose training views carry gains of up to ±1 and ±2 stops. Markers are means over seeds 0–2; whiskers are seed standard deviations. (b) Paired advantage over `detach`, with whiskers at ±2× seed noise. The advantage grows with the spread (interaction I = +1.98 dB, 3.0× noise). The official code was not run at ±2 stops.
>
> **What the caption does:** It names the experiment (E9), so the reader can find it in the text. It says exactly what is averaged and what the whiskers mean, so the reader can judge the noise without the text. It gives the one number the figure exists to show, and it says what is missing (no official runs at ±2), so nobody wonders why.
>
> **What to say about it in the text:**
> - **What it shows:** as the photos' exposures differ more, `detach` falls from 23.25 to 21.03 to 18.52 dB, while `rung2` (23.23, 23.11, 22.59) and `rung2id` (23.67, 23.71, 23.28) barely move.
> - **What it means:** this is H2's mechanism in one picture. A curve learned per photo passes part of each exposure change into its target, while one shared curve after an explicit exposure removes it. The more the exposures vary, the more that matters.
> - **The result:** my logged prediction, "grows", came true. I = +1.98 dB at 3.0× four-arm noise (confirmatory), driven by buu and sofa, where `detach` collapses at ±2. H2 also replicates at ±2: +4.07 dB (10.1×).
> - **Caveats:** on raw PSNR the interaction is +1.42 dB (1.7×), under the 2× bar, so the dose response holds on bm PSNR only. The gains are synthetic (8-bit, a JPEG round trip, one draw), and the darkest ±2 views are close to black.
> - **Lead-in:** "Fig. 16 shows how the advantage depends on how much the exposure varies across the photos."
>
> **Numbers used:** pooled bm PSNR means, `T1.csv`; I and its noise, `vexp2/summary/numbers.json` (and T2 "E9 I"); H2 ±2, T2 "H2 ±2"; raw-PSNR I, `vexp2/summary/numbers.json`.
>
> **Limits:** pooled over five scenes; ±2 has no official runs.

## 6. The figures

Figure numbers follow the report's order. **Batches follow Bart's writing order:** A (results) first, then B (sections V–VI), C (section IV), D (sections I, II, VIII, X), E (appendix).

| No. | Key | Section | Batch | Width | Based on |
|---|---|---|---|---|---|
| 1 | `teaser` | I | D | full | new, from V1a's bike renders |
| 2 | `background` | II | D | 2/3 | new |
| 3 | `method_overview` | IV-A | C | full | README `method_*.svg` |
| 4 | `official_curves` | IV-D | C | full | F01 |
| 5 | `pc1_brightness` | IV-D | C | full | new in the repo (the proposal's figure) |
| 6 | `rung05_effects` | IV-E | C | full | F02 |
| 7 | `hue_flip` | IV-E | C | full | Rung 0.5 example strips |
| 8 | `m1_varying` | IV-F | C | full | M1's `fig1_val_lom_vs_varying` |
| 9 | `training_step` | V | B | full | new diagram |
| 10 | `curves_bike` | V-A | B | full | README `curves_bike_*.svg` |
| 11 | `vexp_examples` | VI-B | B | full | `vexp/dataset/preview_bike.jpg`, rebuilt |
| 12 | `roadmap` | VI-G | B | full | new diagram |
| 13 | `params_quality` | VII-A | A | 2/3 | F21 |
| 14 | `h1_lom` | VII-B | A | full | F03 and F04, merged |
| 15 | `h2_2x2` | VII-C | A | full | F05 |
| 16 | `dose` | VII-C | A | full | F07 |
| 17 | `hue_bike` | VII-E | A | 2/3 | F20 |
| 18 | `rung3_decomp` | VII-F | A | full | F10 |
| 19 | `rung3_contrast` | VII-F | A | 2/3 | F11 |
| 20 | `stills_bike` | VII-H | A | full | F12 |
| 21 | `gaussians` | VII-H | A | full | F14 |
| 22 | `scorecard` | VII-I | A | full | F19 |
| 23 | `oracle` | VIII | D | full | F17 |
| 24 | `enhancer_pilot` | X | D | full | F18 |
| 25+ | appendix | App. | E | various | see batch E |

**For every figure, the per-run metrics** come through `rung2_ablation.load_arm` (as `final_tables.py` does) or the original script's loader. Each plotted summary statistic must equal its table or summary value (check C2).

### Batch A: results (section VII)

**13 `params_quality`** (from F21)
- **Data:** `final_tables.py`'s inputs for `fig_params` (the runs, T1's parameter counts); means checked against `T1.csv`.
- **Draw:** pooled bm PSNR (mean ± sd over seeds 0–2) against curve parameters on a log x axis, for the four core models. LOM filled, ±1 hollow, with a thin arrow from each model's LOM point to its ±1 point to show the drop. This replaces F21's set-colored points, which clash with the model palette.
- **Caption must say:** 55–76 against 255,343–255,448 parameters (from T1), and that the counts cover the curve machinery only.
- **Talking points:** the headline (as good on LOM with about 3,400–4,600× fewer curve parameters, better when exposure varies); the eight pooled means; the wall time per run from T1's "Min/run" column (measured on one GPU).

**14 `h1_lom`** (F03 and F04 merged)
- **Data:** per-run validation metrics on LOM for official, `detach`, `rung2` and `rung2id`, seeds 0–2; means checked against `T1_scenes.csv`.
- **Draw:** per scene, four models side by side, dots per seed and a bar at the mean. Panels: (a) bm PSNR, (b) raw PSNR, (c) LPIPS (rule 5: raw and bm side by side). Shrub on a light gray background, marked "does not decide".
- **Caption must say:** the H1 rule as pre-registered (buu, chair, sofa and bike decide; bm PSNR not below −2× noise, SSIM and LPIPS not worse beyond 2×); that `rung2id` on seeds 0–2 is post hoc; and that H1b's confirmatory test used fresh seeds 3–5 (not plotted).
- **Talking points:** H1 not supported, because bike's bm PSNR is −0.15 dB (−3.8×) against a seed noise of 0.04 dB, while pooled it is −0.02 dB (−0.3×); the head start (+0.435 dB, 6.2×, post hoc); H1b supported (12/12, +0.37 dB, 3.7×); E8 shows the gap closes at 50k steps (Δ50 −0.064 dB, −0.7×), so it is early stopping of F.

**15 `h2_2x2`** (F05)
- **Data:** `rung2_analyze`'s ±1 cells `detach`, `detachexp`, `rung2`, `rung2exp`, seeds 0–2; the effects from `results/rung2/summary/numbers.json`.
- **Draw:** a 2×3 grid (five scenes and "pooled"), x = dark branch (shared, exposure-aware), one line per curve model.
- **Caption must say:** the 2×2 design; H2 is the curve model's main effect, +2.11 dB (5.3×), confirmatory, supported; the dark branch's effect, read from the summary.
- **Talking points:** the pseudo-target leak (pooled 0.012 against 0.512); the dark branch improves the dark fit (M2 part A) while image metrics move within noise.

**16 `dose`** (F07): see the worked example in section 5.
- **Data:** `rung2_ablation --mode dose`'s inputs or `results/vexp2/summary/`.

**17 `hue_bike`** (F20)
- **Data:** `T4d.csv`.
- **Draw:** bike's hue error per model, LOM and ±1, mean ± sd. The core four in their colors, the other variants from the non-model set.
- **Caption must say:** how hue error is measured (from `docs/experiment_protocol.md`, "Metrics": saturated pixels only), and that lower is better.
- **Talking points:** the default per-channel model keeps bike's hue error (33.6° on LOM); each fix costs something (E5 luminance mode 9.6°, "fixes at a cost"; E7 half blend 16.9°; the Zero-DCE target 8.1°, exploratory).

**18 `rung3_decomp`** (F10)
- **Data:** `results/rung3b/summary/` (effects and noise per scene).
- **Draw:** L_z, L_a and A per scene and pooled, LOM and ±1, with ±2× noise bars, in non-model colors.
- **Caption must say:** the three definitions in symbols and in words; that the interaction's noise is the four-arm noise.
- **Talking points:** H4 hurts (−3.45 dB, −45.1×); H4c "explained", as predicted (interaction +3.81 dB, 31.7×; R′ 1.10 and 1.00); H4b mixed; the lesson: the zone targets, not locality, cost the quality.

**19 `rung3_contrast`** (F11)
- **Data:** find where `rung2_ablation.figures_rung3b` reads the lit/shadow ratios (the M6b preview); check them against that summary.
- **Draw:** the lit/shadow ratio per scene for the photo, the GT, `rung2id`, `rung3`, `rung3bt` and `rung3b`.
- **Caption must say:** the previews use the photos only; the GT ratio was computed post hoc and decides nothing.
- **Talking points:** M6's zone targets flatten the contrast (1.12–1.27) below the GT's (1.33–1.70); one global curve already matches it; A2 shows this is not a 10k-budget artefact.

**20 `stills_bike`** (F12, recomposed)
- **Data:** `final_figures.scene_views("bike", …)` for the main models, which also runs the PNG check (stop if it fails); seed 0, the first test view.
- **Draw:** 2 rows × 6 columns: the dark input (as captured, and matched to the GT mean), official, `detach`, `rung2`, `rung2id`, GT. Row 1 as rendered, row 2 brightness-matched. Under each render, "PSNR x · bm PSNR y" for this view, at 8 pt.
- **Caption must say:** the fixed V1 rule (seed 0, first test view: not chosen by eye); row 2 is a display aid using the bm PSNR definition, not a correction of the model; the numbers are this view's, not the means.
- **Talking points:** the official render's gray veil and red front wheel (the hue flip); bike is also the scene where H1 fails, so the example is not flattering by choice.

**21 `gaussians`** (F14)
- **Data:** `render_3d.gaussian_cloud` on each scene's `rung2id` seed-0 checkpoint (local, CPU), as `render_3d.py --scatter` does; output to the new folder only.
- **Draw:** five panels, oblique view, Gaussian centers with opacity above 0.5, colored by their own color; training and test cameras in non-model colors (black and gray, not blue and red). Test a white or light gray panel against the current dark one, and keep whichever reads better on paper.
- **Caption must say:** the limits from `report_figures.md` (centers only, opacity above 0.5, the 1st–99th percentile crop).
- **Talking points:** the reconstruction is a real 3D scene, not a 2D filter; the captured arc is only 37–59°.

**22 `scorecard`** (F19)
- **Data:** `T2.csv`.
- **Draw:** every reading with a seed-noise test as effect ÷ noise on a symmetric log axis, grouped by class, with the ±2× band and the verdict word at the right. Mark whether a logged prediction matched.
- **Caption must say:** F19's limits (H1's dot is bike's check; E10 R0 and R2 read "hurts" from per-scene harms while their pooled dot sits in the band; for hue error, negative is better).
- **Talking points:** 42 readings; 15 of 22 logged predictions matched (compute both numbers from T2 and check them); the misses stated plainly (A3 P4 and P5, the five E10 guesses).

### Batch B: method and design (sections V and VI)

**9 `training_step`** (new diagram)
- **Verify before drawing:** read `Runner.rung2_forward`, `rung2.py` (`ExposureCurve`, `curve_loss`, `hist_target`) and the loss in `train()`. Draw what the code does, not what this plan says. As read on 2026-12-13: `loss = L_low + 0.5·L_enh + L_spa + 10·L_curve`, where L_low and L_enh are each (1 − λ_ssim)·L1 + λ_ssim·(1 − SSIM).
- **Draw** one training step for view k:
  - the photo I_k and its pose → the 3D Gaussians → the dual rasterizer → the dark render and the enhanced render;
  - L_low between the dark render and I_k. On the varying sets, the exposure-aware dark branch scales the dark render by 2^{−s_k} (a dashed box, "varying sets only");
  - the pseudo-target P_k = F(min(1, 2^{s_k} I_k)), per channel, through a stop-gradient, into L_enh against the enhanced render; L_spa between the enhanced render and I_k;
  - the curve branch: I_k's histogram → the HE-CDF target, shifted one bin → the curve loss (with the global γ prior and smoothness) → F (K = 32 knots) and s_k (initialized from mean brightness, mean zero).
- **Mark** which loss trains which parameters, as confirmed in the code. Solid arrows for forward data, a dashed red "no gradient" mark at the stop-gradient, a small legend, and the count K + N + 1.
- **Style:** the same fonts; the curve branch in the OneCurve-GS orange family; the 3DGS part in gray.
- **Caption and talking points:** the detached target means the pseudo-targets depend on the photos alone (see `docs/repo_vs_paper.md` #13); the attached-exposure ablation (H3) is the test of letting 3D information back in.

**10 `curves_bike`** (README `curves_bike_*.svg`)
- **Data:** `results/vexp/bike_baseline_seed0` and `bike_rung2id_seed0`, `diagnostics/curves_step10000.npz` (local); gains from `results/vexp/dataset/gains.json`. Parameter counts read from the runs (255,413 and 69 in the README), never typed.
- **Draw:** as `readme_media.curves_figure`, in print style: white, 6.5 in, the axis label "color-basis channel".
- **Caption must say:** that the two x axes differ (left: the view's color-basis channel, min–max encoded; right: the RGB value, limited to 0–0.35 where the pixels are), and what the colors mean.
- **Talking points:** the leak, shown directly: Luminance-GS's per-view curves rise with the gain, while OneCurve-GS slides one curve; the pooled leak 0.012 against 0.512.

**11 `vexp_examples`** (rebuilt from the data)
- **Data:** `data/LOM_full/bike/low/`, `data/LOM_vexp/bike/low/`, `data/LOM_vexp2/bike/low/`, and the gains in `results/vexp/dataset/gains.json` and `results/vexp2/dataset/`. Use the same six views as `preview_bike.jpg` if `build_vexp.py` records how it chose them; otherwise six views spread evenly in u_k.
- **Draw:** three rows (LOM, ±1, ±2) × six views sorted by u_k, with "u = −0.97" under each column at 8 pt. All rows get the same display gain (for example ×4), so the dark photos show on paper.
- **Caption must say:** the display gain; that the test views and their GT are unchanged; how the gains were drawn (read the sampling scheme from `build_vexp.py` and its manifest; do not assume); the JPEG round trip and the realized-ratio tolerance (from the manifests).
- **Checks:** each printed u_k equals the manifest's value.

**12 `roadmap`** (new diagram)
- **Content:** one node per experiment in time order: reproduction, Rung 0, Rung 0.5, M1, M2, M3, M3 5.3, M5 (E1–E4, E6, A1), E5, M6, A2, M6b, A3, E7, E8, E9, A4, E10, A4+. Each node has its dates, its question in at most 8 words, its runs (or "CPU"), and verdict chips for its readings.
- **Arrows** show what led to what: Rung 0 → Rung 0.5 → Rung 2's design; the head start → H1b; M6 → M6b and A3; A3 → A4 → E10. Draw the freeze (7 Dec) as a line.
- **Sources:** runs and GPU-hours from `results/final_tables/index.csv`; verdicts from `T2.csv`; dates from the dated headings in `docs/RESEARCH_LOG.md`. Nothing typed.
- **Chips:** the verdict word is printed on each chip, so color is secondary. Do not reuse model colors.
- **Size:** at most one page (6.5 × 8 in).
- **Caption must say:** what nodes, arrows and chips mean; 675 runs and 94.7 GPU-hours in all (from `index.csv`).

### Batch C: the upstream method and its diagnostics (section IV)

**3 `method_overview`** (README `method_*.svg`)
- Redraw `readme_media.method_diagram` at 6.5 in with every text at least 8 pt, on white. Same content, numbers from T1 through the code. "color basis" in American spelling. Luminance-GS's row in the blue family, OneCurve-GS's in the orange family.

**4 `official_curves`** (F01)
- **Data:** `rung0_analyze.load_run(scene, "baseline", 0)["curves"][final]` (local npz).
- **Draw:** a 2×3 grid (five scenes and a legend cell) with F01's content: per-view curves (thin), the global curve, the view-mean HE-CDF target, the view-mean pseudo curve, the identity, and the used input levels shaded. Put "input level (0–1)" on the x axis instead of "LUT bin".
- **Caption and talking points:** official code, seed 0, step 10k. The curves are already monotone (except shrub, by at most 5/255), and every pixel uses only the bottom 14–25% of the curve (from `Rung0_results.md`).

**5 `pc1_brightness`** (new in the repo)
- **Data:** the same npz files (`curve_adj`, `mean_brightness`, `bin_hist`).
- **Draw:**
  - (a) sofa's per-view curves over the used input range, colored by the view's mean brightness;
  - (b)–(f) each scene's first-principal-component score against view mean brightness.
- **Method,** as in the proposal script `docs/proposal/scripts/make_figs.py` (project files):
  - center the per-view curves on the scene mean and take the SVD;
  - PC1 score = U[:, 0]·S[0], oriented so that positive means the curve sits higher, and shown as the RMS shift in 1/255 units (score / √255 × 255);
  - share = S[0]² / ΣS²; r = Pearson(score, mean brightness).
- **Check:** the five shares lie in 99.2–99.8% and |r| in 0.97–1.00, as in `Rung0_results.md`. Stop if not.
- **Talking points:** the 255-value per-view curves differ across views by essentially one number, and it follows brightness (r ≈ +1): brighter photos get higher curves. That is why one exposure per view can replace them, and M1 shows the sign follows brightness rather than compensating it.

**6 `rung05_effects`** (F02)
- **Data:** `results/rung0/summary_rung05/factorial_effects.csv`.
- **Draw:** body version with two panels, (a) bm PSNR and (b) hue error: the effects of freezing the basis, detaching the curve, and their interaction, per scene and pooled, mean ± sd, with the ±2× band. The all-metric version goes to the appendix.
- **Talking points:** detaching the curve explains 85–100% of the detach gain where it is real (90% pooled); freezing the basis explains 10–42% (old H3 not supported).

**7 `hue_flip`** (Rung 0.5 example)
- **Data:** each Rung 0.5 cell's `rescore/example_29_in_pseudo_render_gt.png` (bike, view 29, seed 0). Step 0 checks what the strip holds and how view 29 was chosen (Rung 0.5's plan or log). If it was chosen by eye, the caption says so.
- **Draw:** official (baseline) against `detach`, two rows × four columns (input, pseudo-target, enhanced render, GT), with matplotlib labels. Add the other two cells only if they read clearly at 6.5 in.

**8 `m1_varying`** (M1's figure)
- **Data:** `vexp_analyze`'s loaders, checked against `results/vexp/summary/`.
- **Draw:** official and `detach` per scene, LOM hollow and ±1 filled. Panels: (a) bm PSNR, (b) raw PSNR, (c) LPIPS.
- **Talking points:** official loses 2.69 dB pooled from LOM to ±1 (22.00 to 19.31, T1), and `detach` loses 2.22 (23.25 to 21.03). This is the problem H2 targets.

### Batch D: introduction, background, discussion, future work

**1 `teaser`** (new)
- **Data:** `final_figures.scene_views("bike", …)`, bike, seed 0, first test view (V1's fixed rule; PNG check on).
- **Draw:** one row of four panels: the dark input as captured (×1), official, `rung2id`, GT, each with "PSNR · bm PSNR" for this view. Under the images, one line: "Luminance-GS: N curve parameters · OneCurve-GS: L_k(x) = F(min(1, 2^{s_k} x)), M parameters", with N and M read from bike's runs.
- **Caption must say:** the fixed selection rule, and that the numbers are this view's.

**2 `background`** (new; lowest priority, Bart may drop it)
- **Data:** bike `rung2id` seed 0 on LOM: the learned F, one view's HE-CDF target, and the run's s_k values.
- **Draw:**
  - (a) F with the HE-CDF target and the identity, over the input range the pixels use;
  - (b) F(min(1, 2^{s} x)) for s = −1, 0, +1 on a log₂ x axis. On that axis an exposure change is a pure horizontal shift, which is the idea of the model.
- **Caption:** explains stops (one stop doubles the light) and the shift.

**23 `oracle`** (F17)
- **Data:** first, check whether `results/oracle/summary/` stores every value the figure plots. If it does, re-plot from it. If it does not, rerun the deterministic fit into a scratch folder (about 10 min, CPU) and check it equals the protected tables before plotting.
- **Caption must say:** oracle fits use the GT, so they are bounds, not methods; deterministic, no seed noise.
- **Talking points:** P1–P3 hold (one curve plus exposures is within 0.21 dB of free per-view curves even with perfect targets; two zones could gain at most 0.30 dB pooled; the target costs 1.28–3.09 dB); P4 and P5 fail (color). The remaining error is in the target, not the curve model.

**24 `enhancer_pilot`** (F18)
- **Data:** `results/enhfit/summary/`, with the same approach as `oracle`.
- **Caption must say:** pseudo-target scores, not 3D renders; the anchor uses no GT; deterministic.
- **Talking points:** E10's trained result (+1.02 dB, 13.4×, mixed; pre-registered exploratory); the control (R1b) shows the gain is the target's content; the other enhancers are worse targets (A4+).

### Batch E: appendix (numbering continues after the body)

- **Redrawn in print style:** Rung 0.5's all-metric effects; the leak (F06, as a 2×3 grid); s_k recovery (F08); sofa's curves (F09); the per-scene dose response (A01).
- **Test-view stills:** one figure per scene instead of 25 separate ones. Rows are test views; columns are input, official, `detach`, `rung2`, `rung2id`, GT; renders as rendered, with "PSNR · bm PSNR" under each. Same drawing function as Fig. 20.
- **Keyframes** (F15, F16): copy them (sha256 recorded), crop off any baked-in title, and state the crop in the caption.
- Rung 3's zone curves, only if Bart wants them.

## 7. The tables

Added 2026-12-13 at Bart's request: every table the report could use, section by section, built by one script in the same style. **It is a menu.** Each table has a priority (section 7.3), and Bart drops what he does not need; a rerun renumbers the rest.

### 7.1 Deliverables

**New code and inputs:**

- `Luminance-GS/examples/report_tables.py`: one function per table, a `TABLES` list that sets the order, the table captions file, the LaTeX and Word outputs, the manifest and the checks. Options: `--only KEY [KEY ...]`, `--batch TA|TB|TC|TD|TE`, `--appendix`, `--list`, `--out`, `--selftest`.
  - It reuses `final_tables.py`'s loaders and formatters (`load_t1`, `per_seed`, `fnd`, `pm`, `eff_disp`, `uminus`, `tex_escape`) by import, and never writes into `results/final_tables/`.
  - `report_print_figures.py` imports `report_tables.TABLES`, so a figure caption that cites a table ("values in Table XII") is renumbered with it.
- `report/paper_reported.csv` (new, at the repository root next to `references.bib`): the paper's numbers, transcribed from the PDF (section 7.5). These are the only hand-typed numbers in M8, and check C12 tests them.

**New output folder:** `Luminance-GS/results/report_tables/` (new; not protected until Bart has reviewed it).

| Path | What |
|---|---|
| `body/NN_key.{tex,html,csv,md}`, `appendix/NN_key.*` | each table on its own; `NN` = table number in report order, as an Arabic number for sorting |
| `tables.tex` | every table as a LaTeX `table` float: `\caption` (above), `\label{tab:key}`, `threeparttable` with its notes. Long appendix tables use `longtable` with the header repeated |
| `tables_preamble.tex` | the packages `tables.tex` needs: `booktabs`, `threeparttable`, `longtable`, `array` |
| `tables_word.html` | every table in one file, styled as IEEE tables (Times New Roman 8 pt, three horizontal rules, caption above, notes below) for Word. Bart opens it in Word and copies a table into his draft, or saves it as `.docx` |
| `table_captions.md` | **for Bart:** per table, the title, the notes, what they do, what to say about the table, its numbers and sources, its limits (section 7.6) |
| `table_test.pdf` | if `pdflatex` is on the PATH: every table compiled in a test IEEEtran document (`onecolumn`, 11 pt), for the width check and a visual review |
| `manifest.json`, `checks.json` | as for the figures |

### 7.2 IEEE rules for tables

**Verified (IEEEtran HOWTO; the IEEE style material used for the figures):**

- Tables are numbered with **Roman numerals** (TABLE I, II, …) in order of first citation. Figures use Arabic numerals, in a separate sequence. The appendix continues the numbering, as for figures.
- In the text, write "Table IV", with a capital T and never abbreviated. Cite every table before it appears. After it, add one sentence on what to look at.
- **The caption goes above the table**, centered: "TABLE IV" on one line, then a short title. In LaTeX, put `\caption` before the `tabular`, and IEEEtran sets the title in small caps itself.
- Text inside the table is `\footnotesize` (8 pt in an 11 pt document), IEEEtran's default for tables.
- **Open sides:** no vertical rules. Use three horizontal rules (top, below the header, bottom), as `booktabs` draws them. A light `\cmidrule` may separate groups of rows.

**In Word:** References → Insert Caption → New Label "TABLE" (capitals). Then Numbering → Format "I, II, III", and Position "Above selected item". Center the caption, and put the title on the next line in Small Caps (Font dialog). Cross-references (Insert → Cross-reference → "Only label and number") then stay correct when tables move.

**Conventions to confirm in step 0** against IEEEtran's `bare_jrnl.tex` and the IEEE Word template:

- The title is a noun phrase in title case, with no full sentences. Explanations go in the notes under the table.
- Notes under the table: first a general note ("Note: …"), then specific footnotes, marked in cells or headers with superscript lowercase letters (a, b, c).
- Units go in the column header, in parentheses: "bm PSNR (dB)".

**House rules for this report:**

- **Names:** code names in cells (Bart's decision), in monospace (`\texttt{}`; Consolas in Word). Readable names come from Table `variants` and the glossary.
- **Decimals:** PSNR 2, SSIM and LPIPS 4 (as `final_tables.MND`), noise multiples 1, minutes 1, GPU-hours 1. Use leading zeros ("0.1824"), a true minus sign "−", and the same decimals for the sd as for the mean.
- **Arrows:** ↑ and ↓ after a metric mean higher or lower is better. Define them once in each table's note.
- **Effects:** write them as "+1.98 (3.0×)". An asterisk marks |×| > 2 ("beyond 2× seed noise"), as `final_tables` does, and each table's note defines it.
- **No bold "best" values.** Bold implies a winner, and the 2× rule decides that. Verdict words are copied from `T2.csv` exactly.
- **Each table stands alone:** its note defines the abbreviations (bm PSNR, sd, LPIPS) and states the data, seeds and step.
- **Width:** each table fits 6.5 in at 8 pt. Never shrink a table with `\resizebox` or a smaller font: split it into panels, or move columns to the appendix version.
- **Spelling:** American in every header, cell, title and note. The existing T-tables say "Colour"; a spelling map fixes that on output, and check C15 enforces it.

### 7.3 The table list

Priority: **core** = the report needs it; **rec** = recommended; **opt** = optional, drop freely. The 11 core tables are the suggested minimum. Core plus recommended gives 21 in the body; all of them give 24.

Batches match the figure batches: TA goes with A (results), TB with B, TC with C, TD with D, and TE with E (appendix). Numbers are Roman, in report order, and are recomputed from `TABLES`.

| No. | Key | Section | Priority | Batch | Based on |
|---|---|---|---|---|---|
| I | `related_reported` | III | opt | TD | the paper's Table 6 (means), via `paper_reported.csv` |
| II | `diffs_key` | IV-B | core | TC | `docs/repo_vs_paper.md`, 6 of 14 rows |
| III | `reproduction` | IV-C | core | TC | the paper's Tables 6 and 7 against T1_scenes (official) |
| IV | `rung0_diag` | IV-D | rec | TC | `results/rung0/summary/*.csv` |
| V | `rung05_shares` | IV-E | rec | TC | `results/rung0/summary_rung05/detach_gain_shares.csv` |
| VI | `params` | V-F | core | TB | module counts, `rung2_state.json`, T1 |
| VII | `variants` | V-G | core | TB | `run_rung0.VARIANTS`, `final_tables.EXPERIMENTS`, the glossary |
| VIII | `hypotheses` | VI-A | core | TB | `T2.csv` (16 confirmatory rows) and the plan sections it names |
| IX | `datasets` | VI-B | core | TB | transforms files, `vexp*/dataset/gains.csv`, V1's azimuth spans |
| X | `training` | VI-C | rec | TB | `Config` defaults, one `cfg.json` per variant, `train()` |
| XI | `index` | VI-G | rec | TB | `index.csv` |
| XII | `main` | VII-A | core | TA | T1 |
| XIII | `scorecard` | VII-A | core | TA | T2, confirmatory rows |
| XIV | `h1_checks` | VII-B | core | TA | `rung2/summary`, `h1b/summary` |
| XV | `budget50k` | VII-B | rec | TA | T3c |
| XVI | `h2_scenes` | VII-C | core | TA | `rung2/summary`, `vexp2/summary` |
| XVII | `ablations` | VII-D | rec | TA | T3a |
| XVIII | `color_variants` | VII-E | rec | TA | T3b, rows E5 and E7 |
| XIX | `hue` | VII-E | opt | TA | T4d (Fig. 17 shows the same numbers) |
| XX | `rung3` | VII-F | core | TA | `rung3b/summary`, T3b's Rung 3 rows |
| XXI | `overexp` | VII-G | rec | TA | `overexp/summary` |
| XXII | `oracle` | VIII | rec | TD | T4a (Fig. 23 shows it too: keep one or both) |
| XXIII | `enhancers` | X | opt | TD | T4b |
| XXIV | `e10` | X | rec | TD | T4c |
| XXV+ | appendix | App. | — | TE | section 7.4, batch TE |

**Front matter:** the Nomenclature is an unnumbered list of symbols and abbreviations, not a table. The script writes it to `table_captions.md` as `nomenclature`: symbols x, k, N, s_k, u_k, F, K, γ, L_k, the losses; abbreviations bm PSNR, HE-CDF, LOM, sd. Each symbol gets the section where it is defined. Variant names point to Table `variants`.

### 7.4 Specifications

Each entry gives a draft title, the columns, the rows, the source and the notes. Step 0 may change a column if the source does not hold what is assumed here (rule 8), and records it.

**Values:** every value in a new table is read from a file or computed by a simple aggregation: a mean over seeds, a min or max over views, a count. Paired effects use `rung2_ablation`'s own effect and noise functions, unchanged. Where a summary already holds a value, the table's value must equal it (check C11).

#### Batch TC: section IV

- **`diffs_key`** (core). *Key Differences Between the Paper and the Released Code.*
  - **Columns:** No. | Item | Paper [1] | Released code | Consequence here.
  - **Rows:** differences 5, 7, 8, 12, 13 and 14, in that order (the outline's six).
  - **Source:** the first four columns are parsed from the table in `docs/repo_vs_paper.md`. "Consequence here" comes from a small `CONSEQUENCE` dict of short phrases, written from that file's "Why each one matters". Any number in it must appear in that file.
  - **Note:** the full list (14 rows, with code locations) is in Appendix A. Wording stays neutral: "differs from", not "bug". The authors' README reports training fixes after publication.
- **`reproduction`** (core). *The Official Code: Reported and Reproduced Results on LOM.*
  - **Panels:** (a) low light, (b) overexposure.
  - **Rows:** buu, chair, sofa, bike, shrub, mean.
  - **Columns:** Scene | PSNR (dB) ↑ [1] / ours | SSIM ↑ [1] / ours | LPIPS ↓ [1] / ours | bm PSNR (dB) ↑ ours.
  - **Source:**
    - The paper's values come from `paper_reported.csv` (Table 6 for low light, Table 7 for overexposure; arXiv v2, p. 14).
    - Ours are `official` (runs named `baseline`), seeds 0–2, from `T1_scenes.csv` (Data `LOM` and `over_exp`). The mean row is T1's pooled value.
  - **Notes:**
    - [1]'s PSNR is raw PSNR. [1] does not report bm PSNR.
    - Ours are mean ± sd over seeds 0–2. Step 0 confirms how T1 computes the pooled ± and states it.
    - If the table is too wide, show our means only here and point to Appendix B for the sd.
    - Optional footnote: the seed-42 reproduction on buu, chair and sofa, from `results/reproduction/average_results.md`.
- **`rung0_diag`** (rec). *Diagnostics of the Official Learned Curves (Rung 0).*
  - **Rows:** five scenes, `baseline`, seeds 0–2, at the final step.
  - **Columns** (source CSV and field in brackets):
    - Training views (`pca_per_run.n_views`);
    - Decreasing steps, max over views (`monotonicity_per_run_step`, the final step);
    - PC1 share (%) (`pca_per_run.pc1_frac`);
    - |r|, PC1 against brightness (`abs_r_pc1_brightness`);
    - Cross-view spread (1/255) (`cross_view_spread.perbin_std_hit_x255`);
    - Bins used (%) (`bin_coverage.bins_hit_frac_mean`);
    - Monotone fit error at K = 32 (1/255) (`pl_fit_monotone_per_scene`, the row with Rung 2's knot spacing, `mae_hit_x255`).
  - **Aggregation:** mean over seeds; max for the decreasing-step count.
  - **Step 0:** checks each field's meaning in `rung0_analyze.py` and `Rung0_results.md`, and drops any column it cannot pin down.
  - **Check:** the rounded values reproduce `Rung0_results.md`'s quoted ranges (PC1 99.2–99.8%, |r| 0.97–1.00).
- **`rung05_shares`** (rec). *What Carries the Detach Gain (Rung 0.5).*
  - **Rows:** scenes, then pooled, for bm PSNR and LPIPS. Step 0 picks the metrics from the CSV's `metric` values.
  - **Columns:** Scene | Metric | Detach gain (× noise) | Share from detaching the curve | Share from freezing the color basis (removed first / last).
  - **Source:** `detach_gain_shares.csv` (`detach_total`, `noise`, `detach_gain_real`, `share_curve_first`, `share_freeze_first`, `share_freeze_last`) and `summary_rung05/numbers.json` for pooled.
  - **Notes:**
    - Shares are only shown where the gain is real (`detach_gain_real`); elsewhere "—". A share of a small gain can exceed 100% or be negative.
    - "First / last" is the order in which the factor is removed in the 2 × 2. Define it from `Rung0.5_results.md`.

#### Batch TB: sections V and VI

- **`params`** (core). *Curve Parameters and Cost per Model.*
  - **Columns:** Component | Luminance-GS (official) | OneCurve-GS.
  - **Rows:**
    - global curve; bias network; shape network; color basis (per view);
    - shared curve F (K knots); exposures s_k (one per view); shape prior γ;
    - total for N training views (as a formula);
    - total on LOM (min–max over scenes);
    - minutes per run (LOM mean, T1).
  - **Source:**
    - Official counts: build the official modules on the CPU exactly as `Runner.__init__` does (no training), and sum `p.numel()` per module. The sum must equal T1's note (255,233 + 5 per training view) and every per-scene "Curve params" in `T1_scenes.csv`.
    - OneCurve-GS: each run's `rung2_state.json` (K + N + 1), checked against `T1_scenes.csv`.
  - **Step 0:** confirms which modules `final_tables` counts as "curve".
  - **Note:** the Gaussians' own parameters are not counted; both models have them.
- **`variants`** (core). *Model Variants.*
  - **Columns:** Code name | Readable name | What changes from `detach` (or from `rung2id`) | Used in.
  - **Rows:** every variant with runs in `final_tables.EXPERIMENTS`, plus E10's four arms.
  - **Source:**
    - readable names from the glossary (section 2);
    - "what changes", one phrase each, from `run_rung0.VARIANTS` and the plans;
    - "Used in" lists the experiment IDs from `final_tables.EXPERIMENTS`.
  - **Appendix version:** `variants_flags` adds the exact flags, verbatim from `run_rung0.VARIANTS`.
- **`hypotheses`** (core). *Hypotheses and Pre-Registered Decision Rules.*
  - **Rows:** the 16 confirmatory readings in `T2.csv`, grouped by milestone.
  - **Columns:** ID | Claim | Comparison and data | Metric | Decision rule | Logged prediction | Logged on.
  - **Source:**
    - `T2.csv`: ID, Claim, Comparison, Metric, Logged prediction, and "Pre-registered", split into the plan section and the date.
    - "Decision rule": a `RULES` dict, one short sentence per ID, written from the plan section that T2 names. The script checks that the section exists in that file; Bart checks the wording.
  - **No verdicts here.** This table shows what was fixed before the runs; Table `scorecard` gives the outcomes.
  - The pre-registered exploratory readings are listed in Appendix C.
  - **Width:** seven text columns. Use fixed `p{}` widths, and merge "Logged on" into the ID cell if needed.
- **`datasets`** (core). *Scenes and Data Sets.*
  - **Rows:** five scenes and a total row.
  - **Columns:** Scene | Training views | Test views | Mean input level | Azimuth span (°) | u_k range, ±1 set (stops) | u_k range, ±2 set (stops) | Max realized error (stops) | Role (decides / tier 3).
  - **Source:**
    - view counts from `transforms_train.json` and `transforms_val.json`, the files `datasets/colmap.py` uses for `lentrain` and `lenval` (step 0 confirms);
    - mean input level: the mean of `mean_in` over the scene's rows in `results/vexp/dataset/gains.csv` (the LOM photo before the gain; step 0 confirms the scale);
    - u_k range: min and max of `u` in `vexp/` and `vexp2/dataset/gains.csv`;
    - realized error: max |`log2_ratio` − `u`|;
    - azimuth span: V1's table in `V1_figures.md` and `results/final_figures/v1c/paths.json`.
  - **Notes:** image size 374 × 499 (read from one image); dataset seed 701; stratified u; JPEG quality 100, 4:4:4; shrub never decides; the overexposure split uses the same views (step 0 confirms).
- **`training`** (rec). *Training Settings.*
  - **Columns:** Setting | official and `detach` | OneCurve-GS.
  - **Rows:**
    - steps; seeds; SSIM weight; loss weights (L_low, L_enh, L_spa, L_hist);
    - Gaussian learning rates; curve learning rate; learning rates for F, s and γ;
    - K and knot spacing; F initialization; s initialization; dark branch; pseudo-target detached or not.
  - **Source:** `Config` defaults; one `cfg.json` per variant (buu, seed 0), compared field by field; the loss weights read from `train()`, with line numbers recorded.
  - **Note:** every other setting is the official default (Appendix F).
- **`index`** (rec). *Experiment Index.*
  - **Columns:** ID | Question | Runs | GPU-hours | Report section.
  - **Source:** `index.csv`, plus a total row from `final_tables`' `numbers.json`. "Report section" comes from a small map in the script and replaces the results-doc column, which belongs in Appendix G.

#### Batch TA: section VII

- **`main`** (core). T1 in IEEE form; the worked example in section 7.6.
- **`scorecard`** (core). *Confirmatory Readings and Verdicts.*
  - **Rows:** the 16 confirmatory rows of `T2.csv`.
  - **Columns:** ID | Comparison | Metric | Effect (× noise) | Verdict | Logged prediction | Matched.
  - **Note:** the effect is in dB for PSNR; the rules are in Table `hypotheses`; all 42 readings are in Appendix C.
- **`h1_checks`** (core). *H1 and H1b: the Twelve Checks Against `detach` on LOM.*
  - **Panels:** (a) `rung2` − `detach`, seeds 0–2; (b) `rung2id` − `detach`, seeds 3–5.
  - **Rows:** buu, chair, sofa, bike, then pooled; shrub as tier 3, in a footnote row.
  - **Columns:** Scene | bm PSNR (× noise) | SSIM (× noise) | LPIPS (× noise). A failed check is marked with a dagger (†), defined in the note.
  - **Source:** (a) `rung2/summary/numbers.json` and `R1_H1_lom_cells.csv`; (b) `h1b/summary/effects.csv` (comparison `rung2id − detach`).
  - **Rule:** M2 plan 6.5.
  - **Check:** the count of checks met equals T2's verdicts (H1 not supported, bike's bm PSNR failing; H1b 12 of 12).
  - **Optional panel (c):** `rung2id` − `detach` on seeds 0–2 (the post hoc head start), labeled post hoc.
- **`budget50k`** (rec). T3c in IEEE form. *Training Budget: 10k Against 50k Steps (E8).* Notes: R2-PH is post hoc; the run that diverged.
- **`h2_scenes`** (core). *H2 per Scene: `rung2` Against `detach` Under Varying Exposure.*
  - **Rows:** five scenes, pooled, pooled without shrub.
  - **Columns:** ±1: bm PSNR (× noise), PSNR (× noise), leak (`rung2` / `detach`); ±2: bm PSNR (× noise), PSNR (× noise).
  - **Source:**
    - ±1: the plain paired difference from the per-seed cells in `rung2/summary` (`R3_2x2_cells.csv`), with `rung2_ablation`'s noise formula;
    - ±2: `vexp2/summary/effects.csv`;
    - leak: `R5a_leak.csv`.
  - **Note:** H2's confirmatory number at ±1 is the 2 × 2 main effect, which averages over the dark-branch factor. The plain difference shown here is a different quantity, so the pooled ±1 values differ. Say so in the note.
  - **Optional rows:** s_k tracking (slope on u_k, r) from `R5c_exposure.csv` and `vexp2/summary/numbers.json`.
- **`ablations`** (rec). T3a in IEEE form. *Ablations of the Curve Model.*
- **`color_variants`** (rec). T3b's rows for E5 and E7. *Color Handling Variants Against `rung2id`.*
- **`hue`** (opt). T4d. *Hue Error on Bike's Saturated Pixels.* Fig. 17 shows the same numbers; keep one.
- **`rung3`** (core). *Rung 3 and 3b: Zone Targets × Curve Freedom.*
  - **(a) The 2 × 2:** pooled bm PSNR, mean ± sd over seeds, on LOM and ±1.
    - rows: targets (M6's zone targets, anchored);
    - columns: curves (tied, free);
    - cells: `rung2id` (zone, tied), `rung3` (zone, free), `rung3bt` (anchored, tied), `rung3b` (anchored, free).
  - **(b) The readings:** H4, H4b, `rung3b` − `rung2id`, R′ and the interaction (× four-arm noise), on both sets.
  - **Source:** `rung3b/summary/cells.csv` and `numbers.json`; T3b's Rung 3 rows.
  - **Check:** the pooled cells equal the summary's values to 1e-9.
  - **Note:** the verdicts (H4 hurts, H4b mixed, H4c explained) come from T2.
- **`overexp`** (rec). *Overexposure (E6): the H1 Checks on `over_exp`.*
  - **Rows:** four decision scenes, shrub, pooled.
  - **Columns:** `rung2` − `detach`: bm PSNR, SSIM, LPIPS (× noise).
  - **Note:** `detach` − official, pooled.
  - **Source:** `overexp/summary/effects.csv`.
  - **Check:** checks met equal T2's H1-over.

#### Batch TD: sections III, VIII and X

- **`related_reported`** (opt). *Reported LOM Low-Light Results of Prior Methods.*
  - **Columns:** Method | Approach | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓.
  - **Rows:** the 13 rows of [1]'s Table 6, mean column.
  - **Notes:**
    - "Values as reported in [1], Table 6; not rerun."
    - "A + 3DGS" enhances the training photos first; "3DGS + A" enhances the renders (as [1] defines it).
    - AME-NeRF's values are copied by [1] from its own paper.
  - **Caution:** these numbers and ours come from different code versions and seeds. Table `reproduction` is the like-for-like comparison.
- **`oracle`** (rec). T4a. *Oracle Error Budget (A3): Curve Classes Fitted to the Ground Truth.* The note says these are CPU fits of pseudo-targets to the training views' GT, not renders.
- **`enhancers`** (opt). T4b. *2D Enhancers as Targets Through the Shared Curve (A4, A4+).*
- **`e10`** (rec). T4c. *Enhancer Targets Trained Into 3DGS (E10).* The note gives the class: pre-registered exploratory, future-work pilot.

#### Batch TE: appendix tables (numbering continues)

| Key | Appendix | What | Source |
|---|---|---|---|
| `diffs_full` | A | all 14 differences, with code locations | `docs/repo_vs_paper.md` |
| `variants_flags` | A | variants with their exact flags | `run_rung0.VARIANTS` |
| `main_scenes` | B | per-scene results, one table per data set (LOM, ±1, ±2, `over_exp`), 20 rows each | `T1_scenes.csv` |
| `main_no_shrub` | B | T1 without shrub | `T1_no_shrub.csv` |
| `scorecard_full_a`, `_b` | C | all 42 readings, split in two: (a) results (ID, Class, Comparison, Metric, Effect, Noise, ×, Verdict); (b) provenance (ID, Claim, Logged prediction, Matched, Note, Pre-registered, Source). `longtable` | `T2.csv` |
| `t3t4_rest` | D | any T3 or T4 table dropped from the body, plus T3b in full | T3a–c, T4a–d |
| `dose_scenes` (opt) | D | E9 per scene: `rung2` − `detach` and `rung2id` − `detach` at ±1 and ±2, and I | `vexp2/summary/effects.csv` |
| `rung05_factorial` (opt) | D | Rung 0.5's factorial effects, all metrics | `summary_rung05/factorial_effects.csv` |
| `hyper_full` | F | every `Config` field our runs set: name, default, value per core variant where it differs, meaning (from `Config`'s comments) | `Config`, `cfg.json` |
| `environment` | F | OS, GPU, driver, CUDA, Python, PyTorch, gsplat, NumPy, Matplotlib | `environment/system.md`, `pip_freeze_windows.txt` |
| `release` | G | the 20 checkpoints: scene, variant, file, size (MB), sha256 (first 16 hex digits), seed-0 bm PSNR | `download_pretrained.CKPTS`, `docs/release_notes_v2.0.md` |
| `prereg` (opt) | H | per confirmatory reading: plan file and section, log entry date, first commit holding that section, first run's start | `T2.csv`, `docs/RESEARCH_LOG.md`, read-only `git log -S`, each root's `runs.csv` |

On `prereg`: `git log` is read-only, so rule 1 allows it. If any plan section's first commit is later than its first run, report that to Bart; do not hide or "fix" it.

### 7.5 `report/paper_reported.csv`

Transcribed by Claude on 2026-12-13 from the text of arXiv 2504.01503v2 (Table 1 on p. 6; Tables 6 and 7 on p. 14). **Bart checks every row against the PDF** and fills `checked` with his initials and the date. Until every row used by a table is checked, `table_captions.md` marks that table "paper values not yet checked".

```csv
table,page,condition,method,scene,psnr,ssim,lpips,checked
6,14,low,Luminance-GS,buu,18.09,0.877,0.193,
6,14,low,Luminance-GS,chair,19.82,0.835,0.367,
6,14,low,Luminance-GS,sofa,20.12,0.871,0.259,
6,14,low,Luminance-GS,bike,18.27,0.749,0.411,
6,14,low,Luminance-GS,shrub,15.40,0.666,0.241,
6,14,low,Luminance-GS,mean,18.34,0.799,0.294,
7,14,over,Luminance-GS,buu,19.67,0.811,0.311,
7,14,over,Luminance-GS,chair,22.63,0.856,0.207,
7,14,over,Luminance-GS,sofa,21.16,0.878,0.204,
7,14,over,Luminance-GS,bike,24.05,0.851,0.216,
7,14,over,Luminance-GS,shrub,16.04,0.780,0.173,
7,14,over,Luminance-GS,mean,20.71,0.835,0.222,
6,14,low,3DGS,mean,6.88,0.157,0.662,
6,14,low,3DGS + Z-DCE,mean,13.64,0.672,0.408,
6,14,low,Z-DCE + 3DGS,mean,13.45,0.702,0.349,
6,14,low,3DGS + SCI,mean,15.22,0.748,0.430,
6,14,low,SCI + 3DGS,mean,11.73,0.692,0.407,
6,14,low,3DGS + NeRCo,mean,17.21,0.712,0.421,
6,14,low,NeRCo + 3DGS,mean,17.59,0.727,0.345,
6,14,low,LLVE + 3DGS,mean,16.43,0.728,0.399,
6,14,low,SGZ + 3DGS,mean,14.14,0.706,0.353,
6,14,low,AME-NeRF*,mean,17.65,0.729,0.405,
6,14,low,Aleth-NeRF (0.45),mean,19.87,0.754,0.417,
6,14,low,Aleth-NeRF (0.4),mean,17.64,0.736,0.415,
```

Two built-in checks:

- For rows with per-scene values, the mean of the five scenes equals the "mean" row within 0.01 dB and 0.001. The Luminance-GS rows pass: low light 18.34, 0.7996 (reported 0.799) and 0.2942; overexposure 20.71, 0.8352 and 0.2222.
- The means equal [1]'s Table 1 where it lists the same method.

### 7.6 `table_captions.md`: what Bart gets

**Same layout as `captions.md`** (section 5), with three differences: the title goes above the table; the notes go below it; there is a priority line.

**Top of the file:**

- the Word and LaTeX instructions from section 7.2;
- the glossary;
- the Nomenclature list;
- a list of every table: number, key, section, priority, file.

**For each table:**

1. **Heading:** `TABLE N: key` · section · priority.
2. **Files.**
3. **Title** (paste above the table).
4. **Notes** (paste below the table).
5. **What the title and notes do,** in plain words (2–3 sentences).
6. **What to say about it in the text** (3–6 bullets): what it shows; what it means for the project; the result with effect, noise multiple, class and verdict; the caveats; a lead-in sentence that cites "Table N". If a figure shows the same numbers, say which to keep.
7. **Numbers used,** with their source file and key.
8. **Limits.**

**Worked example** (numbers from `T1.csv` as of 2026-12-13; the script fills them from the file):

> #### TABLE XII: `main` · Section VII-A · core
>
> **Files:** `body/12_main.tex`, `.html`, `.csv`, `.md`
>
> **Title:** Main Results on LOM and the Varying-Exposure Sets
>
> **Notes:** Mean ± sd over seeds 0–2 of the five-scene mean (step 0 confirms the definition). bm PSNR: PSNR after matching the render's mean brightness to the ground truth. ↑/↓: higher/lower is better. Curve params: official and `detach` 255,233 + 5 per training view; OneCurve-GS K + N + 1. Min/run: minutes per 10k-step run on one GPU (measured). ±1 and ±2: LOM's training views with gains of up to ±1 and ±2 stops. The official code was not run at ±2.
>
> **What the title and notes do:** The title names the data, so the reader knows the table covers more than LOM. The notes say what ± means and what bm PSNR is, so the table can be read without the text. They also explain the empty official row at ±2.
>
> **What to say about it in the text:**
> - **What it shows:** on LOM, `detach`, `rung2` and `rung2id` all beat the official code on bm PSNR (22.00 against 23.25, 23.23 and 23.67 dB), while raw PSNR stays close (18.26–18.49 dB).
> - **What it means:** about 255k curve parameters reduce to 55–76 with no loss on LOM, and each run takes 4.5–4.6 min instead of 12.6.
> - **Under varying exposure,** the shared curve holds (23.11 and 23.71 dB at ±1), while `detach` falls to 21.03 and the official code to 19.31. That is H2.
> - **Caveats:** `rung2` against `detach` on LOM is H1, which is not supported (bike); `rung2id` was chosen after seed 0 (post hoc, confirmed on seeds 3–5). On overexposure, `detach` and OneCurve-GS trail the official code (a limitation).
> - **Lead-in:** "Table XII summarizes every main model on the four data sets."
>
> **Numbers used:** `T1.csv`, rows by Data and Model.
>
> **Limits:** pooled over five scenes, so shrub, which never decides, is included. Appendix B has the version without shrub.

## 8. Steps and estimates

Figures and tables are made together, batch by batch, in Bart's writing order.

| Step | What | Estimate |
|---|---|---|
| 0 | Review against the code (read-only). **Figures:** every data source and loader; the trainer's losses and gradient flow for Fig. 9; what the oracle and enhfit summaries store; the Fig. 7 example strips; the vexp data folders. **Tables:** every source named in section 7.4; what T1's ± means; which `pl_fit` row matches Rung 2's knots; the official module counts against 255,233; which transforms file defines the test split; the T3b row filter; the IEEE conventions in section 7.2. Findings as a numbered list, with proposed merges or drops; Bart approves | 45–60 min |
| 1 | `report_style.py` and one pilot figure (`dose`) with its `captions.md` entry. `report_tables.py`'s core and one pilot table (`main`) in all formats, with its `table_captions.md` entry. **Bart looks at both** and fixes the look before anything else is made | 1.5 h |
| 2 | Batch A (results figures) and batch TA (results tables) | 4–5 h |
| 3 | Batch B and batch TB (method and design) | 3–4 h |
| 4 | Batch C and batch TC (section IV) | 2.5–3 h |
| 5 | Batch D and batch TD | 2 h |
| 6 | Batch E and batch TE (appendix) | 2–2.5 h |
| 7 | Finish `captions.md`, `table_captions.md`, `figures.tex` and `tables.tex`; build the contact sheet and, if `pdflatex` is on the PATH, `table_test.pdf`; run every check. **Open every PNG at print size and every table in `tables_word.html` and `table_test.pdf`, and fix overlaps, clipping, crowded labels and tables that run too wide**, then rerun | 1.5 h |
| 8 | Wrap-up: log entry ("M8 step 1"); `CLAUDE.md` (repository map, an M8 status line); a `.gitignore` proposal if the PNGs are large; the changed files and a proposed commit message. After Bart's review: add `final_figures/print` and `results/report_tables` to `protected.FINISHED`, rule 6 and the `ask` list | 30 min |

CPU only. No single run of either script should take more than a few minutes, except an `oracle` refit if step 0 finds one is needed (about 10 minutes). The `params` table builds the official networks on the CPU without training, which takes seconds.

## 9. Checks (the scripts run them; if one fails, they write no final file)

- **C1 Provenance:** every input file's sha256 goes into `manifest.json`. Every output path passes `protected.refuse_finished`. The protected folders' files are unchanged (sha256 before and after a full run).
- **C2 Numbers:** every plotted summary statistic (mean, sd, effect, noise) equals its table or summary value to 1e-9, as in `final_tables.py`.
- **C3 Captions:** every number in `captions.md` and `figures.tex` appears in its declared source, after the same rounding. Every verdict word and class matches `T2.csv`.
- **C4 Legibility:** each figure's saved size is at most its target width and 8 in tall. Every text object's font size is at least 7 pt at that size (`fig.findobj(matplotlib.text.Text)`). No `suptitle`.
- **C5 Fonts:** every PDF embeds its fonts (TrueType font streams present, no Type 3).
- **C6 Spelling:** no British spellings in any figure text, caption or talking point. Search for colour, grey, centre, normalis, initialis, behaviour, optimis, artefact, modelling.
- **C7 Determinism:** a second full run gives byte-identical PDFs.
- **C8 Palette:** every model is drawn through `report_style.model_style()`; the core four keep one color, marker and line in every figure. The palette passes the color-blindness and grayscale check (section 4.3).
- **C9 Numbering:** "Fig. N" references inside captions and talking points match `FIGURES`, and the files are numbered the same way.
- **C10 Look:** Claude Code has viewed every PNG at print size, and listed any it changed after looking.

**Table checks** (C1, C6 and C7 also apply to the tables):

- **C11 Table numbers:**
  - Every value in a new table equals its source to 1e-9 before rounding. The script keeps the float next to the printed string.
  - Every re-emitted T-table cell equals the protected CSV's cell, apart from the documented text changes (spelling map, unit headers, minus signs).
  - The protected CSVs' sha256 are unchanged by a run.
- **C12 Paper values:**
  - In `paper_reported.csv`, every row has a table and a page.
  - Where per-scene rows exist, their five-scene mean equals the "mean" row within 0.01 dB and 0.001.
  - Every row a table uses has a `checked` entry. Until then, that table is marked "paper values not yet checked" in `table_captions.md`, and the run prints a warning.
- **C13 Verdicts and counts:**
  - Every verdict word, class and logged prediction equals `T2.csv`.
  - The checks counted from per-scene effects (H1, H1b, H1-over) give the same verdicts as T2.
- **C14 Width:** every table fits 6.5 in at 8 pt.
  - With `pdflatex` on the PATH: compile `table_test.pdf` and fail on any overfull box.
  - Without it: estimate the width from each column's longest cell, with a 10% margin.
  - No `\resizebox`, and no font below `\footnotesize`.
- **C15 Table text:**
  - No British spelling (C6's list) in any cell, title or note.
  - True minus signs; the decimals per column from section 7.2; leading zeros.
  - Every table has a title and a note, and the note defines every abbreviation and symbol it uses (bm PSNR, sd, ↑/↓, ×, *, †).
- **C16 Numbering:**
  - Roman numerals follow `TABLES`.
  - Every "Table N" in `table_captions.md` and `captions.md` matches it.
  - Every table has a lead-in sentence that cites it.
- **C17 Names:** every code name in any table appears in Table `variants` and in the glossary.

## 10. Not in this plan

- New statistics. Tables reorganize values the summaries already hold. A table computes only simple aggregations (means over seeds, minima and maxima over views, counts) and paired effects with `rung2_ablation`'s own functions; each is checked against a summary where one exists.
- Training, GPU renders, or any new measurement. Every figure and table comes from files that already exist. The `params` table only counts the parameters of modules it builds on the CPU.
- Any change to protected outputs, to the old figure scripts or to `final_tables.py`.
- The move from Word to LaTeX (later).

## 11. Questions for Bart in step 0

1. Legends with code names (the default) or readable names?
2. 24 body figures is a lot for about 30 pages. Drop any? Candidates: `background` (2), `rung05_effects` (6, if a sentence suffices), `gaussians` (21).
3. Bike as the teaser scene, by V1's fixed rule: fine?
4. Track the PNGs in git, or only the PDFs, `captions.md` and `figures.tex`?
5. Tables: build all of them (the default; drop later), or only core and recommended?
6. Please check `report/paper_reported.csv` against the PDF (Table 1 on p. 6; Tables 6 and 7 on p. 14) and fill in `checked`.
7. Tables in Word: paste from `tables_word.html` (the default, no new package), or install `python-docx` for a real `.docx`? That changes the `luminancegs` env, so it needs Bart's OK.

## 12. Step 0 review (2026-12-13)

Done read-only by Claude Code on 2026-12-13 and approved by Bart the same day. Sections 1–11 above are left as drafted. **Where they disagree with this section, this section wins** (rule 8: it records what the code does).

### 12.1 Bart's answers to section 11

1. Legends use code names (`LEGEND_NAMES = "code"`), as the tables do.
2. All 24 body figures are made. Bart may drop some later; a rerun renumbers everything.
3. Bike is the teaser scene, by V1's fixed rule.
4. Track everything in git (PNG, PDF, `captions.md`, `figures.tex`). No `.gitignore` change; step 8 reports the folders' size.
5. Build every table: core, recommended, optional and appendix.
6. `paper_reported.csv`: checked by Claude against arXiv v2 (finding 26, D1).
7. Word tables come from `tables_word.html`. `python-docx` is not installed, and the env stays unchanged.

### 12.2 Confirmed as written

- **T1's ±:** the sd (ddof = 1) over the three per-seed five-scene means (`final_tables.per_seed`, `build_t1`).
- **Official curve parameters,** built on the CPU: global curve 255, bias network 143,743 (`CrossAttention`), shape network 111,235 (`CrossAttention_Curve`). That gives 255,233, plus 5 per training view (axis1 3 + axis2 2), which equals `rung2_analyze.OFFICIAL_CURVE_PARAMS`. OneCurve-GS has K + N + 1 (bike: 32 + 36 + 1 = 69).
- **Training loss** (`simple_trainer_ours.py:831`): `L_low + 0.5·L_enh + L_spa + 10·L_curve`, λ_ssim 0.2.
  - Rung 2's target is `hist_target`, the HE-CDF shifted by one bin.
  - The pseudo-target is computed under `no_grad` (`rung2.py:230`).
  - s_k starts at log2(m̄/m_k), with its mean held at 0 by `project_gauge` (`:952`).
  - Learning rates: F and γ 1e-2, s 1e-3.
  - The logged `grad_check` (2026-11-13): L_enh and L_low send nothing to θ, s or ρ.
- **T2:** 42 readings (16 confirmatory, 23 pre-registered exploratory, 3 post hoc); 15 of 22 logged predictions matched. `index.csv` sums to 675 runs.
- **Figs. 23 and 24:** `oracle/summary/numbers.json` (`bm`, `low_light_enhancers_bm`) and `enhfit/summary/numbers.json` (`bm`) hold every plotted value. Both figures are re-plotted from them; no refit.
- **Fig. 5:** `rung0_analyze`'s PCA (lines 384–396) is the method here. Baseline, seeds 0–2: PC1 99.27–99.77%, |r| 0.976–1.000; bins used 14.1–24.8%.
- **Varying sets:** u_k is stratified on [−u_max, u_max], with dataset seed 701 and a stream per scene from crc32(scene).
  - ±2's u_k is exactly 2× ±1's, view by view.
  - `build_vexp.save_preview` records the preview rule: sort by u, take six evenly spaced views, display gain ×4.
  - The JPEGs are quality 100, 4:4:4.
- **Azimuth spans:** `v1c/paths.json[scene]["P1"]["azimuth_span_deg"]`.
- **Table sources:** every source named in 7.4 exists.
- **Fonts:** Arial, Times New Roman and Consolas are installed; Helvetica is not. Matplotlib 3.9.4.

### 12.3 Corrections

1. **Fig. 9, the dark branch:** every core run (official, `detach`, `rung2`, `rung2id`) uses the shared dark branch on every set. Only the `*exp` variants scale it: `detachexp` by 2^{−s_measured} (fixed), `rung2exp` and `rung2idexp` by 2^{−s_k} (detached). The dashed box reads "dark-branch variants only".
2. **Fig. 9, the dual rasterizer:** the geometry is shared. The enhanced render uses the SH colors. The dark render uses a per-Gaussian affine color c·k + b (`adjust_k`, `adjust_b`; `repo_vs_paper.md` #1).
   - L_low trains geometry, SH, k and b.
   - L_enh and L_spa train geometry and SH.
   - Only 10·L_curve trains θ, s and ρ.
3. **Fig. 9, K:** K = 32 is the count of F's increments. There are 33 knot positions (quadratic spacing), with F(0) = 0 and F(1) = 1.
4. **`datasets`:**
   - The test split is `transforms_test.json` (`colmap.py:147`): 3, 5, 4, 4, 5, so 21 in all. `transforms_val.json` (1 frame per scene) is never read.
   - Training views: 22, 43, 29, 36, 30, so 160 in all.
   - The files are 500 × 375 px (W × H); the loader crops them to 374 × 499 (H × W).
5. **Fig. 7:** view 29 is bike's middle training view (index 18 of 36), picked by Rung 0's fixed rule of the first, middle and last view (`diagnostics.py:404`), not by eye. The caption says "training view". The strip is input | pseudo-target | enhanced render | GT.
6. **Fig. 19:**
   - The GT ratios exist only at 2 decimals (`rung2_ablation.GT_RATIO_M6`, from `M6_results.md` §2): import them and say so.
   - The preview ratios are in `rung3b/preview/numbers.json` (sha256 pinned by `PREVIEW_M6B_SHA256`). `rung3b/summary`'s `ratios` key holds R and R′ instead.
7. **Fig. 5:** `docs/proposal/scripts/make_figs.py` is not in the repo. Reuse `rung0_analyze`'s PCA, adding only the sign and the RMS scaling.
8. **Fig. 17, hue:** T4d gives official 21.5° on LOM, below `detach` (31.8°) and `rung2id` (33.6°). The metric is unreliable on desaturated renders (`experiment_protocol.md`; Rung 0.5 Q5). The caption says this and never implies that the official model has the worst hue error.
9. **Fig. 6 and Table `rung05_shares`, the curve share:** sofa's share is 129% (`Rung0.5_results.md` Q3). Write "85–129% where the gain is real (90% pooled)". `CLAUDE.md` and `Rung0.5_results.md` line 139 say "85–100%" (logged).
10. **`rung0_diag`, the fit column:** `pl_fit_monotone_per_scene.csv` has no `quadratic` row, only `uniform` and `used-range`. The column is dropped (D3).
11. **Monotone curves:** at step 10k, shrub has up to 11 decreasing steps (negative mass 0.020 = 5.1/255), and bike seed 2 has 1. Write "about 5/255".
12. **GPU-hours:** 94.7 h is the logged total, including two runs interrupted by sleep. `index.csv`'s per-experiment column leaves them out and sums to about 81.6 h (D2).
13. **Roadmap, the reproduction node:** the seed-42 reproduction (9 runs, `results/reproduction/`) is not in `index.csv`. Read it from that folder.
14. **README diagrams:** they type their numbers as strings. The print versions compute them.
15. **npz `cdf_target`:** it is the raw HE-CDF (`diagnostics.py:304`), not Rung 2's shifted target. Label it as such. Fig. 2 uses `hist_target(cdf)` where it means F's target.
16. **The `rcParams` trap:** the setter is `rung0_analyze` at import, reached through `final_tables`, `rung2_ablation`, `rung2_analyze`, `vexp_analyze`, `oracle_budget` and `enhancer_fit`. `render_3d` imports it only inside functions.
17. **Section 3:** `final_tables`' `SURF` is white; only `rung0_analyze`'s `SURFACE` is off-white.
18. **Glossary:** add `frozenbasis` and `detachcurve` (Rung 0.5). E10's arms are already in `EXPERIMENTS`.
19. **Spelling map:** it also covers "initialised", "Colour" and "artefact".
20. **`hypotheses`:** for 12 of the 16 confirmatory rows, T2's "Pre-registered" names a log entry. The check looks for that log heading or the plan section. Old H3's date comes from the log (2026-10-23).
21. **Section labels:** the I–XI plan exists only in the project chat. `docs/report_outline.md` still numbers 0–9. The I–XI map lives in `report_style.SECTIONS`; the outline's numbering is superseded.
22. **T3b split:** filter on `final_tables.T3`'s sources. `summary_e5` and `summary_e7` go to `color_variants`; `rung3/summary` and `rung3b/summary` go to `rung3`.
23. **Fig. 21:** use `render_3d.Run(d, device="cpu")`. The colors are the SH's DC term.
24. **Fig. 11:**
    - The manifests hold the realized errors (max 0.060 stops at ±1, bike; 0.102 at ±2, chair).
    - The check tolerances (0.1 and 0.15) are in the log.
    - The u labels go per row.
25. **No TeX on this PC:** `table_test.pdf` is skipped, and C14 uses the width estimate.
26. **`paper_reported.csv`:** the PDF is over the fetch limit, so it was checked against arXiv v2's HTML. All 24 rows match: Table 1 for the 12 means, and Tables 6 and 7 for the Luminance-GS rows. The page numbers are not confirmed.
27. **Math font:** set `mathtext.fontset = "custom"` with Arial.

### 12.4 Decisions (defaults Bart approved with the review)

- **D1:** `checked` reads "arXiv v2 HTML, Claude, 2026-12-13". The page numbers are confirmed from the PDF if possible; otherwise Bart confirms them. Until then C12 warns but does not fail.
- **D2:** captions read "675 training runs, about 81.6 GPU-hours (94.7 h as logged, including two sleep-interrupted runs)". Both numbers are computed.
- **D3:** `rung0_diag` drops the monotone-fit column.
- **D4:** the I–XI section map lives in `report_style.py`.
