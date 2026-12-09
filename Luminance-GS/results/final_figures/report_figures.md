# Report figures: the proposed set (M7 step 5)

Written by `Luminance-GS/examples/report_figures.py`. Copies only: no figure is re-rendered or changed. Bart picks the final set.

- **Local copies:** `results/final_figures/report/` holds numbered copies for Word, with `contact_sheet.png` for browsing. The folder is git-ignored, because each source below is tracked where it was made. Regenerate it from `Luminance-GS/examples/` with `python report_figures.py` (add `--appendix` for the A-list).
- **Checked:** every copy's sha256 equals its source's (sha256 below, first 16 hex digits).
- **Captions:** each figure's limits come from its results doc and, for V1, from `V1_figures.md` ("What the figures cannot show").
- **PDF:** the step 4 figures (F19–F21) also come as PDF, for LaTeX. The analysis figures exist as PNG only.

## Motivation: the official curve (Rung 0, 0.5)

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F01** | [q1_curve_shapes.png](../rung0/summary/figures/q1_curve_shapes.png)<br>`rung0/summary/figures`<br>sha256 `b23ee2b3cc6a5ec8` | The official method's learned curves at step 10k, per scene: the per-view curves, the global curve, the HE-CDF target and the pseudo curve (view means), and the identity. The shaded bins are the input levels that pixels use. The per-view curves sit close together, near the HE-CDF target. | One seed (0). The official model (baseline) only. | [Rung0_results.md](../../Implementation_guides/Rung0_results.md) |
| **F02** | [factorial_effects.png](../rung0/summary_rung05/figures/factorial_effects.png)<br>`rung0/summary_rung05/figures`<br>sha256 `0e832ead488a0137` | Rung 0.5's 2×2, colour basis frozen × curve detached: the factorial effects on bm PSNR, LPIPS, hue error and saturation ratio, per scene and pooled. The bar is the mean over seeds, the whisker the sd, and the grey band ±2× seed noise. Detaching the curve, not the colour basis, carries the detach gain (old H3 not supported). | Three seeds; an effect counts only beyond the grey band. | [Rung0.5_results.md](../../Implementation_guides/Rung0.5_results.md) |

## H1: LOM

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F03** | [fig1_H1_lom.png](../rung2/summary/figures/fig1_H1_lom.png)<br>`rung2/summary/figures`<br>sha256 `2b36f72bc6f85f26` | H1 as pre-registered: validation bm PSNR and LPIPS per run for official, detach and rung2 (cdf init) on LOM. Dots are seeds 0–2 and the bar is the mean. Bike's bm PSNR is the one check that fails. | The H1 rule is per scene (buu, chair, sofa, bike); shrub is shown but does not decide. | [Rung2_results.md](../../Implementation_guides/Rung2_results.md) |
| **F04** | [fig1_H1_lom.png](../rung2/summary_rung2id/figures/fig1_H1_lom.png)<br>`rung2/summary_rung2id/figures`<br>sha256 `44ffcaba7be7d570` | The same with rung2id (F initialised at the identity), which meets all 12 checks on seeds 0–2. H1b re-tested it on fresh seeds 3–5 (supported, 12/12). | The identity variant was chosen after seeing seed-0 results; seeds 0–2 here are exploratory, and H1b's seeds 3–5 are the pre-registered test. | [M5_results.md](../../Implementation_guides/M5_results.md) |

