# M6b results: Rung 3b (anchored zone targets, `rung3b`, with a tied control `rung3bt`)

Written 2026-12-02 by Claude Code for Bart, and as source material for the final report and the next update to Wei.
- **Plan:** `M6b_rung3b_plan.md`.
- **Pre-registration:** the readings were pre-registered in `docs/RESEARCH_LOG.md` before any M6b code or run ("M6b step 1", 2026-12-02, commit `8928c33`). The 4.4 predictions were fixed before the batch ("M6b step 3"). The analysis checks the predictions file's sha256 (`80a23e91…af0787`) and found it unchanged.
- **Labels:** every number is *measured* unless marked *inferred* or *post hoc*.
- **Statistics:**
  - Pairs are matched by seed (0–2). Noise = sqrt(mean of the two arms' seed variances); an effect is real above 2× noise (*).
  - The interaction's noise is sqrt(half the sum of the four arms' seed variances), as pre-registered.
  - Pooled = the mean over the five scenes per seed, checked against pooled without shrub. Shrub never decides.
- **bm PSNR** = brightness-matched PSNR.
- **Results folders:** `results/rung3b/summary/` (`tables.md`, `numbers.json`, `cells.csv`, `effects.csv`, five figures), plus the exploratory `results/rung3b/summary_h1/` and `results/overexp/summary_m6b/`.

**What M6b changes:**
- **The question:** M6's two zone curves lost 3.5 dB. Its post hoc explanation was that the zone-wise histogram-equalisation targets flatten the lit/shadow contrast. M6b tests that explanation causally.
- **Anchored targets (`rung3b`, `--rung3_target anchored`):**
  - each zone's target is raised to a power, T*_m = T_m^β_m;
  - β_m is chosen per view so that the zone's mean target brightness equals the global target's mean over the same zone (plan 2.1);
  - so the targets keep the global target's lit/shadow allocation, while each zone keeps its own equalised shape.
  - β is photo-only and fixed per view: shadow 1.70–3.00, lit 0.35–0.61 (scene medians, LOM).
- **Tied control (`rung3bt`, `--rung3_curves tied`):** the same anchored targets and loss, but one shared curve for both zones.
- **The 2×2:** M6b reuses two existing arms, `rung2id` and `rung3`.
  - **`rung2id`** behaves as tied curves with M6's zone targets (same gradients: the share-weighted zone targets add up to the global target exactly).
  - **`rung3`** is free curves with M6's zone targets.

