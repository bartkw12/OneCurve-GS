# A4+ step 1 results: LOM's other enhancers as targets

Written 2026-12-09 (M7), from the protected summary [`results/enhfit/summary_more/`](../results/enhfit/summary_more/tables.md). The step ran on 2026-12-07 (log, "A4+ step 1 results").

- **Status:** post hoc and exploratory, on the CPU. It decides nothing and changes no default; H1–H4, A4 and E10 keep their verdicts.
- **Logged in advance:** the readings and guesses (log, 2026-12-07, "A4+ step 1: readings and guesses", committed before the run).
- **Plan:** the A4/E10 pilot, [`A4_enhancer_target_plan.md`](A4_enhancer_target_plan.md). Its steps 2–6 are deferred: a 2025/2026 enhancer, its E10 arms, and a varying-exposure arm.

## What was done

- **The question:** does a newer enhancer make a better target?
- **The script:** [`enhancer_fit_more.py`](../examples/enhancer_fit_more.py) ran A4's pipeline, unchanged, on the three LOM enhancers that A4 had not fitted: IAT (BMVC 2022), LLVE (CVPR 2021) and RetinexNet (BMVC 2018). Zero-DCE was refitted as a reproduction check.
- **The pipeline:**
  - each enhancer's output T is anchored linearly to `rung2id`'s brightness, without the ground truth (T_a);
  - it is then fitted through our curve classes;
  - every fit is scored as a pseudo-target against the GT.
- **Checks:** all pass.
  - The Zero-DCE, GT, `actual` and gray-world scores equal A4's summary (max Δ 0.0000 dB).
  - The imported scripts are unchanged.

## Results (pooled pseudo-target bm PSNR over the five scenes; `actual`, `rung2id`'s own targets, is 24.31)

| Enhancer (year) | Raw T | One curve + exposure fitted to T_a | Q1: against `actual` | S1: against Zero-DCE | Q2a: fit − raw T_a | Q2b: one curve − per-view curves |
|---|---|---|---|---|---|---|
| Zero-DCE (2020; A4) | 25.18 | 25.03 | +0.72 beats | 0 | +0.21 level | +0.01 level |
| IAT (2022) | 21.79 | 22.13 | −2.18 **worse** | −2.90 **worse** | +0.60 **beats** | +0.38 level |
| LLVE (2021) | 20.83 | 20.69 | −3.62 **worse** | −4.34 **worse** | −0.11 level | +0.00 level |
| RetinexNet (2018) | 18.54 | 20.18 | −4.13 **worse** | −4.85 **worse** | +1.66 **beats** | +0.11 level |

±0.5 dB decides "beats", "worse" and "level". Q3 (per-channel curves carry chair's colour gain) reads "does not" for all three.

## The guesses, logged before the run

- **Matched:**
  - Q1: all three worse (IAT −2.18 against the guessed −2.0, LLVE −3.62 against −3.0, RetinexNet −4.13 against −5.5);
  - S1: all three worse;
  - Q2b, Q3 and S2 (no monotone relation with the publication year).
- **Missed:**
  - Q2a for IAT (guessed level; it reads beats);
  - S3 (LLVE has the smallest drift in no scene).

## Post hoc observation (not pre-registered)

- **The pattern:** across all 30 enhancer × scene cells, the five with the largest drift D (1.12–3.18) are exactly the five where one shared curve plus exposure scores above per-view curves against the GT (Q2b +0.11 to +1.64). D measures how far an enhancer's per-view outputs are from one curve plus exposure; these five are IAT in sofa, chair and bike, and RetinexNet and MBLLEN in sofa.
- **The rest:** in the other 25 cells, Q2b averages −0.01.
- **Reading:** where a 2D enhancer is inconsistent across views, the shared curve brings its target closer to the truth. That is the shared curve's consistency argument in miniature.

## What the report says (future work)

- **No age effect on LOM.** A newer enhancer is not a better target. The three 2021–2022 outputs score 2.9–4.9 dB below Zero-DCE through our curve.
- **The limitation:** each score reflects the checkpoint LOM's authors ran on these photos, not the method at its best. LOM's newest enhancer is from 2022.
- **The real test** would be a modern enhancer on the varying-exposure set, where exposure consistency matters (deferred steps 2–6).