## H2: varying exposure

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F05** | [fig2_2x2_interaction.png](../rung2/summary/figures/fig2_2x2_interaction.png)<br>`rung2/summary/figures`<br>sha256 `24c685733c2b7825` | M3's 2×2 on the ±1 set: curve model (colour: detach, rung2) × dark branch (x: shared, exposure-aware), per scene and pooled. Dots are seeds; lines join the cell means. The curve model's main effect is H2 (+2.11 dB pooled, +5.3×). | The ±1 set is LOM with known per-view gains applied to the training photos (M1); the test views are unchanged. | [Rung2_results.md](../../Implementation_guides/Rung2_results.md) |
| **F06** | [fig3_leak.png](../rung2/summary/figures/fig3_leak.png)<br>`rung2/summary/figures`<br>sha256 `02af1f6f5cbac0cd` | Pseudo-target leak, seed 0: the change in a view's log2 mean pseudo-target brightness against its applied gain u_k. Slope 1 passes the gain through and slope 0 compensates it. Rung 2 is flat (pooled paired leak 0.012); official and detach pass about half (0.512). | One seed (0). The pooled numbers are over seeds 0–2 (Rung2_results.md). | [Rung2_results.md](../../Implementation_guides/Rung2_results.md) |
| **F07** | [dose_response_pooled.png](../vexp2/summary/figures/dose_response_pooled.png)<br>`vexp2/summary/figures`<br>sha256 `59b4cf27595888f9` | E9's dose-response: pooled bm PSNR against the exposure spread (LOM, ±1, ±2 stops) for detach, rung2 and rung2id (left), and the paired advantage over detach with ±2× noise bars (right). The advantage grows with the spread (I = +1.98 dB, +3.0×). | Pooled over five scenes; ±2 has no official runs. | [E9_results.md](../../Implementation_guides/E9_results.md) |
| **F08** | [s_recovery_seed0.png](../vexp2/summary/figures/s_recovery_seed0.png)<br>`vexp2/summary/figures`<br>sha256 `98053c1502e46cde` | The learned exposures s_k (centred, against LOM's) against the applied gains u_k, per scene, on the ±1 and ±2 sets, for rung2 and rung2id. The ideal is −u_k (slope −1); the pooled slopes are −1.00 to −1.01. | One seed (0). | [E9_results.md](../../Implementation_guides/E9_results.md) |

## The learned model

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F09** | [fig6_curves.png](../rung2/summary_rung2id/figures/fig6_curves.png)<br>`rung2/summary_rung2id/figures`<br>sha256 `d90da8be7b280d56` | Sofa, seed 0: the views' HE-CDF targets (grey), detach's per-view curves, rung2id's composed curves F(min(1, 2^{s_k} x)) and its one shared F (black), on LOM and the ±1 set. | One seed (0). One scene (sofa). | [M5_results.md](../../Implementation_guides/M5_results.md) |

## Rung 3: a negative result

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F10** | [two_by_two_bm_psnr.png](../rung3b/summary/figures/two_by_two_bm_psnr.png)<br>`rung3b/summary/figures`<br>sha256 `d32b872876f5e705` | M6b's decomposition per scene, in bm PSNR with ±2× noise bars, on LOM and the ±1 set: L_z = rung3 − rung2id (M6's loss), L_a = rung3b − rung3bt (H4b: the two curves free against tied, both with anchored targets) and A = rung3bt − rung2id. L_z is large and negative, L_a is small: the loss comes from the zone targets, not from locality (H4c explained). | Three seeds; the interaction's noise is the four-arm noise. | [M6b_results.md](../../Implementation_guides/M6b_results.md) |
| **F11** | [lit_shadow_ratio_m6b.png](../rung3b/summary/figures/lit_shadow_ratio_m6b.png)<br>`rung3b/summary/figures`<br>sha256 `9f0a6d84c2581f01` | Pseudo-target contrast from the photo-only previews (LOM): the lit/shadow brightness ratio of the photo, the GT (computed post hoc in M6), rung2id, rung3, rung3bt and rung3b. M6's zone targets flatten the ratio below the GT's; the anchored targets keep rung2id's. | The previews use the photos only; the GT ratio is post hoc and decides nothing. | [M6b_results.md](../../Implementation_guides/M6b_results.md) |

## Qualitative

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F12** | [main_bike_val0000.png](../final_figures/v1a/main_bike_val0000.png)<br>`final_figures/v1a`<br>sha256 `7edbb529c02a2dc4` | Bike, first test view: input \| official \| detach \| rung2 \| rung2id \| GT. Row 1 as rendered, row 2 brightness-matched, each panel with that view's raw and bm PSNR. Bike is E5's hue scene. | Seed 0 and the first test view only (every test view is in the appendix). Row 2 is brightness-matched with the bm PSNR definition: a display aid, not a correction of the model. | [V1_figures.md](../../Implementation_guides/V1_figures.md) |
| **F13** | [main_buu_val0000.png](../final_figures/v1a/main_buu_val0000.png)<br>`final_figures/v1a`<br>sha256 `652d343ca23862bf` | Buu, first test view, the same layout. Buu is E5's cost scene: the luminance variant loses bm PSNR there. | Seed 0 and the first test view only (every test view is in the appendix). Row 2 is brightness-matched with the bm PSNR definition: a display aid, not a correction of the model. | [V1_figures.md](../../Implementation_guides/V1_figures.md) |
| **F14** | [gaussians_all_scenes.png](../final_figures/v1c/gaussians_all_scenes.png)<br>`final_figures/v1c`<br>sha256 `eebf4cba658d2840` | "Is it really 3D?": rung2id's Gaussian centres (opacity above 0.5) with the training and test cameras, oblique view, all five scenes. | Centres only, not the Gaussians' extent or view-dependent colour; opacity above 0.5; cropped to the 1st–99th percentile box; black points fade on the dark panel. | [V1_figures.md](../../Implementation_guides/V1_figures.md) |
| **F15** | [bike_rung2id_P1_keyframes.png](../final_figures/v1c/bike_rung2id_P1_keyframes.png)<br>`final_figures/v1c`<br>sha256 `7bee5d1c548eddb5` | Bike rung2id along P1 (through the captured views): four keyframes of the dark render × gain, the enhanced render and the depth. | No GT on a novel path: the frames show consistency across views, not accuracy. The dark × gain panel is a display aid (one gain per scene, from rung2id). | [V1_figures.md](../../Implementation_guides/V1_figures.md) |
| **F16** | [bike_compare_P1_keyframes.png](../final_figures/v1c/bike_compare_P1_keyframes.png)<br>`final_figures/v1c`<br>sha256 `aceacd1ccda66ec4` | Bike along P1: three keyframes of the four main models' enhanced renders (official, detach, rung2, rung2id), aligned frame by frame. | No GT on a novel path: the frames show consistency across views, not accuracy. The dark × gain panel is a display aid (one gain per scene, from rung2id). One seed (0). | [V1_figures.md](../../Implementation_guides/V1_figures.md) |

