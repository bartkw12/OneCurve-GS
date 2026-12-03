# A3: oracle error budget for the curve models (LOM training views)

Predictions P1–P5 logged 2026-12-02 ("A3 predictions"), before any A3 code or run; threshold 0.5 dB bm PSNR; decision scenes buu, chair, sofa, bike; shrub reported only. Every number is *measured*. Fits: exact least squares over all full-resolution training pixels (level statistics), deterministic. GT: training views only. Generated 2026-12-02 21:23 in 553 s by `oracle_budget.py` (da444d1cc746d463).

## Readings

- **Built-in checks** (plan section 5): all pass.
- **P1** (O-view − O-R2 < 0.5 dB bm PSNR in every decision scene): buu +0.21, chair +0.06, sofa +0.06, bike +0.01 (shrub +0.02) -> **holds**.
- **P2** (O-R3 − O-R2 < 0.5 dB pooled): pooled +0.30, without shrub +0.37 -> **holds**.
- **P3** (O-R2 − actual > O-R3 − O-R2 in every decision scene): buu +3.09 vs +0.49, chair +1.59 vs +0.62, sofa +2.17 vs +0.27, bike +1.28 vs +0.10 -> **holds**.
- **P4** (O-lum < O-R2 in every decision scene): O-lum − O-R2 buu -5.85, chair +0.74, sofa -3.36, bike +0.49 -> **fails**.
- **P5** (O-RGB − O-R2 < 0.5 dB in every decision scene): buu +1.02, chair +5.13, sofa +0.24, bike +0.19 -> **fails**.
- **Nothing is decided by these** (plan section 4): they say where the remaining error lies.


## bm PSNR of the pseudo-targets per class (mean over training views; actual = rung2id, mean ± sd over seeds 0–2)

| scene | actual | O-R2 | O-view | O-R3 | O-RGB | O-lum | rung3 (M6) | rung2idlum (E5) |
|---|---|---|---|---|---|---|---|---|
| buu | 27.57 ± 0.001 | 30.66 | 30.87 | 31.15 | 31.68 | 24.81 | 21.88 ± 0.001 | 24.76 ± 0.000 |
| chair | 23.76 ± 0.000 | 25.35 | 25.41 | 25.97 | 30.48 | 26.09 | 19.86 ± 0.000 | 24.48 ± 0.001 |
| sofa | 29.65 ± 0.000 | 31.82 | 31.88 | 32.08 | 32.06 | 28.46 | 20.67 ± 0.001 | 27.99 ± 0.000 |
| bike | 22.83 ± 0.000 | 24.11 | 24.12 | 24.21 | 24.30 | 24.60 | 21.56 ± 0.000 | 23.65 ± 0.000 |
| shrub | 17.73 ± 0.000 | 21.03 | 21.06 | 21.06 | 21.41 | 20.77 | 17.13 ± 0.000 | 17.75 ± 0.000 |
| pooled | 24.31 | 26.59 | 26.67 | 26.90 | 27.98 | 24.95 | 20.22 | 23.72 |
| pooled_no_shrub | 25.95 | 27.98 | 28.07 | 28.35 | 29.63 | 25.99 | 20.99 | 25.22 |


## Raw PSNR of the pseudo-targets per class

| scene | actual | O-R2 | O-view | O-R3 | O-RGB | O-lum | rung3 (M6) | rung2idlum (E5) |
|---|---|---|---|---|---|---|---|---|
| buu | 21.25 | 30.66 | 30.87 | 31.15 | 31.68 | 25.05 | 18.74 | 18.84 |
| chair | 20.52 | 25.35 | 25.41 | 25.97 | 30.47 | 26.09 | 18.47 | 20.07 |
| sofa | 25.36 | 31.82 | 31.88 | 32.08 | 32.06 | 28.51 | 19.90 | 24.01 |
| bike | 16.99 | 24.11 | 24.12 | 24.21 | 24.29 | 24.60 | 16.89 | 17.20 |
| shrub | 11.88 | 21.07 | 21.09 | 21.09 | 21.44 | 20.90 | 11.63 | 10.43 |
| pooled | 19.20 | 26.60 | 26.67 | 26.90 | 27.99 | 25.03 | 17.13 | 18.11 |
| pooled_no_shrub | 21.03 | 27.99 | 28.07 | 28.36 | 29.63 | 26.06 | 18.50 | 20.03 |


## Gaps (dB; bm and raw)

