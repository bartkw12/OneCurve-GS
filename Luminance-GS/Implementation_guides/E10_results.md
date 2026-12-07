# E10 results (with A4): Zero-DCE targets, fitted through the shared curve, trained into 3DGS

Written 2026-12-07 by Claude Code for Bart, and as source material for the report's future-work section and the next update to Wei.
- **Plan:** `A4_enhancer_target_plan.md` (sections 1–3 for A4, section 7 for E10).
- **Pre-registration:** the readings and guesses were logged in `docs/RESEARCH_LOG.md` before any A4 or E10 code or run ("A4/E10 step 0 and predictions", 2026-12-06, commit `1d16a0a`).
  - There was one correction before A4's full run: the brightness anchor was made linear (log, "A4: anchor made linear"). buu's numbers under both anchors had been seen before that decision; the entry discloses it.
- **Label: post hoc and exploratory (future work).** It comes from A3's result that the target, not the model class, holds most of the remaining error.
  - It decides nothing: H1–H4 keep their verdicts, and no default changes.
  - The main code is byte-identical: all 10 files' sha256 were checked again after the analysis.
- **Labels:** every number is *measured* unless marked *inferred*.
- **Statistics:**
  - Pairs are matched by seed (0–2). Noise = sqrt(mean of the two arms' seed variances); an effect is real above 2× noise (*).
  - **Pooled = the five-scene mean,** as pre-registered, checked against pooled without shrub. Shrub never decides harm 1 on its own.
- **bm PSNR** = brightness-matched PSNR. Raw and bm PSNR are reported side by side.
- **Results folders:**
  - `results/enhfit/summary/`: A4 (`tables.md`, `numbers.json`, `per_view.csv`, one figure).
  - `results/enhfit/targets/`: E10's fixed targets.
  - `results/enhfit/summary_e10/`: E10 (`tables.md`, `numbers.json`).
  - Runs: `results/enhfit/<scene>_<arm>_seed<k>/`. The `rung2id` reference runs are read from `results/rung2/`.

**What E10 tests:**
- **Background:**
  - A3 found that our HE + γ target costs 1.3–3.1 dB on the decision scenes, far more than the model class.
  - A4 took LOM's Zero-DCE outputs and anchored them to `rung2id`'s brightness: T_a = min(1, a·T), with one gain a per scene so that mean(T_a) = m. Here m is the mean of `rung2id`'s own pseudo-targets, so no GT is used.
  - It then fitted T_a through one shared curve plus one exposure per view (O-R2, Rung 2's model class). As a pseudo-target, the fit beats `rung2id`'s by +0.72 dB pooled bm PSNR (Q1 "beats"). The E10 gate opened.
- **The wrapper (`e10_train.py`):**
  - It trains `rung2id` through the unchanged trainer and replaces only the pseudo-target, with a fixed one from step 0.
  - The curve still trains, but its target is unused. With F detached (our default), nothing rendered reaches the pseudo-target, so the target is the only difference.
- **Arms**, all on LOM, seeds 0–2, 10k steps:

  | Arm | Pseudo-target (fixed from step 0) |
  |---|---|
  | `enhraw` | the anchored Zero-DCE output T_a of each view ("2D first, then 3D", with our other losses on) |
  | `enhfit` | T_a fitted through O-R2: one shared curve F, applied per channel, plus one exposure per view (54–75 parameters per scene) |
  | `enhfitrgb` | T_a fitted through O-RGB: three channel curves plus one exposure per view (118–139 parameters) |
  | `r2idfix` | `rung2id`'s own final (10k) pseudo-target of the same seed, frozen (control: our target, trained like the others) |
  | `rung2id` | the existing runs, read only (reference) |

## Verdicts at a glance

| Reading | Comparison | Guess (logged) | Pre-registered verdict | Headline (pooled) |
|---|---|---|---|---|
| **R0** | `r2idfix` − `rung2id` | no effect | **hurts** (without shrub: mixed) | bm PSNR +0.04 (+0.8×). The one harm is bike's bm PSNR, −0.05 dB (−4.1×); bike's seed noise is about 0.01 dB |
| **R1** | `enhfit` − `rung2id` | improves | **mixed** | bm PSNR **+1.02 (+13.4×)**, LPIPS −0.0315 (−10.8×); harm: SSIM −0.0032 (−3.4×), mostly from bike |
| **R1b** | `enhfit` − `r2idfix` | improves | **mixed** | bm PSNR +0.97 (+16.1×), LPIPS −0.0285 (−9.9×); harm: SSIM −0.0040 (−4.2×) |
| **R2** | `enhfit` − `enhraw` | improves | **hurts** | bm PSNR −0.06 (−0.3×); harm: chair −1.11 (−2.7×) and bike −0.74 (−9.4×) |
| **R3** | `enhfitrgb` − `enhfit` | mixed | **no effect** | bm PSNR +0.02 (+0.1×); chair +1.03 (+3.3×), no harm |
| Exploratory | H1 rule, `enhfit` − `detach` | — | 12 of 12 checks meet | buu +1.53, chair +1.45, sofa +2.43, bike +0.12 dB bm |
| Reported | bike's hue error | — | — | 33.6° (`rung2id`) → 8.1° (`enhfit`) |

- **None of the five guesses matched its verdict exactly.**
  - R1 and R1b had the help that was guessed, plus an SSIM harm.
  - R2's guess was wrong in direction for chair and bike.
  - R0's "hurts" rests on a 0.05 dB effect.

**Scope:**
- **Runs:** 60 training runs (5 scenes × 4 arms × seeds 0–2), all `ok`, 3.28–6.59 min each (254 min in all).
  - Each was re-scored through the wrapper against `results/rung0/<scene>_baseline_seed0`.
  - Launched 2026-12-06 18:34, done 22:56. No traceback or NaN in the 120 logs (60 training, 60 re-score).
- **Code:** commit `43b8b0e` (`examples/` clean): `e10_train.py`, `e10_runs.py` and `e10_analyze.py`; the trainer is unchanged.
- **Checks (plan 7.3): all pass.**
  1. Main code sha256 unchanged after the analysis (10 of 10).
  2. Passthrough smoke (before the batch): the curve side is bit-identical, and the 3DGS side is within two plain runs' spread.
  3. A 300-step smoke per arm, each re-scored.
  4. Every run's re-scored pseudo-targets equal A4's within 5.7e-6 dB (60 of 60).
  5. Re-score provenance: 60 of 60.
  6. The fixed targets' `rel_l1_pseudo` is identical across seeds (spread 0.0).
  7. Config: 60 of 60.
- **Brightness:** every arm's mean render is within 0.01 of m (A4's anchor), so raw SSIM and LPIPS compare like with like.

---

## 1. A4 in brief (the targets, before training)

Pseudo-target bm PSNR against the training-view GT, anchored Zero-DCE (`results/enhfit/summary/tables.md`):

| Scene | `rung2id` (actual) | raw T_a | O-R2 (`enhfit`) | O-RGB (`enhfitrgb`) | O-R2 on the GT (oracle) |
|---|---|---|---|---|---|
| buu | 27.57 | 26.97 | 27.96 | 27.79 | 30.66 |
| chair | 23.76 | 25.63 | 24.60 | 25.81 | 25.35 |
| sofa | 29.65 | 29.39 | 31.12 | 30.48 | 31.82 |
| bike | 22.83 | 23.05 | 22.39 | 22.42 | 24.11 |
| shrub | 17.73 | 19.03 | 19.07 | 19.19 | 21.03 |
| **pooled** | **24.31** | **24.81** | **25.03** | **25.14** | **26.59** |

**The readings** (d = 0.5 dB; all as guessed):
- **Q1 beats:** O-R2(T_a) − actual = +0.72 pooled, +0.56 without shrub. Bike goes the other way (−0.44).
- **Q2a level:** O-R2(T_a) − raw T_a = +0.21. Per scene +1.00, −1.03, +1.72, −0.66, +0.03.
- **Q2b level:** O-R2 − O-view = +0.01.
- **Q3 carries:** chair +1.22, all of it white balance (Q4: 1.09).
- **Q5:** gray-world costs `rung2id`'s targets 3.14 dB pooled.

**Also from A4:**
- **Drift index D** (fit error of O-R2 over that of a free curve per view): 1.000–1.027 for anchored Zero-DCE, against the GT's 1.002–1.049. On LOM, Zero-DCE's views need nothing beyond one curve plus exposures.
- **The anchor's gain a:** 1.48 / 2.00 / 1.65 / 3.13 / 3.71 (buu / chair / sofa / bike / shrub). It clips 0 / 0.14 / 0 / 4.4 / 21.7% of channel values. Zero-DCE's own output is too dark for our brightness.
- **The other enhancers:** SCI's targets are worse than ours (Q1 −4.00). MBLLEN's beat ours (Q1 +0.53), but MBLLEN was trained on paired data, so Zero-DCE is the primary.

## 2. E10: the effects in renders

bm PSNR by scene (validation, test views; `results/enhfit/summary_e10/tables.md`):

| Scene | R0 `r2idfix` − `rung2id` | R1 `enhfit` − `rung2id` | R1b `enhfit` − `r2idfix` | R2 `enhfit` − `enhraw` | R3 `enhfitrgb` − `enhfit` |
|---|---|---|---|---|---|
| buu | +0.04 (+0.2×) | +1.02 (+3.5×) * | +0.98 (+3.5×) * | +0.50 (+1.4×) | −0.11 (−0.4×) |
| chair | −0.07 (−0.3×) | +1.04 (+5.2×) * | +1.11 (+4.2×) * | **−1.11 (−2.7×) *** | +1.03 (+3.3×) * |
| sofa | +0.35 (+1.2×) | +1.56 (+2.7×) * | +1.22 (+2.4×) * | +1.07 (+1.8×) | −0.77 (−0.8×) |
| bike | **−0.05 (−4.1×) *** | +0.02 (+2.0×) | +0.07 (+4.4×) * | **−0.74 (−9.4×) *** | −0.06 (−1.5×) |
| shrub | −0.05 (−2.4×) * | +1.43 (+57.8×) * | +1.49 (+47.5×) * | +0.00 (+0.0×) | +0.04 (+1.4×) |
| **pooled** | +0.04 (+0.8×) | **+1.02 (+13.4×) *** | **+0.97 (+16.1×) *** | −0.06 (−0.3×) | +0.02 (+0.1×) |
| pooled without shrub | +0.07 (+1.0×) | +0.91 (+9.7×) * | +0.84 (+11.3×) * | −0.07 (−0.3×) | +0.02 (+0.1×) |

Pooled, all four metrics:

| Comparison | bm PSNR | raw PSNR | SSIM | LPIPS |
|---|---|---|---|---|
| R0 `r2idfix` − `rung2id` | +0.04 (+0.8×) | +0.02 (+0.2×) | +0.0009 (+2.3×) * | −0.0029 (−1.7×) |
| R1 `enhfit` − `rung2id` | +1.02 (+13.4×) * | −0.21 (−2.0×) * | −0.0032 (−3.4×) * | −0.0315 (−10.8×) * |
| R1b `enhfit` − `r2idfix` | +0.97 (+16.1×) * | −0.23 (−2.5×) * | −0.0040 (−4.2×) * | −0.0285 (−9.9×) * |
| R2 `enhfit` − `enhraw` | −0.06 (−0.3×) | −0.02 (−0.2×) | +0.0044 (+4.4×) * | +0.0036 (+1.3×) |
| R3 `enhfitrgb` − `enhfit` | +0.02 (+0.1×) | +0.07 (+0.6×) | +0.0001 (+0.1×) | +0.0042 (+1.2×) |

Per scene, raw PSNR, SSIM and LPIPS are in `tables.md`. The pooled cell means of validation bm PSNR are:

| `rung2id` | `r2idfix` | `enhraw` | `enhfit` | `enhfitrgb` |
|---|---|---|---|---|
| 23.67 | 23.71 | 24.74 | 24.68 | 24.71 |

### R1 and R1b: the Zero-DCE target lifts the renders (mixed)

**The signals (R1):**
- **Help:** pooled bm PSNR +1.02 dB (+13.4×) and pooled LPIPS −0.0315 (−10.8×).
  - It is positive on every seed: +1.03, +1.14, +0.87 dB pooled.
  - It is real in every scene except bike (+0.02, 2.0×).
- **Harm 1:** none. No decision scene's bm PSNR falls.
- **Harm 2: pooled SSIM** −0.0032 (−3.4×). It comes from bike (−0.0311, −9.7×) and shrub (−0.0069), while buu and chair gain (+0.009 each). Without shrub it is still −0.0022 (−2.1×), so the verdict is "mixed" either way.

**Raw PSNR falls:** −0.21 dB pooled (2.0×, real), with chair −0.91 and bike −0.41.
- The loss is already in the targets. A4's raw PSNR of the targets drops from 20.52 to 19.60 in chair and from 16.99 to 16.20 in bike, with the same mean brightness.
- *Inferred:* Zero-DCE's tone shape differs from the GT's in a way that bm PSNR's single brightness scale removes and raw PSNR does not.

**R1b repeats R1 with both targets fixed:** +0.97 dB (+16.1×), LPIPS −0.0285 (−9.9×), and the same SSIM harm (−0.0040).
- It is positive on every seed (+0.93, +1.04, +0.94).
- So freezing the target accounts for only +0.04 dB of R1 (R0), and the gain is the target's content.

### R0: freezing our own target changes almost nothing ("hurts" by the rule)

- **Pooled:** bm PSNR +0.04 (+0.8×), SSIM +0.0009 (+2.3×, better), LPIPS −0.0029 (−1.7×).
- **The one harm is bike's bm PSNR,** −0.05 dB (−4.1×). It crosses 2× only because bike's seed noise is about 0.01 dB: `rung2id`'s three bike runs span 21.412–21.415.
- **Without shrub,** pooled LPIPS improves beyond 2× (−0.0042, −2.3×), and the reading would be "mixed".
- **Bike's hue error** rises by +2.41° (+3.2×), from 33.6° to 36.0°.
- *Inferred:* our evolving target during training is not what limits `rung2id` at 10k; its final target is. No scene moves by more than 0.35 dB (sofa +0.35, 1.2×).

### R2: the shared-curve projection does not help in renders (hurts)

- **Help:** none. Pooled bm PSNR −0.06 (−0.3×) and LPIPS +0.0036 (+1.3×). Pooled SSIM is better (+0.0044, +4.4×), but SSIM is not a help signal in the form.
- **Harm 1:** chair −1.11 dB (−2.7×) and bike −0.74 dB (−9.4×).
- **By seed,** pooled: −0.17, −0.17, +0.17.
- **The renders follow A4's per-view target differences, scene by scene** (Q2a, then R2):

  | | buu | chair | sofa | bike | shrub |
  |---|---|---|---|---|---|
  | Q2a, targets | +1.00 | −1.03 | +1.72 | −0.66 | +0.03 |
  | R2, renders | +0.50 | −1.11 | +1.07 | −0.74 | +0.00 |

  The losses carry through in full, and the gains reach the renders only about half.
- **Chair's loss is white balance:**
  - One per-channel curve cannot represent it (A4 Q3/Q4), while the raw output keeps it.
  - `enhfitrgb` gets it back (R3: chair +1.03 dB).
  - Chair's hue error tells the same story: `enhraw` 11.8° and `enhfitrgb` 12.2°, against `enhfit` 17.2° and `rung2id` 16.7°.
- **From pseudo-target to render** (pooled; pseudo-targets on the training views, validation on the test views, so the gap mixes target fidelity with novel-view generalisation):

  | Arm | pseudo-target bm | validation bm | validation − pseudo | target inconsistency, rel L1 (four decision scenes) |
  |---|---|---|---|---|
  | `rung2id` | 24.31 | 23.67 | −0.64 | 0.0636 |
  | `r2idfix` | 24.31 | 23.71 | −0.60 | 0.0636 |
  | `enhraw` | 24.81 | 24.74 | −0.08 | 0.0703 |
  | `enhfit` | 25.03 | 24.68 | −0.35 | 0.0627 |
  | `enhfitrgb` | 25.14 | 24.71 | −0.43 | 0.0621 |

  - The raw Zero-DCE target loses the least on the way to the renders. A4's ranking of the three Zero-DCE targets (`enhfitrgb` > `enhfit` > `enhraw`, 0.33 dB apart) disappears in the renders, where they are within 0.06 dB.
  - *Inferred:* multi-view 3DGS training already averages out part of the raw target's per-view errors. So the per-view gain from projecting onto the shared curve does not reach the renders, while its losses (white balance, bike) do.

**The targets' cross-view inconsistency** (`rel_l1_pseudo`, each target warped into its neighbours with the fixed `rung0` depth; lower is more consistent):

| Scene | GT | `rung2id` | `enhraw` | `enhfit` | `enhfitrgb` |
|---|---|---|---|---|---|
| buu | 0.0545 | 0.0824 | 0.0615 | 0.0496 | 0.0499 |
| chair | 0.0472 | 0.0460 | 0.0630 | 0.0564 | 0.0550 |
| sofa | 0.0334 | 0.0567 | 0.0552 | 0.0448 | 0.0442 |
| bike | 0.0489 | 0.0692 | 0.1014 | 0.0999 | 0.0994 |
| shrub | 0.1262 | 0.1699 | 0.2138 | 0.2155 | 0.2089 |

- **The fitted targets are more consistent than the raw ones** in buu, chair and sofa, and level in bike and shrub. This did not make the renders better (R2).
- **The measure is not pure consistency:** `enhfit`'s buu targets (0.0496) score below the GT's (0.0545). *Inferred:* rel L1 also responds to contrast and texture.
- **On LOM it is a weak test,** since exposure varies little across views (D 1.000–1.027).

### R3: per-channel curves recover chair, nothing else moves (no effect)

- **Chair:** +1.03 dB (+3.3×), LPIPS −0.0206 (−3.1×), hue −4.95°. This is A4's Q3 (+1.22 on the targets) carried into the renders.
- **No other scene** moves beyond 2× in bm PSNR. Sofa is −0.77 (−0.8×), with a seed sd of 1.19 dB for `enhfitrgb`.
- **Pooled:** +0.02 dB and LPIPS +0.0042 (+1.2×). No help and no harm, so the verdict is "no effect".
- The guess, "mixed (chair gains, others pay)", got chair right, but no other scene pays beyond 2×.

## 3. Bike's hue: every Zero-DCE target removes the flip

Bike, validation (mean ± seed sd; `tables.md`, per arm):

| Arm | hue error in saturated pixels (°) | bm PSNR | raw PSNR | SSIM | LPIPS |
|---|---|---|---|---|---|
| `rung2id` | 33.58 ± 0.47 | 21.41 ± 0.00 | 16.21 ± 0.03 | 0.7882 ± 0.0016 | 0.3021 ± 0.0059 |
| `r2idfix` | 35.99 ± 0.95 | 21.36 ± 0.02 | 16.19 ± 0.01 | 0.7913 ± 0.0013 | 0.2964 ± 0.0014 |
| `enhraw` | 9.27 ± 0.05 | 22.17 ± 0.11 | 15.98 ± 0.10 | 0.7551 ± 0.0023 | 0.2874 ± 0.0019 |
| `enhfit` | 8.13 ± 0.19 | 21.43 ± 0.01 | 15.80 ± 0.07 | 0.7571 ± 0.0042 | 0.2786 ± 0.0086 |
| `enhfitrgb` | 9.10 ± 0.09 | 21.37 ± 0.05 | 15.77 ± 0.07 | 0.7563 ± 0.0061 | 0.2878 ± 0.0042 |

- **The hue error falls by about three quarters:** `enhfit` − `rung2id` = −25.45° (−71.4×).
- **`enhfit` applies one shared curve per channel, exactly as `rung2id` does.** Only the curve's shape differs: it is fitted to Zero-DCE rather than our HE + γ target.
  - E5 showed that, with our curve, per-channel application causes the flip (luminance mode removed it with F, s and γ bit-identical).
  - E10 shows that the same per-channel application with Zero-DCE's curve does not flip.
  - *Inferred:* the flip needs both our target's curve shape and per-channel application.
  - That is below luminance mode's 9.6° (E5) and the half-blend's 16.9° (E7). It also comes without their buu costs: buu's bm PSNR gains +1.02 dB.
- **The cost in bike is structure,** not hue: SSIM −0.031 (−9.7×) and raw PSNR −0.41 (−7.9×). `enhraw` pays the same SSIM, so it comes from Zero-DCE's look in bike, not from the fit.
  - *Inferred, low confidence:* the anchor clips 4.4% of bike's channel values, and the compressed highlights may cost structure.
- **In the other scenes,** every Zero-DCE arm lowers the hue error in buu, sofa and shrub (by 0.7–4.0°). Chair improves only with per-channel colour (`enhraw` −4.85°, `enhfitrgb` −4.45°; `enhfit` +0.50°).

## 4. Against `detach` (exploratory)

The H1 rule for `enhfit` − `detach` (LOM; `tables.md`): 12 of 12 checks meet.
- **bm PSNR:** buu +1.53, chair +1.45, sofa +2.43, bike +0.12 dB, all beyond 2×.
- **SSIM** is better beyond 2× except in bike (−0.0067, −1.6×).
- **LPIPS** is lower in every scene, beyond 2× except in bike (−0.0124, −1.6×).

## 5. What E10 can and cannot show

**Can show:**
- **A better 2D target carries into the renders.** It must be anchored to our brightness without the GT. Then it lifts pooled bm PSNR by +1.02 dB and LPIPS by −0.032 over `rung2id` at 10k, on every seed.
  - R1b and R0 show that the gain is the target's content, not freezing it.
- **On LOM, fitting that target through one shared curve plus exposures keeps the gain but adds nothing to it.**
  - The fit uses 54–75 parameters per scene; `enhraw` uses a target image per view. The two are level pooled (−0.06 dB).
  - The fit loses chair's white balance and bike's raw-enhancer advantage. Three channel curves recover chair.
- **Bike's hue flip disappears** with Zero-DCE's curve, even under per-channel application.

**Cannot show:**
- **The consistency claim.** LOM's exposures vary little (D 1.000–1.027). That claim is where the shared-curve projection should matter, and testing it needs Zero-DCE run on the varying-exposure set's gained photos. That is future work.
- **Zero-DCE as published.** The targets are rescaled to `rung2id`'s brightness, and the anchor clips bike (4.4%) and shrub (21.7%). E10 tests Zero-DCE's tone shape and colour at our brightness.
- **Unsupervised in the same sense as ours.** Zero-DCE is a network trained beforehand on other photos (without reference images). This target brings in outside learning that our histogram target does not use.
- **The literature's "2D enhancement, then 3DGS" baseline.** In `enhraw`, our other losses stay on: the dark branch, L_spa and the (unused) curve loss.
- **Generality:** one enhancer, three seeds, five LOM scenes, 10k steps. The seeds mainly re-test the 3DGS randomness, since the targets are fixed.
- **A clean win:** pooled SSIM is worse (−0.003, from bike), and raw PSNR is worse (−0.21 dB, chair and bike, already in the targets).

## 6. What the final report says (future-work section)

- **The remaining error is in the target, and a better target moves the renders** (post hoc pilot, exploratory).
  - Replacing our histogram-equalised pseudo-target with LOM's Zero-DCE output, anchored to our brightness without the GT, improves pooled bm PSNR by +1.02 dB (13×; +0.91 without shrub) and LPIPS by −0.032 at 10k.
  - The pre-registered verdict is "mixed": pooled SSIM drops by 0.003, from bike.
  - Bike's hue error falls from 33.6° to 8.1°.
- **The shared curve is not yet shown to add anything on top of a good 2D target.**
  - Fitted through one shared curve plus exposures, the target keeps the gain with 54–75 parameters per scene. But it is level with the raw enhancer output pooled and loses chair (white balance) and bike: pre-registered "hurts".
  - Per-channel curves recover chair.
  - The case for the shared curve is exposure consistency across views, which LOM barely exercises.
- **Next experiment:** run Zero-DCE on the varying-exposure set's photos and repeat `enhraw` against `enhfit` there. H2's ±1 and ±2 stop sets are the natural place.
- **Framing:**
  - Our method's pseudo-target comes from the photos' histograms alone.
  - A pretrained enhancer brings outside learning, so the comparison measures how much a learned prior is worth, not a flaw in the curve model.
  - It agrees with A3: with perfect targets, one curve plus exposures is within 0.21 dB of a free curve per view.

## 7. Next

- **Protected:** `results/enhfit/summary_e10/` and this file (rule 6, the `ask` list and `protected.FINISHED`).
- **CLAUDE.md:** the A4/E10 bullet gains E10's verdicts; the docs index gains this file.
- **Wei:** a short update (draft in the git-ignored `wei_drafts/`).
- **No more runs:** the experiments freeze today (7 Dec). The varying-set follow-up stays future work.
