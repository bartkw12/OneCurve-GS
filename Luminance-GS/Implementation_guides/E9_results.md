# E9 results: the H2 dose-response at ±2 stops

Written 2026-12-05 by Claude Code for Bart, and as source material for the final report and the next update to Wei.
- **Plan:** `E7_E8_V1_plan.md` section 5.
- **Pre-registration:** the readings (plan 5.4) were logged in `docs/RESEARCH_LOG.md` before the ±2 set was built ("E7/E8/E9/V1 step 1", 2026-12-03, commit `1c95b00`).
- **Labels:** every number is *measured* unless marked *inferred*.
- **Statistics:**
  - Pairs are matched by seed (0–2). Noise = sqrt(mean of the two arms' seed variances); an effect is real above 2× noise (*).
  - The dose-response interaction's noise is sqrt(half the sum of the four arms' seed variances), as pre-registered (the form of H4c's interaction).
  - Pooled = the mean over the five scenes per seed, as in H2, checked against pooled without shrub.
- **bm PSNR** = brightness-matched PSNR. Raw and bm PSNR are reported side by side.
- **Results folder:** `results/vexp2/summary/` (`tables.md`, `numbers.json`, `cells.csv`, `effects.csv`, and three figures in `figures/`).

**What E9 asks:**
- **The question:** "When the exposure spread across the training views doubles, from ±1 to ±2 stops, does Rung 2's advantage over `detach` grow?"
- **Why:** H2 is the project's strongest positive result. On the ±1-stop set (M3), `rung2` beat `detach` by +2.09 dB pooled bm PSNR (shared dark branch). `rung2` stayed nearly flat from LOM to ±1, while `detach` fell by about 2.2 dB. E9 adds a third point to see whether the advantage scales with the spread.
- **Data:** `data/LOM_vexp2/`, built by `build_vexp.py --u_max 2.0` with everything else as in M1's set (seed 701, stratified gains, JPEG quality 100).
  - The same seed keeps the draw: every view's gain u_k is exactly twice its ±1 value (checked: max |Δ| 0 over all views).
  - The darkest views fall to about 2–5 grey levels mean. The JPEG round trip shifts them by up to about 0.1 stops, so the set was verified at 0.15 stops (log, "step 3, part 1").
  - Validation views are the unmodified LOM ones, as in M1.
- **Arms:** `detach`, `rung2` (`cdf` init) and `rung2id` (identity init), with their default (shared) dark branch, 10k steps, seeds 0–2, all five scenes. No model code changed.
- **The three exposure levels:** LOM (no added spread), ±1 (M1's set), ±2 (new). The LOM and ±1 runs already existed.

## Verdicts at a glance

| Question | Pre-registered verdict | Headline | Source |
|---|---|---|---|
| **Primary** (plan 5.4): does `rung2`'s advantage over `detach` grow from ±1 to ±2? | **Grows** (predicted: grows) | I = +1.98 dB pooled bm PSNR (+3.0×); +2.44 dB (+3.0×) without shrub | `results/vexp2/summary/` |
| **H2 replicated at ±2** (shared column) | **Replicates** | `rung2` − `detach` +4.07 dB (+10.1×), LPIPS −0.0887 (−4.9×); without shrub +4.63 dB (+9.1×) | same |
| Reported: `rung2id` (as H2b) | — | `rung2id` − `detach` at ±2 +4.75 dB (+16.5×); its own I = +2.07 dB (+3.5×) | same |
| Reported: mechanism | — | s_k slope on u_k −1.002 (`rung2`) and −1.007 (`rung2id`) at ±2; paired pseudo-target leak 0.013 and 0.010, against `detach` 0.483 | same |

**Scope:**
- **Runs:** 45 new training runs on `LOM_vexp2` (3 arms × 5 scenes × seeds 0–2), all `ok`, no retries, and all re-scored against `results/rung0/<scene>_baseline_seed0`. No run has a non-finite training loss.
- **Comparison runs:** LOM `detach` (`results/rung0/`), LOM `rung2` and `rung2id` (`results/rung2/`, M3 and the head-start check); ±1 `detach` (M1), `rung2` (M3) and `rung2id` (M5 E1), all in `results/vexp/`.
- **Code:** training from `examples/` at commit `205235c` (the batch launched 2026-12-04 16:56). Analysis: `rung2_ablation.py --mode dose`, committed in `f7e838f`.
- **Tests before the batch** (log, "step 3", parts 1 and 2): the builder's dry run and `--verify` (at `--ratio_tol 0.15`); M1's `results/vexp/dataset/` byte-identical before and after the build; a 300-step `rung2id` smoke on the ±2 set; the dry run listed 45 runs.
- **Selftest** (`--mode dose --selftest`, the ±2 arms read from the ±1 runs and gains): I, every ±2 − ±1 effect and every mechanism value are exactly 0.
- **Built-in checks after the batch:** pass.
  - u_k(±2) = 2·u_k(±1) for every view (from both `gains.json` files): max |Δ| 0.
  - The ±1 pairs loaded here reproduce the protected M3 and M5 numbers within 1e-9: `rung2` − `detach` +2.087747 (`results/rung2/summary/R4_factorial.csv`) and `rung2id` − `detach` +2.685998 (`summary_rung2id/R4_factorial.csv`).
- **Run time at ±2** (pooled mean per run): `detach` 7.2 min, `rung2` 4.6, `rung2id` 4.6.

---

## 1. Primary: the advantage grows

I = (`rung2` − `detach`)@±2 − (`rung2` − `detach`)@±1, paired by seed (`tables.md`, "Dose-response interactions"):

| Scene | bm PSNR | raw PSNR | SSIM | LPIPS |
|---|---|---|---|---|
| buu | +3.33 (+2.8×) * | +4.86 (+6.3×) * | +0.0424 (+3.3×) * | −0.0684 (−2.8×) * |
| chair | +1.53 (+1.9×) | −1.02 (−0.9×) | +0.0010 (+0.0×) | −0.0336 (−0.8×) |
| sofa | +4.35 (+2.6×) * | +8.15 (+4.3×) * | +0.1646 (+4.9×) * | −0.1130 (−2.2×) * |
| bike | +0.55 (+0.8×) | −2.85 (−2.2×) * | −0.0443 (−2.1×) * | −0.0147 (−0.8×) |
| shrub | +0.16 (+1.3×) | −2.01 (−4.8×) * | −0.0224 (−3.3×) * | −0.0602 (−10.5×) * |
| **pooled** | **+1.98 (+3.0×) *** | **+1.42 (+1.7×)** | **+0.0283 (+2.3×) *** | **−0.0580 (−2.6×) *** |
| pooled without shrub | +2.44 (+3.0×) * | +2.28 (+2.2×) * | +0.0409 (+2.7×) * | −0.0574 (−2.1×) * |

- **Per seed (pooled bm PSNR):** +1.80, +2.81, +1.34. All three seeds are positive. The four-arm noise is 0.655 dB.
- **Power:** the plan stated in advance that "grows" needed I of roughly 1–1.5 dB, because `detach` varies a lot across seeds at ±1 (sd 0.72 dB). I came out at about 2 dB.

**Pre-registered verdict (plan 5.4): grows.** I > 2× noise, pooled and without shrub. This was the logged prediction.

**What the numbers show:**
- **The growth comes mostly from buu and sofa,** where `detach` collapses at ±2: buu 24.26 → 19.64 dB, sofa 23.84 → 17.81 dB (bm PSNR, ±1 → ±2). Chair is just below the bar (+1.9×). Bike and shrub barely change on bm PSNR.
- **SSIM and LPIPS also grow beyond 2× pooled,** so the result does not depend on brightness matching for those metrics.
- **Raw PSNR does not show a real interaction pooled** (+1.42, +1.7×), and it is negative in bike and shrub. Here `detach`'s raw PSNR *rises* from ±1 to ±2 (bike 14.55 → 18.33 dB, shrub 9.83 → 12.39 dB). Its bm PSNR falls in bike and rises only slightly in shrub. *Inferred:* `detach`'s overall output brightness drifts with the training set, and at ±2 it happens to land closer to the GT's brightness in those scenes. Raw PSNR rewards that level; bm PSNR removes it. The report states this next to the bm verdict.
- **Over the whole range** (reported, from the same table): I(±1 vs LOM) = +2.11 dB (+4.0×) and I(±2 vs LOM) = +4.09 dB (+10.0×), pooled bm PSNR. The advantage grows roughly linearly with the spread over the three points.

## 2. H2 replicates at ±2

Simple effects at ±2, paired by seed (`tables.md`, "Simple effects per set"):

| Scene | `rung2` − `detach`, bm PSNR | raw PSNR | SSIM | LPIPS |
|---|---|---|---|---|
| buu | +4.60 (+9.7×) * | +1.67 (+5.3×) * | +0.0425 (+6.0×) * | −0.1146 (−7.1×) * |
| chair | +5.27 (+10.7×) * | +3.52 (+7.0×) * | +0.0385 (+5.1×) * | −0.1069 (−5.5×) * |
| sofa | +7.29 (+4.9×) * | +9.51 (+21.7×) * | +0.1741 (+5.4×) * | −0.1569 (−3.2×) * |
| bike | +1.36 (+2.1×) * | −0.93 (−1.0×) | −0.0354 (−2.7×) * | −0.0559 (−3.8×) * |
| shrub | +1.84 (+15.5×) * | +0.22 (+0.6×) | +0.0221 (+3.2×) * | −0.0094 (−1.7×) |
| **pooled** | **+4.07 (+10.1×) *** | **+2.80 (+16.0×) *** | **+0.0484 (+5.8×) *** | **−0.0887 (−4.9×) *** |
| pooled without shrub | +4.63 (+9.1×) * | +3.45 (+14.8×) * | +0.0549 (+5.3×) * | −0.1085 (−5.0×) * |

**Pre-registered verdict: replicates.** Pooled bm PSNR is above 2× noise and pooled LPIPS is better, with and without shrub.

- **Every scene gains bm PSNR beyond 2×,** from +1.36 dB (bike) to +7.29 dB (sofa).
- **One scene has a cost:** bike's SSIM is lower (−0.0354, −2.7×), and its raw PSNR is level. Bike's LPIPS is still better (−3.8×).
- **At ±1 (M3, for comparison):** +2.09 dB (+4.0×) pooled, LPIPS −0.0307 (−2.4×). The advantage roughly doubles, and its size relative to noise more than doubles (+4.0× → +10.1×), because `rung2`'s seed variation stays small while `detach`'s falls (sd 0.72 → 0.35 dB).

## 3. The three-point curve

Pooled bm PSNR, mean ± seed sd (`tables.md`, "Validation and extras"; figure `figures/dose_response_pooled.png`, per scene `figures/dose_response_per_scene.png`):

| Arm | LOM | ±1 | ±2 | ±2 − LOM |
|---|---|---|---|---|
| `detach` | 23.25 ± 0.07 | 21.03 ± 0.72 | 18.52 ± 0.35 | −4.73 |
| `rung2` | 23.23 ± 0.07 | 23.11 ± 0.11 | 22.59 ± 0.45 | −0.64 |
| `rung2id` | 23.67 ± 0.07 | 23.71 ± 0.14 | 23.28 ± 0.20 | −0.39 |

The last column is a difference of cell means (unpaired across sets).

Raw PSNR, same layout:

| Arm | LOM | ±1 | ±2 |
|---|---|---|---|
| `detach` | 18.33 ± 0.02 | 16.87 ± 1.15 | 15.78 ± 0.24 |
| `rung2` | 18.26 ± 0.17 | 18.25 ± 0.10 | 18.58 ± 0.07 |
| `rung2id` | 18.49 ± 0.12 | 18.57 ± 0.10 | 19.04 ± 0.18 |

Per scene, bm PSNR (mean over seeds):

| Scene | `detach` LOM / ±1 / ±2 | `rung2` LOM / ±1 / ±2 | `rung2id` LOM / ±1 / ±2 |
|---|---|---|---|
| buu | 26.37 / 24.26 / 19.64 | 26.25 / 25.53 / 24.24 | 26.89 / 25.96 / 24.78 |
| chair | 23.09 / 19.89 / 18.55 | 23.49 / 23.63 / 23.82 | 23.51 / 24.02 / 24.29 |
| sofa | 27.41 / 23.84 / 17.81 | 27.03 / 26.79 / 25.10 | 28.28 / 28.66 / 26.78 |
| bike | 21.31 / 20.42 / 19.56 | 21.16 / 21.23 / 20.92 | 21.41 / 21.55 / 21.68 |
| shrub | 18.06 / 16.71 / 17.04 | 18.22 / 18.39 / 18.89 | 18.24 / 18.38 / 18.85 |

- **Rung 2 degrades a little at ±2,** mostly in buu (−1.3 dB from ±1) and sofa (−1.7 dB). `rung2` sofa at ±2 has a large seed spread (25.10 ± 1.57). Chair and shrub gain; bike loses 0.3 dB.
- **`rung2` gains raw PSNR from ±1 to ±2** (18.25 → 18.58) while losing bm PSNR (23.11 → 22.59). The two metrics move in opposite directions, so the report gives both.

## 4. Mechanism: s_k still tracks the gains; `detach` still passes exposure through

Pooled, mean over seeds (`tables.md`, "Mechanism"; figure `figures/s_recovery_seed0.png`):

| Set | Arm | s_k slope on u_k (ideal −1) | r | paired RMSE vs nominal u_k (stops) | paired RMSE vs measured ratio (stops) | paired pseudo-target leak |
|---|---|---|---|---|---|---|
| ±1 | `rung2` | −0.997 | −0.982 | 0.018 | 0.015 | 0.012 |
| ±1 | `rung2id` | −1.004 | −0.981 | 0.011 | 0.004 | 0.009 |
| ±1 | `detach` | n/a | n/a | n/a | n/a | 0.512 |
| ±2 | `rung2` | −1.002 | −0.995 | 0.035 | 0.031 | 0.013 |
| ±2 | `rung2id` | −1.007 | −0.995 | 0.021 | 0.010 | 0.010 |
| ±2 | `detach` | n/a | n/a | n/a | n/a | 0.483 |

- **Definitions:**
  - The leak is the slope of log2 mean pseudo-target brightness on u_k: 0 means the exposure is compensated, 1 means it passes straight through.
  - "Paired" means against the same arm's LOM run, view by view (M1/M3's measures).
  - The measured ratio is each view's actual log2 brightness change after the JPEG round trip, as opposed to the nominal u_k.
- **Rung 2's exposures track the doubled gains.** The slope stays at −1.00 to −1.01, and the paired error is 0.02–0.035 stops, about 1–2% of the ±2 range. Against the measured ratios the error is 0.010–0.031 stops, so part of the nominal error is the JPEG offset of the darkest views.
- **The leak stays near 0 for Rung 2 (0.010–0.013) and near 0.5 for `detach` (0.483).** `detach`'s per-view curves still pass about half of each view's exposure into its pseudo-target.
- **Where the leak shows up** (*inferred*): `detach`'s pseudo-targets are only 1.1 dB worse than `rung2`'s when each is brightness-matched per view (pooled pseudo bm PSNR at ±2: 22.03 against 23.12). Yet its validation renders are 4.1 dB worse. Brightness-matching each view on its own hides the leak; one 3D scene cannot fit targets whose brightness disagrees across views, and the validation views show it.
- **Dark-branch fit** (reported): at ±2 the shared dark render fits its inputs worse for Rung 2 than for `detach` (pooled −1.81 dB, −8.9×; 33.72 against 35.53 dB). The same pattern holds at ±1 (37.24 against 38.75 dB, M3's runs). E9 has no exposure-aware dark-branch arm (plan 5.5).
- **Bike's darkest views** sit slightly above the ideal line at ±2 (figure), in both arms. *Inferred:* near-black views carry little histogram information, so the exposure fit is weakest there.

## 5. `rung2id` (reported, as H2b)

- **At ±2:** `rung2id` − `detach` is +4.75 dB (+16.5×) pooled bm PSNR, with raw PSNR +3.26 (+15.4×), SSIM +0.0651 (+8.3×) and LPIPS −0.1113 (−6.4×). Without shrub: +5.49 dB (+14.9×).
- **Its own dose-response:** I[`rung2id`] = +2.07 dB (+3.5×) pooled, +2.55 (+3.4×) without shrub. Per scene: buu +3.44 (+2.6×), chair +1.61 (+2.1×), sofa +4.15 (+3.0×), bike +1.00 (+1.4×), shrub +0.14 (+1.2×).
- **`rung2id` − `rung2` at ±2:** +0.68 dB (+2.0×) pooled bm PSNR, just at the bar. Raw PSNR +0.45 (+3.3×), SSIM +0.0167 (+4.2×) and LPIPS −0.0226 (−2.6×) are real. At ±1 (M5, H2b(a)) the init effect was +0.61 dB (+5.1×, four-cell form). So the identity head start carries over to ±2 at a similar size.

## 6. Gaussians and run time (reported)

| Pooled at ±2 | `detach` | `rung2` | `rung2id` |
|---|---|---|---|
| Gaussians | 334,972 | 348,873 | 333,713 |
| minutes per run | 7.2 | 4.6 | 4.6 |
| curve parameters | about 255k (official networks) | 65 (pooled mean; 55–76 per scene) | 65 |

- All three arms grow more Gaussians as the spread widens (pooled `detach` 258k / 302k / 335k; `rung2` 263k / 301k / 349k at LOM / ±1 / ±2). *Inferred:* the dimmer views, whose 8-bit inputs are noisier, add detail for densification to chase. The ±2 difference against `detach` is not real for `rung2` (+13.9k, +1.6×) or `rung2id` (−1.3k).
- Rung 2 trains in about 64% of `detach`'s time per run at ±2.

## 7. What E9 can and cannot show (from plan 5.5)

**Can show:**
- On the same scenes and GT, Rung 2's advantage over `detach` grows when the spread of synthetic exposure gains doubles (pre-registered, "grows"), and H2 replicates at the larger spread.
- s_k keeps tracking the gains at ±2, and Rung 2's pseudo-targets stay exposure-compensated.

**Cannot show:**
- **Real exposure variation:** the gains are applied to 8-bit photos and saved as JPEG, as in M1. A camera's exposure change also changes noise and clipping in ways this does not reproduce.
- **Spread alone:** at ±2 the darkest views are close to black (about 2–5 grey levels mean), so the ±2 point mixes spread with quantisation.
- **Other draws:** one draw of gains (the ±1 draw, doubled).
- **The official code and an exposure-aware dark branch** were not run at ±2: E9 has only the shared-dark-branch column.
- **Seeds** re-test mainly the 3DGS randomness; the gains are fixed.
- **Raw PSNR:** the pooled interaction is not real on raw PSNR (section 1).

## 8. What the final report says

- **H2's advantage scales with the exposure spread (pre-registered: grows).**
  - Rung 2's lead over the detached official curves is −0.02 dB on LOM, +2.09 dB at ±1 stop and +4.07 dB at ±2 stops (pooled bm PSNR).
  - The growth from ±1 to ±2 is +1.98 dB (+3.0×, all three seeds positive), mostly from buu and sofa, where `detach` collapses.
  - SSIM and LPIPS grow with it beyond 2×; raw PSNR does not (+1.42 dB, +1.7×), which the report shows side by side.
- **H2 replicates at ±2 with a larger margin:** +4.07 dB (+10.1×), better LPIPS, and every scene above 2× on bm PSNR.
- **The mechanism holds at twice the spread.** Rung 2's per-view exposures track the applied gains with slope −1.00 and about 0.02–0.035 stops of error. Its pseudo-targets stay compensated (leak 0.01), while `detach`'s pass about half the exposure through (0.48).
- **The identity-init variant behaves the same way:** +4.75 dB over `detach` at ±2, with its own dose-response +2.07 dB.
- **Rung 2 itself loses only 0.4–0.6 dB from LOM to ±2,** against 4.7 dB for `detach`.
- **Limits:** synthetic gains on 8-bit photos, one draw, near-black views at ±2, the shared dark branch only.
- **No default or verdict changes.**

## 9. Next

- **Protect the E9 outputs** (`results/vexp2/summary/`, this file): rule 6, the `ask` list and `protected.FINISHED`.
- **CLAUDE.md:** the H2 line and the Rung 2 row gain E9's verdict.
- **Send Wei** the E9 headline with the dose-response figure (draft in the git-ignored `wei_drafts/` on request).
- **M7:** the three-point figure is a candidate main figure for H2 in the report.