| scene | O-view − O-R2 (bm) | O-R2 − actual (bm) | O-R3 − O-R2 (bm) | O-RGB − O-R2 (bm) | O-lum − O-R2 (bm) | O-view − O-R2 (raw) | O-R2 − actual (raw) | O-R3 − O-R2 (raw) | O-RGB − O-R2 (raw) | O-lum − O-R2 (raw) |
|---|---|---|---|---|---|---|---|---|---|---|
| buu | +0.21 | +3.09 | +0.49 | +1.02 | -5.85 | +0.21 | +9.42 | +0.49 | +1.02 | -5.61 |
| chair | +0.06 | +1.59 | +0.62 | +5.13 | +0.74 | +0.06 | +4.83 | +0.62 | +5.12 | +0.74 |
| sofa | +0.06 | +2.17 | +0.27 | +0.24 | -3.36 | +0.06 | +6.46 | +0.27 | +0.24 | -3.31 |
| bike | +0.01 | +1.28 | +0.10 | +0.19 | +0.49 | +0.01 | +7.12 | +0.10 | +0.19 | +0.49 |
| shrub | +0.02 | +3.31 | +0.03 | +0.38 | -0.26 | +0.02 | +9.18 | +0.03 | +0.38 | -0.16 |
| pooled | +0.07 | +2.29 | +0.30 | +1.39 | -1.65 | +0.07 | +7.40 | +0.30 | +1.39 | -1.57 |
| pooled_no_shrub | +0.09 | +2.03 | +0.37 | +1.64 | -1.99 | +0.08 | +6.96 | +0.37 | +1.64 | -1.92 |


## Within-class target cost of M6 and E5 (reported only): each oracle class against the trained method of the same class

| scene | O-R3 − rung3 (M6) (bm) | O-lum − rung2idlum (E5) (bm) | O-R3 − rung3 (M6) (raw) | O-lum − rung2idlum (E5) (raw) |
|---|---|---|---|---|
| buu | +9.27 | +0.06 | +12.41 | +6.22 |
| chair | +6.11 | +1.60 | +7.50 | +6.02 |
| sofa | +11.42 | +0.47 | +12.18 | +4.49 |
| bike | +2.66 | +0.95 | +7.33 | +7.40 |
| shrub | +3.93 | +3.02 | +9.46 | +10.47 |
| pooled | +6.68 | +1.22 | +9.78 | +6.92 |
| pooled_no_shrub | +7.36 | +0.77 | +9.86 | +6.03 |


## 2D low-light enhancers LOM ships, scored the same way (bm / raw PSNR; per view, no 3D consistency)

| method | training | buu | chair | sofa | bike | shrub | pooled | pooled_no_shrub |
|---|---|---|---|---|---|---|---|---|
| IAT | other paired data | 17.25 / 14.07 | 23.41 / 18.47 | 24.40 / 17.04 | 22.91 / 13.62 | 20.98 / 14.48 | 21.79 / 15.54 | 21.99 / 15.80 |
| LLVE | other paired data | 21.16 / 20.62 | 21.00 / 15.18 | 22.88 / 17.69 | 21.84 / 13.98 | 17.25 / 16.22 | 20.83 / 16.74 | 21.72 / 16.87 |
| MBLLEN | other paired data | 28.85 / 23.23 | 25.27 / 24.65 | 29.33 / 26.46 | 23.80 / 15.85 | 19.26 / 19.29 | 25.30 / 21.90 | 26.81 / 22.55 |
| RetiNexNet | other paired data | 16.80 / 16.61 | 18.05 / 16.86 | 22.16 / 18.12 | 19.16 / 18.14 | 16.55 / 15.66 | 18.54 / 17.08 | 19.04 / 17.43 |
| SCI | unsupervised | 17.98 / 7.74 | 20.39 / 20.06 | 21.93 / 10.33 | 20.69 / 13.49 | 19.48 / 19.14 | 20.09 / 14.15 | 20.25 / 12.91 |
| zerodce | unsupervised | 26.97 / 17.96 | 25.63 / 12.44 | 29.39 / 14.06 | 23.54 / 10.45 | 20.36 / 12.78 | 25.18 / 13.54 | 26.38 / 13.73 |
| actual (rung2id) | unsupervised (this project) | 27.57 / 21.25 | 23.76 / 20.52 | 29.65 / 25.36 | 22.83 / 16.99 | 17.73 / 11.88 | 24.31 / 19.20 | 25.95 / 21.03 |


## Context only, NOT low-light: LOM's Exposure_correction outputs, which are computed from the over_exp photos (bm / raw PSNR against the same GT)

| method | buu | chair | sofa | bike | shrub | pooled | pooled_no_shrub |
|---|---|---|---|---|---|---|---|
| HE | 15.91 / 14.52 | 15.56 / 15.79 | 16.20 / 16.76 | 16.45 / 15.85 | 17.67 / 13.50 | 16.36 / 15.28 | 16.03 / 15.73 |
| IAT | 19.00 / 16.30 | 20.90 / 19.15 | 20.27 / 18.58 | 23.80 / 20.58 | 23.83 / 17.37 | 21.56 / 18.40 | 20.99 / 18.65 |
| MSEC | 20.71 / 16.13 | 22.59 / 16.68 | 23.31 / 19.07 | 23.27 / 19.35 | 22.99 / 17.41 | 22.57 / 17.73 | 22.47 / 17.81 |


## Fits: parameters, training MSE (exact, full resolution), the start kept, convergence

