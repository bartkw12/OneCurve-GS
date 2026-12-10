# A3 results: the oracle error budget

Written 2026-12-09 (M7), from the protected summary [`results/oracle/summary/`](../results/oracle/summary/tables.md). A3 ran on 2026-12-02 (log, "A3 results"). Plan: [`A3_oracle_budget_plan.md`](A3_oracle_budget_plan.md).

- **Status:** A3 decides nothing (plan section 4). It says where the remaining error lies.
- **Predictions:** P1–P5 were logged before any A3 code or run (log, 2026-12-02, "A3 predictions").
- **Determinism:** the fits are deterministic least squares, so there is no seed noise. Each prediction simply holds or fails.

## What was done

- **The fits:** each curve-model class was fitted by least squares to the LOM training views' ground truth, on exact per-level statistics at full resolution. That gives each class its best possible pseudo-targets ("oracle": perfect targets). Each fit was then scored the way the runs' own pseudo-targets are scored.
- **Next to them:**
  - `actual`, `rung2id`'s own pseudo-targets (histogram equalisation with the γ prior);
  - LOM's six 2D enhancers, scored per view, with no 3D consistency.
- **The classes:**
  - **O-R2:** one shared curve plus one exposure per view (Rung 2's class);
  - **O-view:** a free curve per view;
  - **O-R3:** two zone curves (Rung 3's class);
  - **O-RGB:** a curve per channel;
  - **O-lum:** a curve on luminance.

## Pseudo-target bm PSNR against the ground truth (dB)

| Class | buu | chair | sofa | bike | shrub | pooled | without shrub |
|---|---|---|---|---|---|---|---|
| O-R2, one curve + exposure | 30.66 | 25.35 | 31.82 | 24.11 | 21.03 | 26.59 | 27.98 |
| O-view, a curve per view | 30.87 | 25.41 | 31.88 | 24.12 | 21.06 | 26.67 | 28.07 |
| O-R3, two zone curves | 31.15 | 25.97 | 32.08 | 24.21 | 21.06 | 26.90 | 28.35 |
| O-RGB, a curve per channel | 31.68 | 30.48 | 32.06 | 24.30 | 21.41 | 27.98 | 29.63 |
| O-lum, a curve on luminance | 24.81 | 26.09 | 28.46 | 24.60 | 20.77 | 24.95 | 25.99 |
| **actual** (`rung2id`'s targets) | 27.57 | 23.76 | 29.65 | 22.83 | 17.73 | 24.31 | 25.95 |
| MBLLEN (2D, paired training) | 28.85 | 25.27 | 29.33 | 23.80 | 19.26 | 25.30 | 26.81 |
| Zero-DCE (2D, zero-reference) | 26.97 | 25.63 | 29.39 | 23.54 | 20.36 | 25.18 | 26.38 |
| IAT | 17.25 | 23.41 | 24.40 | 22.91 | 20.98 | 21.79 | 21.99 |
| LLVE | 21.16 | 21.00 | 22.88 | 21.84 | 17.25 | 20.83 | 21.72 |
| SCI | 17.98 | 20.39 | 21.93 | 20.69 | 19.48 | 20.09 | 20.25 |
| RetinexNet | 16.80 | 18.05 | 22.16 | 19.16 | 16.55 | 18.54 | 19.04 |

## The predictions

| | Prediction | Result | Verdict |
|---|---|---|---|
| P1 | A free curve per view gains < 0.5 dB over one curve + exposure in every decision scene | buu +0.21, chair +0.06, sofa +0.06, bike +0.01 (shrub +0.02) | **holds** |
| P2 | Two zone curves gain < 0.5 dB pooled | +0.30 pooled (+0.37 without shrub) | **holds** |
| P3 | The target costs more than locality could gain, in every decision scene (O-R2 − actual > O-R3 − O-R2) | buu +3.09 against +0.49, chair +1.59 against +0.62, sofa +2.17 against +0.27, bike +1.28 against +0.10 | **holds** |
| P4 | A luminance-only curve fits worse than RGB in every decision scene | O-lum − O-R2: buu −5.85, chair +0.74, sofa −3.36, bike +0.49 | **fails** |
| P5 | Per-channel curves gain < 0.5 dB in every decision scene | O-RGB − O-R2: buu +1.02, chair +5.13, sofa +0.24, bike +0.19 | **fails** |

## What the report says

- **The reduction holds at the oracle level.** With perfect targets, one shared curve plus one exposure per view (54–75 parameters) is within 0.01–0.21 dB of a free curve per view in every decision scene.
- **Locality is worth little,** at most +0.30 dB pooled even with perfect targets. That fits Rung 3's negative result (M6, M6b).
- **The unsupervised target is the bottleneck.** Histogram equalisation with the γ prior costs 1.28–3.09 dB in the decision scenes, far more than the model class does. This motivated the 2D-enhancer pilot (A4, E10, A4+).
- **Colour is the second place to gain.** A curve per channel would gain +5.13 dB in chair and +1.02 dB in buu, whose low-light photos carry a white-balance-like shift against the GT. Both colour predictions failed.
- **Context:** `rung2id`'s targets are about 1 dB below LOM's best 2D enhancers (MBLLEN 25.30, Zero-DCE 25.18, pooled). Those enhancers work per view, with no 3D consistency.