## Future work

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F17** | [oracle_budget_bm_psnr.png](../oracle/summary/figures/oracle_budget_bm_psnr.png)<br>`oracle/summary/figures`<br>sha256 `71690073fbc997be` | A3's oracle error budget: curve-model classes fitted to the GT (O-R2, O-view, O-R3, O-RGB, O-lum) against the actual method's pseudo-targets (top), and LOM's 2D enhancers scored the same way (bottom). The target, not the curve class, holds most of the remaining error. | Oracle fits use the GT, so they are bounds, not methods; deterministic, no seed noise. | A3: results/oracle/summary/tables.md and the log, "A3 results" |
| **F18** | [enhfit_bm_psnr.png](../enhfit/summary/figures/enhfit_bm_psnr.png)<br>`enhfit/summary/figures`<br>sha256 `19434533a3a95444` | A4: the Zero-DCE output, anchored to rung2id's brightness, as a target through each curve-model class (top), and the shared-curve fit to each anchored enhancer (bottom). | Pseudo-target scores, not 3D renders (E10 trains them into 3DGS); the anchor uses no GT; deterministic. | E10_results.md (A4 in brief) |

## Summary figures (M7 step 4)

| No. | Source | What it shows | The caption must say | Discussed in |
|---|---|---|---|---|
| **F19** | [F_score.png](../final_tables/figures/F_score.png)<br>`final_tables/figures`<br>sha256 `40c86883c4d2e9e4` | Every reading with a seed-noise test as effect ÷ noise (symmetric log axis), by class, with the ±2× band and each verdict. | H1's dot is bike's check. E10 R0 and R2 read "hurts" from per-scene harm signals while their pooled dot is within the band. For hue error, negative is better. | results/final_tables/tables.md (T2) |
| **F20** | [F_hue.png](../final_tables/figures/F_hue.png)<br>`final_tables/figures`<br>sha256 `2b2bd3e6989f8902` | Bike's hue error per model, LOM and ±1, mean ± sd over seeds 0–2. | Bike only (the scene with the hue flip); saturated pixels only. | results/final_tables/tables.md (T4d) |
| **F21** | [F_params.png](../final_tables/figures/F_params.png)<br>`final_tables/figures`<br>sha256 `628eab9034176c1a` | Pooled bm PSNR against curve parameters for the four core models, LOM next to ±1: the Rung 2 models hold across exposure with 55–76 parameters; official and detach (about 255k) drop. | Models with the same parameter count are drawn side by side; the printed counts are exact. | results/final_tables/tables.md (T1) |

## Appendix (listed; copied only with `--appendix`)