| scene | class | params | fit MSE | fit PSNR | start (chosen) | MSE by start | L-BFGS gain (rel.) | last-10% change (rel.) |
|---|---|---|---|---|---|---|---|---|
| buu | O-R2 | 54 | 0.000868 | 30.614 | identity | identity 0.000868 | 2.4e-02 | 1.1e-08 |
| buu | O-view | 704 | 0.000827 | 30.823 | O-R2 composed | identity 0.000827; O-R2 composed 0.000827 | 0.0e+00 | 0.0e+00 |
| buu | O-R3 | 86 | 0.000777 | 31.096 | O-R2 | O-R2 0.000777 | 9.4e-05 | 4.7e-07 |
| buu | O-RGB | 118 | 0.000688 | 31.622 | O-R2 | O-R2 0.000688 | 4.3e-05 | 2.0e-07 |
| buu | O-lum | 54 | 0.003148 | 25.020 | identity | identity 0.003148; O-R2 0.003148 | 7.2e-03 | 1.5e-08 |
| chair | O-R2 | 75 | 0.002957 | 25.291 | identity | identity 0.002957 | 4.8e-03 | 8.4e-07 |
| chair | O-view | 1376 | 0.002916 | 25.352 | O-R2 composed | identity 0.002916; O-R2 composed 0.002916 | 7.9e-05 | 5.7e-08 |
| chair | O-R3 | 107 | 0.002570 | 25.901 | O-R2 | O-R2 0.002570 | 1.2e-04 | 6.2e-08 |
| chair | O-RGB | 139 | 0.000908 | 30.421 | O-R2 | O-R2 0.000908 | 7.6e-04 | 3.2e-07 |
| chair | O-lum | 75 | 0.002485 | 26.046 | O-R2 | identity 0.002485; O-R2 0.002485 | 2.2e-06 | 8.0e-08 |
| sofa | O-R2 | 61 | 0.000660 | 31.802 | identity | identity 0.000660 | 2.2e-02 | 1.8e-07 |
| sofa | O-view | 928 | 0.000652 | 31.860 | O-R2 composed | identity 0.000652; O-R2 composed 0.000652 | 1.6e-05 | 1.4e-07 |
| sofa | O-R3 | 93 | 0.000621 | 32.070 | O-R2 | O-R2 0.000621 | 2.6e-04 | 4.0e-07 |
| sofa | O-RGB | 125 | 0.000624 | 32.045 | O-R2 | O-R2 0.000624 | 1.3e-05 | 2.1e-07 |
| sofa | O-lum | 61 | 0.001414 | 28.496 | O-R2 | identity 0.001414; O-R2 0.001414 | 9.6e-06 | 1.8e-08 |
| bike | O-R2 | 68 | 0.003930 | 24.056 | identity | identity 0.003930 | 1.6e-02 | 1.9e-11 |
| bike | O-view | 1152 | 0.003922 | 24.065 | O-R2 composed | identity 0.003922; O-R2 composed 0.003922 | 0.0e+00 | 0.0e+00 |
| bike | O-R3 | 100 | 0.003839 | 24.157 | O-R2 | O-R2 0.003839 | 2.6e-05 | 8.9e-08 |
| bike | O-RGB | 132 | 0.003767 | 24.240 | O-R2 | O-R2 0.003767 | 3.8e-05 | 2.9e-07 |
| bike | O-lum | 68 | 0.003507 | 24.551 | O-R2 | identity 0.003507; O-R2 0.003507 | 2.0e-06 | 9.0e-08 |
| shrub | O-R2 | 62 | 0.008270 | 20.825 | identity | identity 0.008270 | 6.4e-03 | 3.8e-09 |
| shrub | O-view | 960 | 0.008228 | 20.847 | O-R2 composed | identity 0.008228; O-R2 composed 0.008228 | 0.0e+00 | 0.0e+00 |
| shrub | O-R3 | 94 | 0.008217 | 20.853 | O-R2 | O-R2 0.008217 | 7.1e-07 | 4.8e-09 |
| shrub | O-RGB | 126 | 0.007597 | 21.194 | O-R2 | O-R2 0.007597 | 1.6e-05 | 2.1e-08 |
| shrub | O-lum | 62 | 0.008514 | 20.699 | identity | identity 0.008514; O-R2 0.008514 | 9.5e-03 | 3.2e-09 |


## Built-in checks (plan section 5)

| scene | actual vs its rescore, max abs Δ dB | rung3 (M6) vs its rescore, max abs Δ dB | rung2idlum (E5) vs its rescore, max abs Δ dB | O-R2 MSE ≤ actual's | O-R3 MSE ≤ rung3 (M6)'s | O-lum MSE ≤ rung2idlum (E5)'s | O-R3 ≤ O-R2 | O-RGB ≤ O-R2 | O-view ≤ O-R2 (reported) | converged (all classes) | GT loader vs load_train_gt, max abs Δ level |
|---|---|---|---|---|---|---|---|---|---|---|---|
| buu | 0.0000 | 0.0000 | 0.0000 | True | True | True | True | True | True | True | 0 |
| chair | 0.0000 | 0.0000 | 0.0000 | True | True | True | True | True | True | True | 0 |
| sofa | 0.0000 | 0.0000 | 0.0000 | True | True | True | True | True | True | True | 0 |
| bike | 0.0000 | 0.0000 | 0.0000 | True | True | True | True | True | True | True | 0 |
| shrub | 0.0000 | 0.0000 | 0.0000 | True | True | True | True | True | True | True | 0 |
