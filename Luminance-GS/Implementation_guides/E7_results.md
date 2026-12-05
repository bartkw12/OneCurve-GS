# E7 results: a fixed half-blend of the two colour modes (`rung2idmix`)

Written 2026-12-05 by Claude Code for Bart, and as source material for the final report and the next update to Wei.
- **Plan:** `E7_E8_V1_plan.md` section 4.
- **Pre-registration:** the readings (plan 4.4) were logged in `docs/RESEARCH_LOG.md` before any E7 code or run ("E7/E8/E9/V1 step 1", 2026-12-03, commit `1c95b00`). The preview's predictions and its sha256 (`5e8777c9…41ecc4`) were logged before the batch ("step 3, part 1"). The analysis checks the sha256 and found it unchanged.
- **Label: exploratory.** The motivation is E5's result (post hoc), and the verdict cannot change H1, H1b, E5 or H4. No default in the code changes.
- **Labels:** every number is *measured* unless marked *inferred*.
- **Statistics:**
  - Pairs are matched by seed (0–2). Noise = sqrt(mean of the two arms' seed variances); an effect is real above 2× noise (*).
  - **Pooled = the five-scene mean,** as pre-registered, checked against pooled without shrub. Shrub never decides a harm signal on its own (harm 1 uses the decision scenes), but it is part of the pooled help and harm 2.
- **bm PSNR** = brightness-matched PSNR. Raw and bm PSNR are reported side by side.
- **Results folders:** `results/rung2/summary_e7/` (`tables.md`, `numbers.json`, `cells.csv`, `effects.csv`) and the exploratory H1 rule in `results/rung2/summary_e7_h1/`. The preview is `results/rung2/preview_e7/` (protected).

**What E7 tests:**
- **Background (E5):** applying F to the luminance and scaling RGB by the ratio (`rung2idlum`) removed bike's hue error (33.6° → 9.6° on LOM). But it cost buu −2.24 dB and varying-set sofa −1.91 dB, left pooled bm PSNR flat and made pooled SSIM worse: "fixes at a cost".
- **The variant:** `--rung2_color mix` averages the two modes' outputs with a fixed weight ½:

  ```
  out_rgb = F( min(1, 2^{s_k} x_c) )                                     as rung2id
  out_lum = clamp( x_c · F( min(1, 2^{s_k} Y) ) / max(Y, 1e-6), 0, 1 )   as rung2idlum, Y = (R + G + B) / 3
  out_c   = ½ out_rgb + ½ out_lum
  ```

  - The weight ½ was fixed before any run and not tuned. No other value was tried.
  - F, s and γ are untouched: in the detached default they are trained only by the curve loss on the photos. So they are bit-identical to `rung2id`'s at the same seed, and the pseudo-target is exactly the mean of the two modes' pseudo-targets.
- **Comparison:** `rung2idmix` − `rung2id`, on LOM (`results/rung2/`) and the varying set (`results/vexp/`, shared column), seeds 0–2, 10k steps. `rung2idlum` and `detach` are context.

## Verdicts at a glance

| Question | Pre-registered verdict | Headline | Source |
|---|---|---|---|
| **Verdict** (plan 4.4, the form of H4) | **Mixed** | Help on both sets: pooled bm PSNR +0.65 dB (+7.9×, LOM) and +0.52 dB (+2.2×, varying); LPIPS better on both. Harm: pooled SSIM −0.0034 (−3.5×, LOM) and −0.0040 (−3.8×, varying), which comes from shrub | `results/rung2/summary_e7/` |
| Check against pooled without shrub (reported) | would read "improves" | no SSIM harm beyond 2×; LOM help remains (+0.68 dB, +6.6×) | same |
| **Bike's hue** | **Fixes** | LOM 33.58° → 16.94° (−16.64°, −7.2×); varying 27.01° → 15.29° (−11.72°, −2.6×); bike's bm PSNR rises on both sets | same |
| **Mechanism check** (LOM saturation ratio strictly between the two modes) | **As predicted**, 4 of 4 | buu, chair, sofa, bike | same |
| Preview's predictions (sign, pseudo-target → validation) | decide nothing | 6 of 8 agree; both buu cells disagree, neither beyond 2× | same |
| Exploratory: H1 rule, `rung2idmix` − `detach`, LOM | 12 of 12 checks meet | pooled bm PSNR 24.31 against 23.25 (cell means) | `results/rung2/summary_e7_h1/` |

**Scope:**
- **Runs:** 30 training runs (5 scenes × seeds 0–2 on LOM and the varying set), all `ok`, 3.58–6.41 min each, all re-scored against `results/rung0/<scene>_baseline_seed0`. No NaN loss or traceback in any run log. Launched 2026-12-04 13:44, done 15:59.
- **Code:** training from `examples/` at commit `205235c`. Analysis: `rung2_ablation.py --mode mix` and `--mode h1 --a rung2idmix ...`.
- **Tests before the batch** (log, "step 3, part 1"):
  - unit tests 18/18 in `test_rung2.py` (mix = ½(rgb + luminance) with max |Δ| 0; gradients) and 16/16 in `test_rung3.py`;
  - a 300-step `rung2id` regression smoke on the varying set equal to M6b's on the curve side (max |Δ| 0);
  - `rung2idmix` smokes on both sets, with F, s and γ bit-identical to the `rung2id` smoke beside each;
  - `--mode mix --selftest` with every effect exactly 0;
  - the preview's built-in check: its `rgb` and luminance arms reproduce `rung2id`'s and `rung2idlum`'s re-scored pseudo-target bm PSNR within 7.6e-6 dB in all 30 runs. The gate (harm predicted everywhere) did not fire.
- **Built-in check after the batch: passes.** F, s_final and γ of every `rung2idmix` run equal `rung2id`'s at the same seed, max |Δ| 0.

---

## 1. The verdict: mixed

`rung2idmix` − `rung2id`, paired by seed (`tables.md`, "rung2idmix − rung2id"):

| Scene | Set | bm PSNR | raw PSNR | SSIM | LPIPS | pseudo bm PSNR |
|---|---|---|---|---|---|---|
| buu | LOM | +0.13 (+0.5×) | −0.75 (−2.5×) * | −0.0020 (−0.9×) | +0.0023 (+0.7×) | −0.04 * |
| buu | varying | +0.47 (+0.9×) | −0.41 (−0.7×) | −0.0016 (−0.3×) | −0.0062 (−0.7×) | −0.61 * |
| chair | LOM | +1.10 (+4.1×) * | +0.13 (+0.4×) | +0.0006 (+0.3×) | −0.0104 (−3.9×) * | +0.81 * |
| chair | varying | +1.04 (+3.2×) * | +0.08 (+0.4×) | −0.0042 (−1.5×) | −0.0031 (−0.9×) | +0.63 * |
| sofa | LOM | +0.33 (+0.8×) | −0.29 (−2.3×) * | −0.0007 (−0.3×) | +0.0082 (+1.2×) | +0.24 * |
| sofa | varying | −0.53 (−0.9×) | −0.42 (−1.1×) | −0.0016 (−0.8×) | +0.0171 (+1.9×) | −0.56 * |
| bike | LOM | +1.16 (+6.4×) * | +0.47 (+6.6×) * | −0.0014 (−1.0×) | −0.0221 (−4.5×) * | +0.68 * |
| bike | varying | +1.08 (+4.6×) * | +0.35 (+2.2×) * | −0.0011 (−1.0×) | −0.0171 (−4.7×) * | +0.59 * |
| shrub | LOM | +0.52 (+24.4×) * | −0.53 (−20.0×) * | −0.0134 (−12.9×) * | −0.0342 (−13.3×) * | +0.41 * |
| shrub | varying | +0.54 (+31.3×) * | −0.50 (−19.0×) * | −0.0115 (−7.0×) * | −0.0455 (−33.9×) * | +0.35 * |
| **pooled** | **LOM** | **+0.65 (+7.9×) *** | **−0.19 (−1.5×)** | **−0.0034 (−3.5×) *** | **−0.0113 (−4.3×) *** | +0.42 * |
| **pooled** | **varying** | **+0.52 (+2.2×) *** | **−0.18 (−2.3×) *** | **−0.0040 (−3.8×) *** | **−0.0109 (−5.0×) *** | +0.08 * |
| pooled without shrub | LOM | +0.68 (+6.6×) * | −0.11 (−0.6×) | −0.0009 (−0.8×) | −0.0055 (−1.7×) | +0.42 * |
| pooled without shrub | varying | +0.51 (+1.8×) | −0.10 (−1.0×) | −0.0021 (−1.6×) | −0.0023 (−0.9×) | +0.01 * |

The pseudo-target column's ×noise values are very large (the pseudo-targets barely vary across seeds) and are left out here; they are in `tables.md`.

**The signals:**
- **Help:** pooled bm PSNR higher on both sets (+0.65 dB, +7.9×; +0.52 dB, +2.2×) and pooled LPIPS lower on both (−0.0113, −4.3×; −0.0109, −5.0×).
- **Harm 1** (a decision scene's bm PSNR below −2× noise): **none.** The largest drop is varying-set sofa, −0.53 dB (−0.9×).
- **Harm 2** (pooled bm PSNR, SSIM or LPIPS worse beyond 2×): **pooled SSIM** on both sets, −0.0034 (−3.5×) and −0.0040 (−3.8×).

**Pre-registered verdict (plan 4.4): mixed** (help and harm). So, by the plan, E7 is reported as an ablation next to E5, and the report's colour mode stays `rgb`.

**The check against pooled without shrub** (reported; it decides nothing) **disagrees with the verdict:**
- On the four decision scenes, SSIM is not worse beyond 2× (LOM −0.0009, −0.8×; varying −0.0021, −1.6×).
- The LOM help remains (+0.68 dB, +6.6×); the varying-set help is just under the bar (+0.51 dB, +1.8×).
- Shrub alone loses SSIM −0.0134 (−12.9×) and −0.0115 (−7.0×), with very small noise.
- So a four-scene reading would be "improves". The pre-registration fixed the five-scene pool, and the verdict stands as "mixed".

**What else the numbers show:**
- **The bm PSNR gain is in chair and bike** (+1.04 to +1.16 dB, real on both sets) and shrub (+0.52 dB). buu and sofa are level within noise.
- **Raw PSNR does not gain:** pooled −0.19 (LOM, −1.5×) and −0.18 (varying, −2.3×). buu and sofa lose raw PSNR on LOM beyond 2×. *Inferred:* the blend raises saturation (section 3) and shifts the overall brightness a little; bm PSNR removes the brightness part.
- **Fewer Gaussians:** pooled −12.3k (LOM, −3.3×) and −12.6k (varying, −3.7×), almost all from shrub (−49k on both sets).
- **Clipped share** (the share of channel values the pseudo-target clips, either half): pooled +0.049 on LOM. buu +0.083 and shrub +0.124 are the largest; sofa +0.0001.

## 2. Bike's hue: fixes

Bike's hue error in saturated pixels (degrees), mean ± seed sd (`tables.md`, "Validation and extras"):

| Set | `rung2id` (rgb) | `rung2idmix` | `rung2idlum` (E5) | `detach` |
|---|---|---|---|---|
| LOM | 33.58 ± 0.47 | 16.94 ± 3.23 | 9.60 ± 0.77 | 31.78 ± 1.88 |
| varying | 27.01 ± 5.56 | 15.29 ± 3.26 | 9.34 ± 0.95 | 12.34 ± 1.02 |

- **Paired:** −16.64° (−7.2×) on LOM and −11.72° (−2.6×) on the varying set.
- **Bike's bm PSNR rises on both sets** (+1.16 and +1.08 dB), so there is no cost.

**Pre-registered verdict: fixes.** The hue error falls beyond 2× noise on LOM, does not rise on the varying set, and bike's bm PSNR does not fall on either set.

- The blend removes about half of bike's hue error (LOM 33.6° → 16.9°), where luminance mode removed about 70% (→ 9.6°).
- The mix's hue error varies more across seeds (sd 3.2°) than either pure mode's.

## 3. Mechanism check: as predicted

LOM validation saturation ratio, mean over seeds (`tables.md`, "Mechanism check"):

| Scene | `rung2id` | `rung2idmix` | `rung2idlum` | strictly between |
|---|---|---|---|---|
| buu | 0.866 | 1.078 | 1.260 | yes |
| chair | 0.465 | 0.625 | 0.764 | yes |
| sofa | 0.856 | 1.106 | 1.344 | yes |
| bike | 0.522 | 0.699 | 0.882 | yes |

**Pre-registered verdict: as predicted** (4 of 4). The blend's saturation sits between the two modes in every decision scene, close to their midpoint. Pooled over five scenes, it is 0.884 (LOM) and 0.913 (varying), against `rung2id`'s 0.687 and 0.728. The ratio is mean render saturation over mean GT saturation, so 1 matches the GT and below 1 is washed out.

## 4. The preview's predictions against validation (decide nothing)

| Set / scene | preview: mix − rgb, pseudo bm (dB) | validation: `rung2idmix` − `rung2id`, bm | signs |
|---|---|---|---|
| LOM / buu | −0.041 | +0.13 (+0.5×) | disagree |
| LOM / chair | +0.812 | +1.10 (+4.1×) * | agree |
| LOM / sofa | +0.236 | +0.33 (+0.8×) | agree |
| LOM / bike | +0.685 | +1.16 (+6.4×) * | agree |
| varying / buu | −0.610 | +0.47 (+0.9×) | disagree |
| varying / chair | +0.626 | +1.04 (+3.2×) * | agree |
| varying / sofa | −0.561 | −0.53 (−0.9×) | agree |
| varying / bike | +0.593 | +1.08 (+4.6×) * | agree |

- **6 of 8 signs agree.** Every cell where validation is real (chair and bike, both sets) was predicted with the right sign.
- **Both buu cells disagree,** but neither validation effect is beyond 2×.
- The validation effect is larger than the preview's pseudo-target effect wherever both are positive (by 0.1–0.5 dB). *Inferred:* the blend's pseudo-targets are also more consistent in colour across views, which the per-view pseudo-target score does not measure.

## 5. Against the luminance mode and `detach` (context)

`rung2idmix` − `rung2idlum`, paired by seed (`tables.md`, "Context"):

| | bm PSNR | raw PSNR | SSIM | LPIPS | bike hue (°) |
|---|---|---|---|---|---|
| LOM, pooled | +0.52 (+3.0×) * | +0.55 (+3.4×) * | +0.0097 (+4.5×) * | −0.0118 (−3.2×) * | — |
| varying, pooled | +0.55 (+2.6×) * | +0.65 (+6.5×) * | +0.0095 (+6.3×) * | −0.0064 (−3.3×) * | — |
| LOM, buu | +2.36 (+7.7×) * | +1.38 (+8.7×) * | +0.0088 (+5.1×) * | −0.0160 (−8.1×) * | — |
| LOM, sofa | +1.43 (+1.8×) | +0.76 (+1.7×) | +0.0033 (+0.5×) | −0.0263 (−2.1×) * | — |
| LOM, bike (from the cells) | 22.57 vs 23.92 | 16.68 vs 17.18 | 0.7868 vs 0.7829 | 0.2799 vs 0.2670 | 16.94 vs 9.60 |

- **Pooled, the blend beats both pure modes on bm PSNR,** on both sets: LOM 24.31 (mix) against 23.67 (`rgb`) and 23.79 (luminance); varying 24.23 against 23.71 and 23.68 (cell means).
- **It recovers luminance mode's buu loss** (+2.36 dB on LOM) and most of its sofa loss.
- **Bike is the exception:** luminance mode is better there on bm PSNR (23.92 against 22.57 on LOM) and hue (9.6° against 16.9°). The blend gives up part of bike's luminance gain to keep buu and sofa.
- **Against `detach`** (exploratory H1 rule, LOM): `rung2idmix` meets 12 of 12 checks, as `rung2id` did.

## 6. What E7 can and cannot show

**Can show:**
- A fixed half-blend of per-channel and luminance application keeps about half of luminance mode's hue fix in bike, without luminance mode's losses in buu and sofa.
- It improves pooled bm PSNR and LPIPS on both sets at no cost in any decision scene; its one cost is pooled SSIM, driven by shrub.
- The colour effect is entirely in how F is applied: F, s and γ are bit-identical to `rung2id`'s.

**Cannot show:**
- **A tuned blend.** ½ was fixed in advance; no other weight was tried, so the optimum is unknown. Choosing one now would be post hoc.
- **Overexposure:** not run (D7). E5's luminance mode lost 1.56 dB there.
- **Generality:** five LOM scenes, and the varying set has the same scenes and GT. Seeds re-test mainly the 3DGS randomness.
- **50k steps:** not run (E8 covers `rung2id`, `rung2` and `detach` only).
- **Raw PSNR:** the gain is in bm PSNR and LPIPS, not raw PSNR (pooled −0.19 dB, not real on LOM; −0.18 dB, −2.3×, on the varying set).

## 7. What the final report says

- **Colour application is a cheap lever, but not a free one (pre-registered: mixed).**
  - Blending per-channel and luminance application half and half, with F, s and γ unchanged, improves pooled bm PSNR by +0.65 dB on LOM and +0.52 dB on the varying set, and LPIPS on both.
  - No decision scene gets worse. The one cost is pooled SSIM (−0.003 to −0.004), which comes from shrub; on the four decision scenes it reads as an improvement.
  - Raw PSNR does not improve.
- **Bike's hue error halves** (33.6° → 16.9° on LOM), as the mechanism check predicted, with bike's bm PSNR up 1.2 dB.
- **Against E5:** the blend keeps buu and sofa (+2.36 dB over luminance mode in buu) and gives up part of bike's luminance gain. Of the three colour modes, it is the best on pooled bm PSNR on both sets.
- **Reported as an ablation next to E5, labelled exploratory.** The report's model keeps per-channel application; H1 stays judged on `cdf` and H1b on `rung2id`. The blend weight was fixed in advance and is not tuned.
- **What it says about the model** (*inferred*): with the curve and exposures fixed, how F is applied to colour moves pooled quality by about as much as H1b's head start (+0.54 dB at 10k). That fits A3: with perfect targets, a separate curve per colour channel (O-RGB) beat one shared curve by +5.13 dB in chair and +1.02 dB in buu, and a luminance curve (O-lum) beat one shared curve in chair and bike. Colour handling is one place where gains remain; E7 tests only one fixed blend of it.

## 8. Next

- **Protect the E7 outputs** (`results/rung2/summary_e7/`, `results/rung2/summary_e7_h1/`, this file): rule 6, the `ask` list and `protected.FINISHED`.
- **CLAUDE.md:** the E7 line and the Rung 2 row gain E7's verdict.
- **Send Wei** the E7 headline with E8's and E9's (draft in the git-ignored `wei_drafts/` on request).
- **V1:** `rung2idmix` is already in the V1a appendix figures and the buu and bike V1c videos.
