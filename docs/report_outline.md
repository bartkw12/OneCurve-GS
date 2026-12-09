# Final report outline: OneCurve-GS (ECE 701)

Written 2026-12-09 (M7 step 9). Each section below lists what it argues, the numbers it cites, and where they come from: the results doc, the table in `results/final_tables/` and the figure number in `results/final_figures/report_figures.md`. Every number here is copied from those protected files. Check a number against its source before it goes into the report, and never type one from memory.

- **Due:** a PDF on Fri 18 Dec 2026. The format is flexible, but the report should be as detailed as possible.
- **Workflow:** draft in Word until Wed 16 Dec, typeset in LaTeX on Thu 17 Dec, submit on Fri 18 Dec.
- **Tables:** paste `results/final_tables/*.html` into Word (open the file in a browser, then copy). In LaTeX, `\input` the matching `.tex` file (it needs `booktabs`).
- **Figures:** the local copies are in `results/final_figures/report/` (run `python report_figures.py` from `Luminance-GS/examples/`). F19–F21 also come as PDF.
- **Length:** about 25–35 pages plus appendices. The section budgets below add up to about 30.

## Ground rules for the text

- **Name:** the method is OneCurve-GS. "Luminance-GS" means the upstream method, its code, and the "official" baseline.
- **Pre-registered verdicts stand as logged.** H1 is **not supported** (bike fails one check). H1b is reported beside H1, never instead of it.
- **Three labels:** confirmatory, pre-registered exploratory, post hoc (T2's "Class" column). Say which one applies whenever a result is quoted.
- **Effects:** paired by seed (0–2) and reported with ×noise; "real" means beyond 2× noise. Give raw and brightness-matched (bm) PSNR side by side wherever PSNR appears.
- **Interpretations:** mark them as such ("we infer"). Measured numbers stay plain.
- **Variant names:** in tables, keep the code names (`detach`, `rung2`, `rung2id`, …) and define each one once in section 4 or 5.

---

## 0. Front matter (1 page)

- **Title (proposal):** "OneCurve-GS: one shared tone curve and a per-view exposure for low-light 3D Gaussian Splatting."
- **Author block:** author, MEng Computer Engineering, McMaster University. ECE 701, supervised by Prof. Chen, with Wei as PhD mentor (names and titles as Bart wants them).
- **Code statement:** the code, every run's summary, the research log and the seed-0 checkpoints are public, with the repository link. The experiments are frozen at tag `v2.0`. The report's final commit gets tag `v3.0`.

## Abstract (about 200 words)

- **Problem:** Luminance-GS (CVPR 2025) turns low-light photos into a normally lit 3DGS scene with no normal-light supervision. It does this through per-view tone curves made by two networks, about 255k curve parameters.
- **Question:** does that machinery reduce to one shared monotone curve plus one exposure per view, L_k(x) = F(min(1, 2^{s_k} x))?
- **Findings:**
  - On LOM, the reduced model is level with the detached official curves on pooled bm PSNR (23.23 against 23.25 dB) with 55–76 parameters instead of 255k. The pre-registered H1 rule still fails on one scene, bike.
  - When exposure varies across views, the reduced model wins: +2.11 dB, 5.3× noise. The margin grows with the spread, to +4.07 dB at ±2 stops.
  - Local zone curves (Rung 3) lose 3.5 dB, and a pre-registered 2×2 traces the loss to the zone targets.
  - An oracle budget shows that the remaining error is in the unsupervised target, not in the curve model.
- **Protocol:** every reading was pre-registered (42 in all, on 675 runs).
- **Sources:** T1, T2, `Rung2_results.md`, `E9_results.md`, `M6b_results.md`.

## 1. Introduction (2–3 pages)

- **Motivation:** low-light multi-view capture; why 2D enhancement per view breaks 3D consistency; how Luminance-GS solves it with per-view curves.
- **The gap:** the per-view curve machinery is large and opaque, and it was never tested on photos whose exposure varies across views. Rung 0's diagnostics (section 4) show that the learned curves are already monotone, and that they vary across views by about one number that follows brightness.
- **The research question and hypotheses:** H1 (LOM, match), H2 (varying exposure, win), H3 (attached exposures), H4 (local curves). The decision rules were fixed before the runs.
- **Contributions** (each one line, with its section):
  1. a 3-orders-of-magnitude smaller curve model, interpretable and monotone by construction (section 5);
  2. a varying-exposure version of LOM with known gains, and a dose-response test (sections 6, 7.3);
  3. a pre-registered evaluation: 42 readings on 675 runs (94.66 GPU-hours), with a scorecard of predictions against outcomes (section 7.8);
  4. a negative result with its cause identified (Rung 3, section 7.6) and an error budget that points to the target, not the model (section 8);
  5. an audit of the official code: 14 paper–code differences, one of which confounded the detach gain (section 4).
- **Sources:** `CLAUDE.md` (goal list), `Rung0_results.md`, `M2_rung2_plan.md` 6.5, T2, the index table.

## 2. Background and related work (3–4 pages)

- **3DGS and its renderer:** Kerbl et al. 2023; gsplat.
- **NeRF/3DGS in the dark or under varying light:**
  - Aleth-NeRF / LOM (the dataset);
  - Luminance-GS and Luminance-GS++;
  - Gaussian in the Dark, LITA-GS, LL-Gaussian;
  - RAW-based work (RawNeRF, LE3D);
  - per-image appearance codes (NeRF-W).
- **2D low-light enhancement:** histogram equalisation; Zero-DCE (learned curves); SCI, MBLLEN, RetinexNet, IAT and LLVE, the six LOM ships.
- **Camera response and exposure:** Debevec & Malik; Grossberg & Nayar. The reduced model is the classic response-curve-plus-exposure form, applied as the pseudo-target generator.
- **Pre-registration in ML experiments:** a short paragraph on why it was used here.
- **Sources:** upstream README (`docs/upstream_README.md` after step 7a), `report/references.bib`.

## 3. The upstream method and its code (3 pages)

- **The Luminance-GS pipeline:** dual rasterisation (enhanced and dark colours), the per-view curve (a global 255-value curve plus a bias network), the shape network and prior, the colour basis, and the losses L_low, 0.5·L_enh, L_spa, 10·L_hist.
- **Paper against code:** `docs/repo_vs_paper.md`, 14 differences. The text discusses those that shaped the work:
  - **#13:** the pseudo-target is not detached, so L_enh also trains the curve and the colour basis;
  - **#5 and #7:** no monotonicity constraint; the gamma prior's 1e-3 clamp lifts black;
  - **#14:** the seed is hard-coded, so we added `--seed`, ran seeds 0–2, and reported effects in units of seed noise;
  - **#1, #8, #12:** colour roles reversed, the CDF weight, the regression weight.
  - The full table goes in Appendix F.
- **Reproduction:** official code, seed 42, 3 runs on buu, chair and sofa; mean 20.73 / 0.8851 / 0.2565 (PSNR / SSIM / LPIPS). On buu the reproduction is above the paper's 18.09 dB. GPU nondeterminism alone moves runs by up to about 1 dB. Source: `results/reproduction/average_results.md`.
- **Rung 0 (diagnostics of the official curve):** the curves are already monotone, and they vary across views by about one number. That number follows brightness rather than compensating it. *F01.* Source: `Rung0_results.md`.
- **Rung 0.5 (2×2, colour basis × curve detach):** detaching the curve explains 85–100% of the detach gain where that gain is real (pooled bm: 90%). Freezing the colour basis explains only 10–42% (old H3 not supported). *F02.* Sources: `Rung0.5_results.md`, `Rung0.5_interpretation.md`, T2 "old H3".

## 4. Method: OneCurve-GS (3–4 pages)

- **Model:** L_k(x) = F(min(1, 2^{s_k} x)).
  - **F:** monotone by construction. K = 32 knots, quadratic spacing (dense near black), F(0) = 0, identity or HE-CDF (`cdf`) initialisation.
  - **s_k:** one exposure per view, initialised from the measured mean brightness, with mean 0.
  - **Prior:** one global γ shape prior replaces the shape network.
  - **Parameters:** K + N + 1 = 55–76.
- **Pseudo-target:** applied per channel, with no colour basis. The curve and the exposures are detached from the image loss by default. The curve loss has the same form as L_hist, aimed at a one-bin-shifted HE-CDF.
- **Exposure-aware dark branch** (varying-exposure set only): view k's dark render × 2^{−s_k}, with a stop-gradient.
- **Variants used in the results:**
  - `detach` (official curves, pseudo-target detached; the reference);
  - `rung2` (cdf init, the pre-registered default);
  - `rung2id` (identity init);
  - `rung2att` (s_k attached);
  - `rung2idlum`, `rung2idmix` (colour modes);
  - `rung3`, `rung3b`, `rung3bt` (zone curves).
- **The method figure:** step 7a's diagram, shared with the README. Bart's explainers in `docs/explainers/` are background only.
- **Sources:** `M2_rung2_plan.md`, `docs/curve_estimation.md`, `examples/rung2.py`, `Rung2_results.md` (design section).

## 5. Experimental protocol (2–3 pages)

- **Data:**
  - LOM, 5 scenes: buu, chair, sofa and bike decide; shrub is reported but never decides. Training views 22–43 per scene, test views 3–5, at 374 × 499.
  - The varying-exposure sets, ±1 and ±2 stops. Known per-view gains 2^{u_k} are applied to the training photos (`build_vexp.py`); the test GT is unchanged.
  - LOM's overexposure split.
  - Sources: `docs/experiment_protocol.md` ("Data"), `M1_vexp_results.md`, `E9_results.md`.
- **Training:** the official schedule, 10k steps, seeds 0–2. Every run is re-scored against a shared reference depth (LOM `<scene>_baseline_seed0`).
- **Metrics:**
  - raw PSNR, bm PSNR (the render scaled to the GT's mean), SSIM, LPIPS;
  - hue error on saturated pixels;
  - the pseudo-target leak, and s_k recovery.
  - Source: `docs/experiment_protocol.md` ("Metrics").
- **Statistics:** pairs by seed; noise = √(mean of the two arms' seed variances); "real" beyond 2×; pooled = the five-scene mean per seed, checked without shrub.
- **Pre-registration:** readings logged and committed before any code or run. Analysis scripts with built-in checks and self-tests. Protected outputs. An append-only research log.
- **Compute:** 675 runs, 94.66 GPU-hours, one RTX 3080 Ti; the environment is in `environment/`. *Index table.*

## 6. Results (12–14 pages)

### 6.1 Main results (1 page)
- *T1* (pooled; `T1_no_shrub` and `T1_scenes` go in the appendix).
- **One-paragraph summary:**
  - On LOM: official 22.00, `detach` 23.25, `rung2` 23.23, `rung2id` 23.67 dB pooled bm PSNR.
  - At ±1: 19.31, 21.03, 23.11, 23.71. At ±2 (no official runs): 18.52, 22.59, 23.28.
  - Curve parameters: about 255k against 55–76.
- *F21.*

### 6.2 H1 on LOM, H1b and the budget check (2 pages)
- **H1, confirmatory: not supported.** `rung2` − `detach`: pooled bm −0.02 (−0.3×); buu, chair and sofa meet the rule; bike fails on bm PSNR (−0.15 dB, −3.8×). 11 of 12 checks. *F03.* Source: `Rung2_results.md`.
- **The identity init, post hoc on seeds 0–2:** +0.435 dB over `rung2` (6.2×).
- **H1b, confirmatory on fresh seeds 3–5: supported**, 12 of 12 (+0.37, 3.7×). *F04.* Source: `M5_results.md`.
- **E8 R1: closes, as predicted.** At 50k steps, Δ50 = −0.064 (−0.7×) against Δ10 = +0.540. So H1b's advantage is early stopping of F at the paper's 10k budget (A1's replay agrees). T3c. Source: `E8_results.md`.
- **The one diverged `detach` run at 50k (R2-PH, post hoc):** report it as an observation, not a rate.

### 6.3 H2: varying exposure (3 pages)
- **H2, confirmatory: supported.** Curve-model main effect +2.11 dB (+5.3×). *F05.* Source: `Rung2_results.md`.
- **Mechanism:** the pooled paired leak is 0.012 for Rung 2 against 0.512 for `detach`. *F06.*
- **H2b(a): confirmed** (identity init +0.61, 5.1×). **H2b(b): supported** (+2.72, 6.8×). Source: `M5_results.md`.
- **E9, dose-response: grows, as predicted.** I = +1.98 dB (+3.0×). H2 replicates at ±2: +4.07 dB (+10.1×). *F07.*
  - On raw PSNR, I = +1.42 (1.7×), not real. Say so.
- **s_k recovery:** slope −1.00 to −1.01. *F08.* Source: `E9_results.md`.
- **The learned curves:** *F09.*
- **Limits:**
  - the gains are synthetic (8-bit, JPEG round trip, one draw);
  - the darkest ±2 views are near black;
  - only the shared dark branch was run at ±2.

### 6.4 H3: attaching the exposures (0.5 page)
- **H3, restated before any run: no effect.** LOM +0.08 (1.5×), ±1 −0.01. T3a. Source: `M5_results.md`.
- **No shape prior (E4):** −6.47 dB pooled, reported only. T3a.

### 6.5 Colour (1.5 pages)
- **E5, luminance:**
  - **fixes at a cost:** bike's ±1 hue −17.67° (−4.4×), but buu −2.24 dB on LOM;
  - **not adopted:** pooled SSIM −0.0131 (−6.7×).
- **E7, the ½ blend: mixed.** +0.65 dB on LOM (7.9×) and bike's hue fixed, but pooled SSIM worse, from shrub.
- **Bike's hue across models:** `rung2id` 33.6°, `detach` 31.8°, official 21.5°, `rung2idlum` 9.6°, `rung2idmix` 16.9°, `rung3` 23.4°, `enhfit` 8.1°. *F20*, T4d.
- **Sources:** `E5_results.md`, `E7_results.md`, T3b.

### 6.6 Rung 3: a negative result with a cause (2 pages)
- **H4: hurts.** −3.45 dB on LOM (−45.1×), −3.64 dB at ±1. Source: `M6_results.md`.
- **M6b's 2×2:**
  - **H4c: explained, as predicted.** Interaction +3.81 dB (31.7×); R′ 1.10 on LOM and 1.00 at ±1.
  - **H4b: mixed.** +0.35 (3.8×), with a harm at varying-set sofa.
  - `rung3b` against `rung2id`: level on LOM, −0.29 dB at ±1.
- **Reading:** the zone targets flatten the lit/shadow contrast; locality itself is not the loss. *F10, F11*, T3b. Source: `M6b_results.md`.
- **A2:** the "hurts" is not a 10k-budget artefact.

### 6.7 Overexposure: a limitation (0.5 page)
- **H1-over: not supported.** −1.26 dB (−17.6×), 3 of 12 checks.
- `detach` itself trails the official code there (−0.94 dB, 9.7×), so it is a weaker bar.
- Sources: `M5_results.md`, T1.

### 6.8 Scorecard (1 page)
- *T2* (the compact version in the body; the full table in Appendix B) and *F19*.
- **Predictions:** 15 of 22 logged predictions matched.
  - The misses: A3's two colour predictions (P4, P5) and all five E10 guesses.
  - Present the misses plainly.

### 6.9 Qualitative results (1–2 pages)
- *F12* (bike), *F14 or F15* ("it is 3D"), and *F13, F16* in the appendix.
- Caption limits: `report_figures.md` (one seed, first test view, display aids).

## 7. Where the remaining error is, and future work (3 pages)

- **A3, oracle budget (deterministic):**
  - **P1 holds:** one curve + exposure is within 0.21 dB of a free curve per view, even with perfect targets.
  - **P2 holds:** two zones could gain at most +0.30 dB pooled.
  - **P3 holds:** the target costs 1.28–3.09 dB, far more.
  - **P4 and P5 fail:** colour.
  - *F17*, T4a.
- **A4 and E10 (post hoc pilot; decides nothing):**
  - The Zero-DCE target, fitted through the shared curve and trained into 3DGS: +1.02 dB (13.4×), mixed (SSIM, bike).
  - The control shows that the gain is the target's content.
  - Bike's hue: 8.1°.
  - *F18*, T4b, T4c. Source: `E10_results.md`.
- **A4+ step 1:** LOM's other enhancers are worse targets than Zero-DCE (−2.9 to −4.9 dB). Publication year does not predict quality.
  - Post hoc: where an enhancer is inconsistent across views, one shared curve beats per-view curves against the GT.
  - Source: log, 2026-12-07.
- **Next steps:**
  - a modern enhancer as the target on the varying-exposure set (A4+ steps 2–6, deferred);
  - colour handling (per-channel or white balance);
  - overexposure;
  - attaching F;
  - more seeds and scenes.

## 8. Limitations (1 page)

- **Scenes:** LOM's small, forward-facing scenes (37–59° of arc).
- **Seeds:** three, so 2× noise is a coarse bar; bike's bar is very tight.
- **Exposure variation:** synthetic.
- **Overexposure:** not solved.
- **Bike's hue:** not solved in the default colour mode.
- **Noise:** GPU nondeterminism of about 1 dB per run.
- **Budget:** the paper's 10k steps, which E8 shows matter for the init.
- **Selection:** the identity variant was chosen after seed 0, which is why H1b exists.

## 9. Conclusion (0.5 page)

## Statement on the use of AI tools (0.5 page; must match the README's section and ECE 701's policy: Bart confirms with Prof. Chen)

- **Draft, to be checked against the course policy:**
  - "I used AI assistants as research tools. Claude Code (Anthropic) worked in my repository. It audited the upstream code against the paper (the 14 differences in section 3) and implemented each change behind a command-line flag whose default reproduces the official code. It wrote the analysis scripts and their built-in checks, and drafted plans, logs and documentation from the run outputs. Claude (the chat app) helped draft some milestone plans and made the project logo. An early idea, a compact monotone curve, came from a conversation with ChatGPT (log, 17 Oct). I set the research direction and the hypotheses. I made every decision and approved each plan and pre-registration before any code or run. I launched every batch, made every commit, and interpreted the results. Every number in this report comes from files the code wrote, and those files are checked against each other by scripts. AI did not write this report's analysis or conclusions." (Edit the last sentence to match how the report is actually written.)
- **Source for the details:** `docs/ai_assisted_workflow.md` (step 7a).

## References

- `report/references.bib`. Its entries were written from memory and must be checked in Zotero before use (see the header comment in that file).

## Appendices

- **A:** `T1_no_shrub` and `T1_scenes` (per-scene results).
- **B:** T2 in full (all columns).
- **C:** T3a–c (ablations) and T4a–d.
- **D:** the A-list figures (per-scene dose response, V1a stills of every test view).
- **E:** the environment (`environment/system.md`) and how to reproduce (the README's commands, tag `v2.0`).
- **F:** `docs/repo_vs_paper.md`, the 14 differences in full.
- **G:** the index of experiments (runs, GPU-hours, results doc).

## Writing schedule (from `M7_plan.md` 7.5)

| Day | Writing | Alongside |
|---|---|---|
| Thu 10 Dec | Sections 3–5 (method and protocol: stable, no new numbers) | Steps 6 and 7b |
| Fri 11 Dec | Section 6.1–6.4 | Steps 7a and 8 |
| Sat 12 – Sun 13 Dec | Sections 6.5–6.9, 7 | |
| Mon 14 Dec | Sections 8, 1, 2, abstract; send the draft to Wei if he wants to read it | |
| Tue 15 – Wed 16 Dec | Revise; appendices | |
| Thu 17 Dec | LaTeX: `\input` the `.tex` tables, PDF figures; proofread | |
| Fri 18 Dec | Submit; tag `v3.0`; a Release with the PDF | |