| | tied curves | free curves (locality) |
|---|---|---|
| **zone targets** (M6's) | `rung2id` | `rung3` |
| **anchored targets** | `rung3bt` (new) | `rung3b` (new) |

- **L_z** = `rung3` − `rung2id`: locality with the zone allocation (M6's effect).
- **L_a** = `rung3b` − `rung3bt`: locality with the global allocation kept (**H4b**).
- **A** = `rung3bt` − `rung2id`: the anchored targets' shift of the average target, with no locality.
- **H4c:** R′ = 1 − L_a/L_z, with the interaction I = L_a − L_z.
- **Unchanged from M6:** identity init, detached curves, free s_k, M6's fixed zone weights, one shared γ, 10k steps, the same learning rates.
- **Curve parameters:** 2K + N + 1 = 87–108 per scene (`rung3b`), and K + N + 1 = 55–76 (`rung3bt`, the same as `rung2id`).

## Verdicts at a glance

| Question | Pre-registered verdict | Headline | Source |
|---|---|---|---|
| **H4c** (plan 4.2): does M6's loss come from the brightness allocation of its zone targets? | **Explained** (predicted: explained) | I = +3.81 dB on LOM (+31.7×) and +3.64 dB on the varying set (+27.8×); R′ = 1.10 and 1.00 (bar 0.75). With the allocation anchored, letting the curves separate costs nothing pooled | `results/rung3b/summary/` |
| **H4b** (plan 4.1): with anchored targets, does letting the curves separate change quality? | **Mixed** | Helps: LOM pooled bm PSNR +0.35 dB (+3.8×), pooled LPIPS better on both sets. One harm, just past the bar: varying-set sofa −0.76 dB (−2.1×) | same |
| Bike's hue (4.3) | **No fix** | L_a −0.31° (LOM), −0.58° (varying), both within noise | same |
| Mechanism check (4.4) | **As predicted** | saturation ratio up in buu, chair and sofa, as the photo-only preview predicted | same |
| Reported: `rung3b` − `rung2id` (the practical comparison) | "hurts" by M6's signals | level on LOM bm PSNR (−0.00), −0.29 dB (−2.6×) on the varying set; raw PSNR, SSIM, LPIPS worse; chair the exception (+1.53 dB LOM) | same |
| Exploratory: H1 rule, `rung3b` − `detach`, LOM | 12 of 12 checks meet | pooled +0.41 dB (+8.6×) | `results/rung3b/summary_h1/` |
| Exploratory: overexposure | `rung3b` − `rung2id` −0.81 dB (−10.7×); H1 rule 1 of 12 | M6's +0.56 dB there does not survive the anchoring | `results/rung3b/summary/`, `results/overexp/summary_m6b/` |

**Scope:**
- **Runs:** 75 training runs: `rung3b` and `rung3bt` on LOM and the varying set, and `rung3b` on `over_exp`, seeds 0–2. All were `ok` and all were re-scored against `results/rung0/<scene>_baseline_seed0`.
- **Code:** training at commit `a1b7b03`. The analysis is `rung2_ablation.py --mode rung3b`, at commit `9e75bc6` plus one later cosmetic figure-label edit (log, "M6b results").
- **Comparison runs:**
  - `rung2id`: LOM (M3 head-start, `results/rung2/`), the varying set (M5 E1), `over_exp` (M5 E6);
  - `rung3`: M6's runs on all three sets;
  - `detach`: the context arm.
- **Tests before the batch** (log, "M6b step 2" and "step 3"):
  - unit tests plus the CUDA check;
  - the default `rung3` and `rung2id` paths are unchanged (curve side bit-identical to M6's and E5's smokes);
  - smokes on all three sets;
  - the preview passed its stop rule and manipulation check;
  - `--selftest` gives exactly 0.
- **Built-in checks after the batch:** pass.
  - L_z equals M6's protected summary exactly (max |Δ| 0).
  - β is identical across seeds and both anchored arms.
  - The curve losses at 10k are within 2% of the preview's replay (buu 0.00801 against 0.00814; chair 0.00646 against 0.00644).
- **Run time:** 3.95–5.19 min per run without shrub on LOM and the varying set (shrub up to 6.84); `over_exp` up to 5.51 without shrub (shrub up to 8.93). That is about 0.3–0.5 min more than `rung2id`.

---

## 1. H4c: explained. M6's loss comes from the zone targets' allocation

The 2×2 on bm PSNR, paired by seed (`tables.md`, "H4c" section):

| Set | Scene | L_z (M6) | L_a (H4b) | A | I = L_a − L_z | R′ |
|---|---|---|---|---|---|---|
| LOM | buu | −4.88 (−22.0×) * | +0.70 (+4.7×) * | −1.12 (−6.0×) * | +5.57 (+20.9×) * | 1.14 |
| LOM | chair | −3.61 (−15.6×) * | +0.81 (+3.1×) * | +0.72 (+2.6×) * | +4.42 (+12.6×) * | 1.23 |
| LOM | sofa | −7.69 (−17.8×) * | +0.21 (+0.4×) | −1.30 (−2.2×) * | +7.90 (+11.5×) * | 1.03 |
| LOM | bike | −0.70 (−9.0×) * | +0.06 (+0.8×) | −0.08 (−2.7×) * | +0.75 (+6.9×) * | 1.09 |
| LOM | shrub | −0.40 (−31.8×) * | −0.01 (−0.4×) | −0.00 (−0.1×) | +0.39 (+13.2×) * | 0.97 |
| LOM | **pooled** | **−3.45 (−45.1×) *** | **+0.35 (+3.8×) *** | **−0.36 (−3.4×) *** | **+3.81 (+31.7×) *** | **1.10** |
| varying | buu | −4.45 (−13.6×) * | +0.29 (+1.6×) | −0.67 (−2.5×) * | +4.74 (+12.7×) * | 1.07 |
| varying | chair | −4.03 (−20.0×) * | +0.53 (+3.1×) * | +0.47 (+1.9×) | +4.56 (+17.1×) * | 1.13 |
| varying | sofa | −8.40 (−14.0×) * | −0.76 (−2.1×) * | −1.18 (−2.4×) * | +7.64 (+10.9×) * | 0.91 |
| varying | bike | −0.92 (−12.3×) * | −0.05 (−1.1×) | −0.04 (−1.1×) | +0.87 (+10.0×) * | 0.95 |
| varying | shrub | −0.39 (−11.5×) * | −0.02 (−0.8×) | +0.00 (+0.1×) | +0.36 (+8.0×) * | 0.94 |
| varying | **pooled** | **−3.64 (−31.2×) *** | **−0.00 (−0.0×)** | **−0.28 (−2.7×) *** | **+3.64 (+27.8×) *** | **1.00** |

- **The interaction's four-arm noise** is 0.120 dB (LOM) and 0.131 dB (varying), pooled.
- **Without shrub:** R′ is 1.105 (LOM) and 1.001 (varying); I is +4.66 and +4.46.
- **R (the first draft's measure),** (`rung3b` − `rung3`)/(`rung2id` − `rung3`), is 1.00 (LOM) and 0.92 (varying).

**What the numbers show:**
- **The interaction is real in every scene on both sets** (+0.36 to +7.90 dB). It is largest where M6 lost most: sofa, buu, chair.
- **R′ is at least 0.91 in every scene, and about 1 pooled.** So with the allocation anchored, letting the curves separate removes essentially all of M6's loss. On LOM it gains a little (R′ > 1).
- **The interaction is real on every metric pooled** (raw PSNR +2.26 dB, SSIM +0.025, LPIPS −0.018 on LOM; similar on the varying set). So the result does not depend on brightness matching.

**Pre-registered verdict (plan 4.2): explained.** On both sets, I > 2× noise and R′ ≥ 0.75, with and without shrub. This was the logged prediction.

**What this means (plan 4.6):**
- M6's loss comes from its zone targets' brightness allocation: every zone was equalised toward the same mean of about 0.45, which flattens the lit/shadow contrast.
- It does not come from letting the curves separate as such.
- The test anchors this one target family. Section 8 states what that does and does not cover.

## 2. H4b: mixed. Locality with the global allocation kept

L_a = `rung3b` − `rung3bt`, paired by seed (`tables.md`, "2×2 contrasts"):

| Scene | Set | bm PSNR | raw PSNR | SSIM | LPIPS | pseudo bm PSNR |
|---|---|---|---|---|---|---|
| buu | LOM | +0.70 (+4.7×) * | +0.97 * | +0.0057 * | −0.0020 (−0.4×) | +0.42 |
| buu | varying | +0.29 (+1.6×) | +0.69 (+1.5×) | +0.0076 (+2.0×) * | −0.0058 (−1.7×) | +0.25 |
| chair | LOM | +0.81 (+3.1×) * | +1.30 * | +0.0038 * | −0.0130 (−3.3×) * | +0.64 |
| chair | varying | +0.53 (+3.1×) * | +1.20 * | +0.0021 * | −0.0088 (−2.1×) * | +0.66 |
| sofa | LOM | +0.21 (+0.4×) | +1.38 * | +0.0014 | −0.0216 (−4.1×) * | −0.77 |
| sofa | varying | **−0.76 (−2.1×) *** | +1.15 * | −0.0046 (−2.5×) * | −0.0129 (−1.6×) | −0.95 |
| bike | LOM | +0.06 (+0.8×) | +0.38 * | +0.0035 * | −0.0089 (−1.0×) | +0.05 |
| bike | varying | −0.05 (−1.1×) | +0.16 (+1.8×) | +0.0022 | −0.0004 | +0.03 |
| shrub | LOM | −0.01 (−0.4×) | +0.07 * | +0.0038 * | −0.0005 | −0.02 |
| shrub | varying | −0.02 (−0.8×) | +0.06 | +0.0019 | −0.0014 | −0.03 |
| **pooled** | LOM | **+0.35 (+3.8×) *** | +0.82 (+13.1×) * | +0.0036 (+7.7×) * | **−0.0092 (−4.2×) *** | +0.06 |
| **pooled** | varying | −0.00 (−0.0×) | +0.65 (+5.8×) * | +0.0018 (+1.1×) | **−0.0059 (−5.1×) *** | −0.01 |
| pooled without shrub | LOM | +0.44 (+3.7×) * | +1.01 * | +0.0036 * | −0.0114 (−4.0×) * | +0.08 |
| pooled without shrub | varying | +0.00 (+0.0×) | +0.80 * | +0.0018 | −0.0070 (−3.7×) * | −0.00 |

**Pre-registered verdict (plan 4.1): mixed.**
- **Help signals:** LOM pooled bm PSNR +0.35 (+3.8×); pooled LPIPS −0.0092 (LOM, −4.2×) and −0.0059 (varying, −5.1×). All three hold without shrub.
- **Harm 1** (any decision scene's bm PSNR below −2× noise) fires once: varying-set sofa, −0.76 dB at −2.1×.
  - **It is just past the bar.** The paired seeds give −0.20, −1.37 and −0.69 dB.
  - **It is not only 3DGS noise.** Sofa's pseudo-targets, which are deterministic, also get worse under L_a on both sets (−0.77 and −0.95 dB pseudo bm PSNR). On LOM the validation change (+0.21) stays within noise; `rung3bt`'s LOM seed sd there is 0.72 dB.
- **Harm 2** (pooled bm PSNR down or LPIPS up): does not fire.
- **Harm 3** (consistency): +6.1%, limit +20% (section 6). Does not fire.
- **Harm 4** (exposure handling): leak 0.008, slope −1.005 (section 6). Does not fire.

**What the numbers show:**
- **Raw PSNR rises in every scene on both sets,** beyond 2× in 7 of 10 (pooled +0.82 dB on LOM, +0.65 on the varying set). The separated curves bring the overall brightness closer to the GT than the tied curve does under the same targets (*inferred* from raw against bm PSNR).
- **The bm PSNR gain is concentrated in buu and chair.** Bike and shrub barely move: their curves split by only 0.05 and 0.03 (section 4).
- **Validation follows the pseudo-targets** in sign in 8 of 10 scene-set cells. The two exceptions are within noise (LOM sofa +0.21 at 0.4×; varying-set bike −0.05 at −1.1×).
- **Plan 4.6:** a "helps" would have been reported as a finding about local tone with a contrast-keeping target, not as a new default. A "mixed" is reported with both parts and their sizes, as above.

## 3. What anchoring costs: the shifted average target (A), and `rung3b` against `rung2id`

Pooled validation, mean ± sd over seeds (`tables.md`, "Validation and extras per arm"):

| Arm | LOM bm PSNR | LOM raw PSNR | LOM LPIPS | varying bm PSNR | varying raw PSNR | varying LPIPS |
|---|---|---|---|---|---|---|
| `rung2id` | 23.67 ± 0.07 | 18.49 ± 0.12 | 0.2634 | 23.71 ± 0.14 | 18.57 ± 0.10 | 0.2623 |
| `rung3bt` | 23.31 ± 0.13 | 16.87 ± 0.05 | 0.2780 | 23.43 ± 0.05 | 17.01 ± 0.11 | 0.2768 |
| `rung3b` | 23.66 ± 0.01 | 17.69 ± 0.07 | 0.2688 | 23.43 ± 0.07 | 17.66 ± 0.11 | 0.2709 |
| `rung3` (M6) | 20.21 ± 0.08 | 17.05 ± 0.10 | 0.2723 | 20.07 ± 0.09 | 16.93 ± 0.11 | 0.2804 |
| `detach` (context) | 23.25 ± 0.07 | 18.33 ± 0.02 | 0.2704 | 21.03 ± 0.72 | 16.87 ± 1.15 | 0.3064 |

- **A (the target shift alone) costs, pooled:**
  - bm PSNR −0.36 (LOM, −3.4×) and −0.28 (varying, −2.7×);
  - raw PSNR −1.62 and −1.56;
  - LPIPS +0.0145 on both sets.
  - Step 0 found the cause: the anchored zone targets no longer add up to the global target. Their share-weighted mean rises up to 0.09–0.16 above it in the decision scenes (median over views of the per-view maximum). So even one tied curve moves (max |F_rung3bt − F_rung2id| 0.029–0.082).
- **A varies by scene:** buu −1.12 and sofa −1.30 on LOM, but chair +0.72 (+2.6×). Chair is the only decision scene where the shifted target helps.
- **`rung3b` − `rung2id`** (reported, not decided; M6's signals read "hurts"):
  - LOM: bm PSNR −0.00 (−0.1×); raw PSNR −0.80 (−8.1×), SSIM −0.0059 (−15.1×), LPIPS +0.0053 (+3.4×).
  - Varying: bm PSNR −0.29 (−2.6×), raw −0.91, SSIM −0.0087, LPIPS +0.0087, all beyond 2×.
  - Per scene on LOM: buu −0.43 *, chair **+1.53 (+7.8×) ***, sofa −1.09 *, bike −0.02, shrub −0.01. Chair also gains on the varying set (+1.00, +4.8×).
- **In short:** anchoring buys back M6's 3.5 dB, but the anchored targets' average is itself slightly worse than the global target. Locality then recovers about that much on LOM and nothing on the varying set. So Rung 3b ends level with `rung2id` on LOM and below it on the varying set, and its raw PSNR is lower on both.

## 4. Curves, split and contrast

**Lit/shadow brightness ratio of the pseudo-targets** (photo-only previews, LOM; GT ratios from `M6_results.md` section 2, *post hoc*, no GT read in M6b):

| Scene | photo | GT | `rung2id` | `rung3` (M6) | `rung3bt` | `rung3b` | split `rung3` / `rung3b` |
|---|---|---|---|---|---|---|---|
| buu | 2.066 | 1.56 | 1.544 | 1.231 | 1.550 | 1.504 | 0.386 / 0.161 |
| chair | 2.319 | 1.70 | 1.568 | 1.267 | 1.678 | 1.622 | 0.344 / 0.107 |
| sofa | 2.268 | 1.59 | 1.558 | 1.238 | 1.595 | 1.516 | 0.375 / 0.156 |
| bike | 1.719 | 1.33 | 1.292 | 1.124 | 1.288 | 1.279 | 0.175 / 0.049 |
| shrub | 1.850 | 1.56 | 1.280 | 1.132 | 1.283 | 1.276 | 0.171 / 0.033 |

- **The anchoring restores the contrast.** `rung3b`'s ratio is within 0.055 of `rung2id`'s in every scene, against M6's drop of 0.15–0.32.
- **Chair's contrast moves toward its GT** (1.568 → 1.622 in `rung3b` and 1.678 in `rung3bt`; GT 1.70). Chair is the scene where the anchoring helps (section 3; *post hoc*).
- **The ratio alone does not predict quality.** Sofa's `rung3bt` ratio (1.595) is closer to its GT (1.59) than `rung2id`'s (1.558), yet `rung3bt` loses 1.30 dB in sofa (*post hoc*).
- **Split** (max |F_sh − F_lit|): `rung3b`'s split is 28–42% of M6's in the decision scenes (bike 0.049), as step 0 measured. Both sets agree within 0.01.
- **Curves** (×255 at grid levels 1–64; `tables.md`, "Curves"):
  - The power keeps each zone's target saturating just above that zone's range (step 0's "New 2"). So `rung3b`'s shadow curve rises earlier than `rung2id`'s in the mid-dark: buu F_sh(32) 214.7 against 187.6; sofa F_sh(16) 185.2 against 152.7.
  - Its lit curve lifts the deepest levels slightly more (buu F_lit(2) 57.1 against 52.2).
  - Figure: `figures/curves_lom_m6b.png`.
- **γ:** shared by both curves. It moves a little against `rung2id` (buu 0.155 against 0.165, sofa 0.125 against 0.137), and agrees between `rung3b` and `rung3bt` within 0.0002.

## 5. Bike's hue (4.3) and the mechanism check (4.4)

- **Bike's hue: no fix.**
  - L_a: −0.31° on LOM (−0.1×), −0.58° on the varying set (−0.1×). Bike's LOM hue error is 35.0° (`rung3b`) against 35.3° (`rung3bt`) and 33.6° (`rung2id`).
  - Reported: `rung3b` − `rung3` is +11.6° (+4.4×). M6's hue gain in bike (33.6° → 23.4°) disappears with the anchored targets, together with its contrast loss.
  - This was the *inferred* likely outcome in plan 4.3: 3b is not built to fix the hue.
- **4.4: as predicted.** The preview predicted a rise in validation saturation (`rung3b` against `rung3bt`) in three scenes. Bike had no prediction (preview Δ −0.001; hue drift −0.34°, below the 1° minimum).

| Check | preview Δ | predicted | LOM validation sat ratio, `rung3b` − `rung3bt` | result |
|---|---|---|---|---|
| buu saturation | +0.039 | up | +0.108 (+38.5×) * | holds |
| chair saturation | +0.030 | up | +0.057 (+12.8×) * | holds |
| sofa saturation | +0.036 | up | +0.113 (+6.8×) * | holds |

- With M6, this is the second design in which validation colour moved as the photo-only preview predicted. Figure: `figures/saturation_predicted_vs_measured_m6b.png`.

## 6. Exposure handling and cross-view consistency are kept

- **Exposure (varying set, harm 4):**
  - `rung3b`'s pooled leak is 0.008 (limit 0.1) and its s_k slope on u_k −1.005 (range −1.1 to −0.9), as for `rung2id` (0.009, −1.004) and `rung3bt` (0.008, −1.006).
  - The exposures move a little: max |s − s_rung2id| at the same seed is 0.016 stops pooled (`rung3b`) and 0.021 (`rung3bt`) on LOM, against `rung3`'s 0.018.
- **Consistency (LOM, harm 3):** cross-view pseudo-target inconsistency (`rel_l1_pseudo`), `rung3b` against `rung3bt`.

| | buu | chair | sofa | bike | decision-scene mean | shrub (reported) |
|---|---|---|---|---|---|---|
| L_a (decides) | +2.9% | +7.6% | +11.6% | +2.3% | **+6.1%** (limit +20%) | +0.7% |
| L_z (M6) | −0.9% | +31.0% | +27.0% | +8.4% | +16.4% | +4.8% |
| `rung3b` − `rung2id` | +13.9% | +15.4% | +8.1% | +1.3% | +9.7% | +1.4% |

## 7. Against `detach`, and overexposure (exploratory)

- **H1 rule, `rung3b` − `detach` on LOM** (`results/rung3b/summary_h1/`): 12 of 12 checks meet; pooled bm PSNR +0.41 (+8.6×). It changes neither H1 nor H1b.
- **Varying set:** `rung3b` − `detach` +2.40 dB pooled (+4.7×). Most of `rung2id`'s margin there (+2.68 dB, from section 3's pooled means) is kept.
- **Overexposure** (`over_exp`, `rung3b` only, no tied control; pooled bm PSNR):

| Arm | pooled bm PSNR | without shrub |
|---|---|---|
| `detach` | 20.75 ± 0.10 | 20.52 |
| `rung3` (M6) | 20.11 ± 0.10 | 19.72 |
| `rung2id` | 19.55 ± 0.04 | 19.04 |
| `rung3b` | 18.74 ± 0.10 | 18.05 |

- `rung3b` − `rung2id` is −0.81 (−10.7×) and `rung3b` − `rung3` −1.38 (−13.8×). Buu, chair and bike all lose beyond 2× against both.
- The H1 rule against `detach` meets 1 of 12 checks (`results/overexp/summary_m6b/`).
- **Reading (*inferred*; plan 4.5):**
  - M6's +0.56 dB on `over_exp` does not survive the anchoring.
  - That gain came with the flattened zone contrast, which may suit overexposed views, where compressing the lit zone is closer to the GT.
  - Without a tied control on `over_exp`, the change is not attributed to locality.

## 8. With A3, the oracle error budget (context; A3 decides nothing)

- **Headroom:** A3's O-R3 − O-R2 (two-zone locality with perfect targets) is +0.30 dB pooled and at most +0.62 dB (chair).
  - Under the anchored targets, locality's pseudo-target gain (L_a) is +0.06 pooled and +0.64 in chair, so it stays within that order of size.
  - The two measure different things: A3 uses perfect targets, while L_a compares two imperfect ones (*inferred*).
- **Target cost within Rung 3's class:** `rung3b`'s pseudo-targets sit 2.92 dB below O-R3 (26.90 − 23.98, pooled bm). M6's `rung3` sat 6.68 dB below, and `rung2id` sits 2.28 dB below its own class's oracle (O-R2).
  - The anchoring removes most of the zone targets' extra cost, but not all of it.
  - Both scores come from the same scorer: A3 reproduces the re-score to 0.0000 dB.
- **Chair** is the scene with the largest two-zone headroom in A3 and the clearest colour shift (A3's P5). It is also the only decision scene where the anchored targets help (A +0.72, `rung3b` − `rung2id` +1.53). This is *post hoc* and from one scene, so it is noted, not interpreted.

## 9. What M6b can and cannot show (from plan section 5)

**Can show:**
- M6's 3.5 dB loss comes from the zone targets' brightness allocation, with the average target held fixed by the 2×2 (H4c, explained on both sets).
- With anchored targets, letting the curves separate changes quality only a little: a mixed result, +0.35 dB on LOM, level on the varying set.
- The design keeps Rung 2's exposure handling and the consistency limit.

**Cannot show:**
- **Other target families.** H4c tests this anchoring: a power per zone, matching the zone mean. The power also bends the within-zone shape and keeps each zone's target saturating just above its own range. Another contrast-keeping target could behave differently.
- **A weaker local model.** `rung3b`'s split is 28–42% of M6's, so H4b tests a milder locality than M6 did. A3 bounds what any two-zone model of this class could gain with perfect targets (+0.30 dB pooled).
- **The tied control is not a candidate.** `rung3bt` isolates the average-target shift, and its quality is reported, not interpreted.
- **One configuration.** M = 2, a 16-px block, the 25th/75th-percentile centres, one shared γ and the zone-mean anchor were fixed in advance and not tuned.
- **Not tested:** learned or attached weights.
- **Two measures of contrast.** The anchor uses the grey histogram; the lit/shadow ratio is measured on the per-channel pseudo-targets.
- **Generality and seeds:** five LOM scenes, and the varying set has the same scenes and GT. Seeds re-test mainly the 3DGS randomness: β and the weights do not depend on the seed.
- **`over_exp` has no tied control.**

## 10. What the final report says

- **M6's explanation passes a pre-registered causal test (H4c: explained).**
  - **The test:** anchor each zone's target to the global target's mean brightness, in a 2×2 with tied-curve controls.
  - **Result:** letting the curves separate then costs nothing (R′ = 1.10 on LOM and 1.00 on the varying set; interaction +3.8 and +3.6 dB, more than 27× noise).
  - **So:** the local model lost because zone-wise histogram equalisation flattened the lit/shadow contrast, not because local curves are wrong as such.
- **Local curves still do not beat one global curve (H4b: mixed).**
  - With the contrast kept, separation adds +0.35 dB on LOM (mostly buu and chair) and nothing on the varying set, with one marginal harm (sofa, −2.1×).
  - Against the base `rung2id`, Rung 3b is level on LOM and 0.29 dB worse on the varying set, with lower raw PSNR on both.
  - The anchored targets' own average shift costs about what locality recovers.
- **Together with A3** (one curve plus exposure is within 0.21 dB of per-view curves with perfect targets; two-zone headroom is +0.30 dB): under this unsupervised prior, one global curve with per-view exposure is not the bottleneck. The remaining error lies in the target.
- **Kept:** exposure handling (leak 0.008, slope −1.005) and the consistency limit.
- **No default changes.** The report's model stays Rung 2: H1 on `cdf` (not supported) and H1b on `rung2id` (supported), side by side. Rung 3 is reported as a pre-registered negative result (M6) with its cause confirmed (M6b).
- **Overexposure (exploratory):** the anchored model is worse than both `rung2id` and M6 there. Overexposure stays a stated limitation.

## 11. Next

- **Protect the M6b outputs** (`results/rung3b/summary/`, `results/rung3b/summary_h1/`, `results/overexp/summary_m6b/`, this file): rule 6, the `ask` list and `protected.FINISHED`.
- **Send Wei** the M6b and A3 headlines (draft in the git-ignored `wei_drafts/` on request).
- **The GPU is free** for the other plan's work (E7, E8, V1) before the freeze on Mon 7 Dec.
- **M7:** final tables and figures for the report (due as a PDF on 18 Dec).