| No. | Source | sha256 |
|---|---|---|
| A01 | [vexp2/summary/figures/dose_response_per_scene.png](../vexp2/summary/figures/dose_response_per_scene.png) | `1f0fd194e6c6d2fc` |
| A02 | [final_figures/v1a/main_chair_val0000.png](../final_figures/v1a/main_chair_val0000.png) | `99b819c5310ad4a4` |
| A03 | [final_figures/v1a/main_sofa_val0000.png](../final_figures/v1a/main_sofa_val0000.png) | `3fbbb7b941ad3737` |
| A04 | [final_figures/v1a/main_shrub_val0000.png](../final_figures/v1a/main_shrub_val0000.png) | `7d74af06d378f69d` |
| A05 | [final_figures/v1a/appendix_bike_val0000_1.png](../final_figures/v1a/appendix_bike_val0000_1.png) | `c3c001ca5c9afc37` |
| A06 | [final_figures/v1a/appendix_bike_val0001_17.png](../final_figures/v1a/appendix_bike_val0001_17.png) | `9ccf04b1ca790482` |
| A07 | [final_figures/v1a/appendix_bike_val0002_24.png](../final_figures/v1a/appendix_bike_val0002_24.png) | `0eab9ff0249d586b` |
| A08 | [final_figures/v1a/appendix_bike_val0003_39.png](../final_figures/v1a/appendix_bike_val0003_39.png) | `311c799be31016a3` |
| A09 | [final_figures/v1a/appendix_buu_val0000_1.png](../final_figures/v1a/appendix_buu_val0000_1.png) | `4ec0b9a9440016b8` |
| A10 | [final_figures/v1a/appendix_buu_val0001_13.png](../final_figures/v1a/appendix_buu_val0001_13.png) | `730b5a6546252702` |
| A11 | [final_figures/v1a/appendix_buu_val0002_19.png](../final_figures/v1a/appendix_buu_val0002_19.png) | `5a89ec30fdaa063a` |
| A12 | [final_figures/v1a/appendix_chair_val0000_1.png](../final_figures/v1a/appendix_chair_val0000_1.png) | `4cacfaf2f89ccea8` |
| A13 | [final_figures/v1a/appendix_chair_val0001_17.png](../final_figures/v1a/appendix_chair_val0001_17.png) | `9351a0ba3a029f31` |
| A14 | [final_figures/v1a/appendix_chair_val0002_24.png](../final_figures/v1a/appendix_chair_val0002_24.png) | `30a91dabad8922e8` |
| A15 | [final_figures/v1a/appendix_chair_val0003_31.png](../final_figures/v1a/appendix_chair_val0003_31.png) | `2b79b781e49fc410` |
| A16 | [final_figures/v1a/appendix_chair_val0004_46.png](../final_figures/v1a/appendix_chair_val0004_46.png) | `0fd89bb6708313d5` |
| A17 | [final_figures/v1a/appendix_shrub_val0000_1.png](../final_figures/v1a/appendix_shrub_val0000_1.png) | `5e524d8564d89c12` |
| A18 | [final_figures/v1a/appendix_shrub_val0001_17.png](../final_figures/v1a/appendix_shrub_val0001_17.png) | `d61300a12a25f2ba` |
| A19 | [final_figures/v1a/appendix_shrub_val0002_24.png](../final_figures/v1a/appendix_shrub_val0002_24.png) | `5b577298ede55551` |
| A20 | [final_figures/v1a/appendix_shrub_val0003_31.png](../final_figures/v1a/appendix_shrub_val0003_31.png) | `77e49e8f82e47f03` |
| A21 | [final_figures/v1a/appendix_shrub_val0004_7.png](../final_figures/v1a/appendix_shrub_val0004_7.png) | `7002c8cea4e4f21e` |
| A22 | [final_figures/v1a/appendix_sofa_val0000_1.png](../final_figures/v1a/appendix_sofa_val0000_1.png) | `ba5b051aa9c70d7b` |
| A23 | [final_figures/v1a/appendix_sofa_val0001_17.png](../final_figures/v1a/appendix_sofa_val0001_17.png) | `456e713c1d7f7ba4` |
| A24 | [final_figures/v1a/appendix_sofa_val0002_24.png](../final_figures/v1a/appendix_sofa_val0002_24.png) | `dceaf6f382e234ac` |
| A25 | [final_figures/v1a/appendix_sofa_val0003_31.png](../final_figures/v1a/appendix_sofa_val0003_31.png) | `e865ddc2ad286daf` |

## Not copied

- [`docs/explainers/pipeline_before_official_explained.pdf`](../../../docs/explainers/pipeline_before_official_explained.pdf): Bart's interview explainer of the official method (2026-11-23, frozen at M3). Not proposed for the body: the method figure comes from step 7a's diagram.
- [`docs/explainers/pipeline_after_rung2_explained.pdf`](../../../docs/explainers/pipeline_after_rung2_explained.pdf): Bart's interview explainer of Rung 2 (frozen at M3).
- `final_figures/v1c/*_keyframes.png`: The other 36 keyframe sheets (every scene and model; P2 beyond the captured views).

## Suggested use

- **Body:** F01–F02 (motivation); F03 (H1); F05–F07 (H2); F09 (the model); F10–F11 (Rung 3); F12 and F14 or F15 (qualitative); F19 (the scorecard); F21 (parameters).
- **Appendix or supplementary:** F04, F08, F13, F16, F17–F18 (future work), F20, and the A-list.
- This is a suggestion; the plan leaves the choice to Bart.
