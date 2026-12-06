# A4: 2D-enhancer targets fitted through the shared curve (LOM training views)

Readings and guesses logged 2026-12-06 ("A4/E10 step 0 and predictions"), before any A4 code or run; threshold 0.5 dB bm PSNR; decision scenes buu, chair, sofa, bike; shrub reported only. Targets: LOM's enhancer outputs anchored to rung2id's brightness (T_a = min(1, a T), mean = m; no GT; made linear after the buu smoke, log "A4: anchor made linear"). Every number is *measured*. Fits: exact least squares over all full-resolution training pixels (level statistics), deterministic. Generated 2026-12-06 18:02 in 816 s by `enhancer_fit.py` (f3925e7fa2f0f91c).

## Readings

- **Built-in checks** (plan section 2): all pass; `oracle_budget.py` unchanged.
- **Q1** (O-R2(T_a) − actual, pooled; ±0.5 dB): +0.72, without shrub +0.56 -> **beats**.
- **Q2a** (O-R2(T_a) − raw T_a, pooled; ±0.5 dB): +0.21, without shrub +0.26 -> **level**.
- **Q2b** (O-R2(T_a) − O-view(T_a), pooled; ±0.5 dB): +0.01, without shrub +0.01 -> **level**.
- **Q3** (O-RGB(T_a) − O-R2(T_a) ≥ +0.5 dB in chair): chair +1.22 -> **carries**.
- **Q4** (white-balance share, reported): chair 1.09, buu n/a.
- **Q5** (gray-world on rung2id, reported): buu -7.22, chair -3.33, sofa -1.82, bike -0.32, shrub -2.99; pooled -3.14.
- **Gate for E10** (plan section 3): **open**: enhraw, enhfit, r2idfix, enhfitrgb.
- SCI (reported the same way): Q1 -4.00 (worse), Q2a +0.40 (level), Q2b +0.01 (level), Q3 chair -1.19 (does not).
- MBLLEN (reported the same way): Q1 +0.53 (beats), Q2a -0.28 (level), Q2b +0.07 (level), Q3 chair +0.84 (carries).
- **Nothing is decided by these** (plan): exploratory evidence for future work; H1–H4 keep their verdicts.


## bm PSNR, Zero-DCE as the target (mean over training views; actual = rung2id, seeds 0–2)

| scene | raw T_a | O-R2 | O-view | O-WB | O-RGB | raw T (unanchored) | O-R2(T) (unanchored) | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 26.97 | 27.96 | 27.96 | 27.77 | 27.79 | 26.97 | 27.96 | 27.57 | 30.66 |
| chair | 25.63 | 24.60 | 24.61 | 25.92 | 25.81 | 25.63 | 24.60 | 23.76 | 25.35 |
| sofa | 29.39 | 31.12 | 31.07 | 30.60 | 30.48 | 29.39 | 31.12 | 29.65 | 31.82 |
| bike | 23.05 | 22.39 | 22.40 | 22.43 | 22.42 | 23.54 | 22.80 | 22.83 | 24.11 |
| shrub | 19.03 | 19.07 | 19.07 | 19.19 | 19.19 | 20.36 | 20.63 | 17.73 | 21.03 |
| pooled | 24.81 | 25.03 | 25.02 | 25.18 | 25.14 | 25.18 | 25.42 | 24.31 | 26.59 |
| pooled_no_shrub | 26.26 | 26.52 | 26.51 | 26.68 | 26.63 | 26.38 | 26.62 | 25.95 | 27.98 |


## bm PSNR, SCI as the target (mean over training views; actual = rung2id, seeds 0–2)

| scene | raw T_a | O-R2 | O-view | O-WB | O-RGB | raw T (unanchored) | O-R2(T) (unanchored) | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 17.98 | 18.14 | 18.13 | 18.08 | 18.06 | 17.98 | 18.14 | 27.57 | 30.66 |
| chair | 20.39 | 21.62 | 21.57 | 20.43 | 20.42 | 20.39 | 21.62 | 23.76 | 25.35 |
| sofa | 21.93 | 21.95 | 21.95 | 21.91 | 21.91 | 21.93 | 21.95 | 29.65 | 31.82 |
| bike | 20.86 | 21.30 | 21.30 | 20.94 | 20.93 | 20.69 | 20.97 | 22.83 | 24.11 |
| shrub | 18.36 | 18.53 | 18.53 | 18.37 | 18.35 | 19.48 | 19.84 | 17.73 | 21.03 |
| pooled | 19.91 | 20.31 | 20.30 | 19.95 | 19.93 | 20.09 | 20.50 | 24.31 | 26.59 |
| pooled_no_shrub | 20.29 | 20.75 | 20.74 | 20.34 | 20.33 | 20.25 | 20.67 | 25.95 | 27.98 |


## bm PSNR, MBLLEN as the target (mean over training views; actual = rung2id, seeds 0–2)

| scene | raw T_a | O-R2 | O-view | O-WB | O-RGB | raw T (unanchored) | O-R2(T) (unanchored) | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 28.85 | 28.46 | 28.45 | 28.70 | 28.79 | 28.85 | 28.46 | 27.57 | 30.66 |
| chair | 25.27 | 24.38 | 24.34 | 25.46 | 25.22 | 25.27 | 24.38 | 23.76 | 25.35 |
| sofa | 29.33 | 29.83 | 29.56 | 29.57 | 29.54 | 29.33 | 29.83 | 29.65 | 31.82 |
| bike | 23.14 | 23.15 | 23.15 | 23.16 | 23.16 | 23.80 | 23.82 | 22.83 | 24.11 |
| shrub | 19.01 | 18.38 | 18.38 | 18.55 | 18.57 | 19.26 | 18.59 | 17.73 | 21.03 |
| pooled | 25.12 | 24.84 | 24.77 | 25.09 | 25.06 | 25.30 | 25.02 | 24.31 | 26.59 |
| pooled_no_shrub | 26.65 | 26.46 | 26.37 | 26.72 | 26.68 | 26.81 | 26.62 | 25.95 | 27.98 |


## Raw PSNR, Zero-DCE as the target

| scene | raw T_a | O-R2 | O-view | O-WB | O-RGB | raw T (unanchored) | O-R2(T) (unanchored) | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 21.17 | 21.59 | 21.57 | 21.49 | 21.48 | 17.96 | 18.00 | 21.25 | 30.66 |
| chair | 19.93 | 19.60 | 19.60 | 20.06 | 20.02 | 12.44 | 12.40 | 20.52 | 25.35 |
| sofa | 24.96 | 25.62 | 25.60 | 25.44 | 25.40 | 14.06 | 14.07 | 25.36 | 31.82 |
| bike | 16.31 | 16.20 | 16.21 | 16.20 | 16.20 | 10.45 | 10.42 | 16.99 | 24.11 |
| shrub | 11.18 | 11.27 | 11.27 | 11.30 | 11.29 | 12.78 | 12.78 | 11.88 | 21.07 |
| pooled | 18.71 | 18.85 | 18.85 | 18.90 | 18.88 | 13.54 | 13.53 | 19.20 | 26.60 |
| pooled_no_shrub | 20.59 | 20.75 | 20.75 | 20.80 | 20.77 | 13.73 | 13.72 | 21.03 | 27.99 |


## Raw PSNR, SCI as the target

| scene | raw T_a | O-R2 | O-view | O-WB | O-RGB | raw T (unanchored) | O-R2(T) (unanchored) | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 16.85 | 17.00 | 16.99 | 16.94 | 16.92 | 7.74 | 7.78 | 21.25 | 30.66 |
| chair | 18.35 | 19.29 | 19.23 | 18.40 | 18.40 | 20.06 | 21.30 | 20.52 | 25.35 |
| sofa | 21.10 | 21.12 | 21.12 | 21.08 | 21.08 | 10.33 | 10.33 | 25.36 | 31.82 |
| bike | 15.39 | 15.63 | 15.63 | 15.50 | 15.48 | 13.49 | 13.52 | 16.99 | 24.11 |
| shrub | 10.70 | 10.80 | 10.80 | 10.77 | 10.74 | 19.14 | 19.39 | 11.88 | 21.07 |
| pooled | 16.48 | 16.77 | 16.75 | 16.54 | 16.52 | 14.15 | 14.47 | 19.20 | 26.60 |
| pooled_no_shrub | 17.92 | 18.26 | 18.24 | 17.98 | 17.97 | 12.91 | 13.23 | 21.03 | 27.99 |


## Raw PSNR, MBLLEN as the target

| scene | raw T_a | O-R2 | O-view | O-WB | O-RGB | raw T (unanchored) | O-R2(T) (unanchored) | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 21.84 | 21.79 | 21.79 | 21.85 | 21.87 | 23.23 | 23.14 | 21.25 | 30.66 |
| chair | 19.58 | 19.33 | 19.30 | 19.71 | 19.61 | 24.65 | 23.87 | 20.52 | 25.35 |
| sofa | 24.71 | 24.95 | 24.85 | 24.85 | 24.83 | 26.46 | 26.78 | 25.36 | 31.82 |
| bike | 16.68 | 16.75 | 16.76 | 16.75 | 16.75 | 15.85 | 15.82 | 16.99 | 24.11 |
| shrub | 12.75 | 12.74 | 12.74 | 12.77 | 12.78 | 19.29 | 18.52 | 11.88 | 21.07 |
| pooled | 19.11 | 19.11 | 19.09 | 19.19 | 19.17 | 21.90 | 21.63 | 19.20 | 26.60 |
| pooled_no_shrub | 20.70 | 20.70 | 20.67 | 20.79 | 20.76 | 22.55 | 22.40 | 21.03 | 27.99 |


## Gaps, Zero-DCE (dB bm PSNR)

| scene | Q1 O-R2 − actual | Q2a O-R2 − raw T_a | Q2b O-R2 − O-view | Q3 O-RGB − O-R2 | O-WB − O-R2 | anchored − unanchored, O-R2 | anchored − unanchored, raw |
|---|---|---|---|---|---|---|---|
| buu | +0.39 | +1.00 | +0.00 | -0.17 | -0.19 | -0.00 | -0.00 |
| chair | +0.84 | -1.03 | -0.01 | +1.22 | +1.33 | -0.00 | -0.00 |
| sofa | +1.47 | +1.72 | +0.05 | -0.64 | -0.52 | +0.00 | +0.00 |
| bike | -0.44 | -0.66 | -0.02 | +0.03 | +0.04 | -0.41 | -0.49 |
| shrub | +1.34 | +0.03 | +0.00 | +0.12 | +0.12 | -1.57 | -1.33 |
| pooled | +0.72 | +0.21 | +0.01 | +0.11 | +0.15 | -0.40 | -0.36 |
| pooled_no_shrub | +0.56 | +0.26 | +0.01 | +0.11 | +0.16 | -0.10 | -0.12 |


## Gaps, SCI (dB bm PSNR)

| scene | Q1 O-R2 − actual | Q2a O-R2 − raw T_a | Q2b O-R2 − O-view | Q3 O-RGB − O-R2 | O-WB − O-R2 | anchored − unanchored, O-R2 | anchored − unanchored, raw |
|---|---|---|---|---|---|---|---|
| buu | -9.43 | +0.16 | +0.01 | -0.09 | -0.06 | +0.00 | -0.00 |
| chair | -2.14 | +1.23 | +0.05 | -1.19 | -1.18 | -0.00 | +0.00 |
| sofa | -7.69 | +0.02 | +0.00 | -0.04 | -0.04 | +0.00 | +0.00 |
| bike | -1.54 | +0.43 | -0.00 | -0.36 | -0.35 | +0.32 | +0.18 |
| shrub | +0.81 | +0.17 | +0.00 | -0.18 | -0.17 | -1.31 | -1.12 |
| pooled | -4.00 | +0.40 | +0.01 | -0.37 | -0.36 | -0.20 | -0.19 |
| pooled_no_shrub | -5.20 | +0.46 | +0.01 | -0.42 | -0.41 | +0.08 | +0.04 |


## Gaps, MBLLEN (dB bm PSNR)

| scene | Q1 O-R2 − actual | Q2a O-R2 − raw T_a | Q2b O-R2 − O-view | Q3 O-RGB − O-R2 | O-WB − O-R2 | anchored − unanchored, O-R2 | anchored − unanchored, raw |
|---|---|---|---|---|---|---|---|
| buu | +0.89 | -0.39 | +0.01 | +0.33 | +0.24 | -0.00 | -0.00 |
| chair | +0.62 | -0.89 | +0.04 | +0.84 | +1.08 | +0.00 | +0.00 |
| sofa | +0.18 | +0.51 | +0.28 | -0.29 | -0.26 | +0.00 | +0.00 |
| bike | +0.31 | +0.00 | -0.00 | +0.01 | +0.01 | -0.67 | -0.66 |
| shrub | +0.65 | -0.63 | +0.00 | +0.19 | +0.17 | -0.22 | -0.25 |
| pooled | +0.53 | -0.28 | +0.07 | +0.22 | +0.25 | -0.18 | -0.18 |
| pooled_no_shrub | +0.50 | -0.19 | +0.08 | +0.22 | +0.27 | -0.17 | -0.16 |


## GT as the target (A3's import-path check; O-WB on the GT is new), bm PSNR

| scene | O-R2 | O-view | O-WB | O-RGB | actual |
|---|---|---|---|---|---|
| buu | 30.66 | 30.87 | 31.05 | 31.68 | 27.57 ± 0.001 |
| chair | 25.35 | 25.41 | 30.22 | 30.48 | 23.76 ± 0.000 |
| sofa | 31.82 | 31.88 | 31.84 | 32.06 | 29.65 ± 0.000 |
| bike | 24.11 | 24.12 | 24.25 | 24.30 | 22.83 ± 0.000 |
| shrub | 21.03 | 21.06 | 21.36 | 21.41 | 17.73 ± 0.000 |
| pooled | 26.59 | 26.67 | 27.74 | 27.98 | 24.31 |
| pooled_no_shrub | 27.98 | 28.07 | 29.34 | 29.63 | 25.95 |


## Anchor: m (rung2id's pseudo-target mean), the enhancers' means, the gain a and the clipped share

| scene | m | m by seed | mean T, Zero-DCE | mean T, SCI | mean T, MBLLEN | gain a, Zero-DCE | gain a, SCI | gain a, MBLLEN | clipped, Zero-DCE | clipped, SCI | clipped, MBLLEN |
|---|---|---|---|---|---|---|---|---|---|---|---|
| buu | 0.5660 | 0.5660 / 0.5660 / 0.5660 | 0.382 | 0.882 | 0.553 | 1.483 | 0.642 | 1.023 | 0.0000 | 0.0000 | 0.0001 |
| chair | 0.5961 | 0.5961 / 0.5961 / 0.5961 | 0.298 | 0.541 | 0.518 | 2.003 | 1.101 | 1.152 | 0.0014 | 0.0000 | 0.0027 |
| sofa | 0.5874 | 0.5874 / 0.5874 / 0.5874 | 0.357 | 0.840 | 0.573 | 1.645 | 0.699 | 1.025 | 0.0000 | 0.0000 | 0.0000 |
| bike | 0.6103 | 0.6103 / 0.6103 / 0.6103 | 0.200 | 0.288 | 0.340 | 3.127 | 2.233 | 1.826 | 0.0437 | 0.0704 | 0.0386 |
| shrub | 0.5797 | 0.5797 / 0.5797 / 0.5797 | 0.173 | 0.303 | 0.409 | 3.714 | 2.228 | 1.423 | 0.2173 | 0.2607 | 0.0280 |


## Drift index D = fit MSE of O-R2 / fit MSE of O-view (1 = no per-view variation beyond one curve + exposure)

| scene | D(GT) | D(Zero-DCE, anchored) | D(SCI, anchored) | D(MBLLEN, anchored) |
|---|---|---|---|---|
| buu | 1.049 | 1.027 | 1.010 | 1.058 |
| chair | 1.014 | 1.006 | 1.041 | 1.069 |
| sofa | 1.013 | 1.014 | 1.010 | 1.116 |
| bike | 1.002 | 1.015 | 1.000 | 1.067 |
| shrub | 1.005 | 1.000 | 1.000 | 1.004 |


## Q5: gray-world on rung2id's pseudo-targets (bm PSNR)

| scene | actual | actual + gray-world | Q5 difference |
|---|---|---|---|
| buu | 27.57 | 20.35 | -7.22 |
| chair | 23.76 | 20.43 | -3.33 |
| sofa | 29.65 | 27.83 | -1.82 |
| bike | 22.83 | 22.51 | -0.32 |
| shrub | 17.73 | 14.73 | -2.99 |
| pooled | 24.31 | 21.17 | -3.14 |
| pooled_no_shrub | 25.95 | 22.78 | -3.17 |


## O-WB's channel offsets w (R / G / B, stops; sum 0)

| scene | w (GT) | w (enh_zerodce:a) | w (enh_SCI:a) | w (enh_MBLLEN:a) |
|---|---|---|---|---|
| buu | +0.075 / -0.013 / -0.062 | +0.107 / +0.084 / -0.191 | -0.111 / -0.055 / +0.166 | +0.063 / -0.010 / -0.054 |
| chair | +0.260 / +0.124 / -0.385 | +0.040 / +0.052 / -0.092 | -0.206 / -0.012 / +0.218 | +0.050 / +0.023 / -0.073 |
| sofa | +0.011 / -0.011 / +0.000 | -0.048 / +0.064 / -0.016 | -0.090 / -0.004 / +0.095 | +0.061 / -0.007 / -0.053 |
| bike | +0.048 / +0.037 / -0.085 | -0.004 / +0.063 / -0.059 | -0.078 / +0.004 / +0.074 | -0.004 / +0.009 / -0.005 |
| shrub | +0.141 / +0.133 / -0.274 | +0.006 / +0.098 / -0.104 | +0.008 / -0.100 / +0.093 | +0.239 / +0.242 / -0.481 |


## Fits: parameters, training MSE (to the target), start kept, convergence

| scene | target | class | params | fit MSE | start (chosen) | MSE by start | L-BFGS gain (rel.) | last-10% change (rel.) |
|---|---|---|---|---|---|---|---|---|
| buu | GT | O-R2 | 54 | 0.000868 | identity | identity 0.000868 | 2.4e-02 | 1.1e-08 |
| buu | GT | O-view | 704 | 0.000827 | O-R2 composed | identity 0.000827; O-R2 composed 0.000827 | 0.0e+00 | 0.0e+00 |
| buu | GT | O-WB | 56 | 0.000793 | O-R2 | O-R2 0.000793 | 1.5e-09 | 0.0e+00 |
| buu | GT | O-RGB | 118 | 0.000688 | O-R2 | O-R2 0.000688 | 4.3e-05 | 2.0e-07 |
| buu | enh_zerodce:u | O-R2 | 54 | 0.000616 | identity | identity 0.000616 | 2.4e-03 | 1.2e-07 |
| buu | enh_zerodce:a | O-R2 | 54 | 0.001355 | identity | identity 0.001355 | 1.3e-02 | 1.3e-08 |
| buu | enh_zerodce:a | O-view | 704 | 0.001320 | O-R2 composed | identity 0.001320; O-R2 composed 0.001320 | 2.6e-05 | 1.1e-07 |
| buu | enh_zerodce:a | O-WB | 56 | 0.001009 | O-R2 | O-R2 0.001009 | 0.0e+00 | 0.0e+00 |
| buu | enh_zerodce:a | O-RGB | 118 | 0.000825 | O-R2 | O-R2 0.000825 | 5.2e-05 | 4.5e-07 |
| buu | enh_SCI:u | O-R2 | 54 | 0.000959 | identity | identity 0.000959 | 1.5e-01 | 2.9e-08 |
| buu | enh_SCI:a | O-R2 | 54 | 0.000395 | identity | identity 0.000395 | 1.9e-02 | 2.9e-07 |
| buu | enh_SCI:a | O-view | 704 | 0.000391 | O-R2 composed | identity 0.000391; O-R2 composed 0.000391 | 0.0e+00 | 0.0e+00 |
| buu | enh_SCI:a | O-WB | 56 | 0.000260 | O-R2 | O-R2 0.000260 | 6.1e-09 | 0.0e+00 |
| buu | enh_SCI:a | O-RGB | 118 | 0.000244 | O-R2 | O-R2 0.000244 | 0.0e+00 | 0.0e+00 |
| buu | enh_MBLLEN:u | O-R2 | 54 | 0.000507 | identity | identity 0.000507 | 5.2e-02 | 3.6e-08 |
| buu | enh_MBLLEN:a | O-R2 | 54 | 0.000531 | identity | identity 0.000532 | 6.1e-02 | 1.2e-08 |
| buu | enh_MBLLEN:a | O-view | 704 | 0.000502 | O-R2 composed | identity 0.000502; O-R2 composed 0.000502 | 0.0e+00 | 0.0e+00 |
| buu | enh_MBLLEN:a | O-WB | 56 | 0.000467 | O-R2 | O-R2 0.000467 | 3.1e-06 | 5.5e-08 |
| buu | enh_MBLLEN:a | O-RGB | 118 | 0.000445 | O-R2 | O-R2 0.000445 | 8.8e-06 | 5.1e-08 |
| chair | GT | O-R2 | 75 | 0.002957 | identity | identity 0.002957 | 4.8e-03 | 8.4e-07 |
| chair | GT | O-view | 1376 | 0.002916 | O-R2 composed | identity 0.002916; O-R2 composed 0.002916 | 7.9e-05 | 5.7e-08 |
| chair | GT | O-WB | 77 | 0.000963 | O-R2 | O-R2 0.000963 | 1.4e-08 | 0.0e+00 |
| chair | GT | O-RGB | 139 | 0.000908 | O-R2 | O-R2 0.000908 | 7.6e-04 | 3.2e-07 |
| chair | enh_zerodce:u | O-R2 | 75 | 0.000174 | identity | identity 0.000174 | 1.3e-02 | 5.3e-08 |
| chair | enh_zerodce:a | O-R2 | 75 | 0.000698 | identity | identity 0.000698 | 4.7e-02 | 3.5e-08 |
| chair | enh_zerodce:a | O-view | 1376 | 0.000694 | O-R2 composed | identity 0.000694; O-R2 composed 0.000694 | 0.0e+00 | 0.0e+00 |
| chair | enh_zerodce:a | O-WB | 77 | 0.000488 | O-R2 | O-R2 0.000488 | 0.0e+00 | 0.0e+00 |
| chair | enh_zerodce:a | O-RGB | 139 | 0.000461 | O-R2 | O-R2 0.000461 | 1.9e-04 | 3.3e-09 |
| chair | enh_SCI:u | O-R2 | 75 | 0.000609 | identity | identity 0.000609 | 2.3e-02 | 1.3e-08 |
| chair | enh_SCI:a | O-R2 | 75 | 0.000739 | identity | identity 0.000739 | 2.6e-02 | 4.4e-08 |
| chair | enh_SCI:a | O-view | 1376 | 0.000710 | O-R2 composed | identity 0.000710; O-R2 composed 0.000710 | 1.8e-04 | 2.4e-07 |
| chair | enh_SCI:a | O-WB | 77 | 0.000204 | O-R2 | O-R2 0.000204 | 1.1e-05 | 1.0e-07 |
| chair | enh_SCI:a | O-RGB | 139 | 0.000181 | O-R2 | O-R2 0.000181 | 3.2e-03 | 2.9e-07 |
| chair | enh_MBLLEN:u | O-R2 | 75 | 0.000838 | identity | identity 0.000838 | 1.5e-02 | 2.2e-10 |
| chair | enh_MBLLEN:a | O-R2 | 75 | 0.001107 | identity | identity 0.001109 | 5.8e-02 | 0.0e+00 |
| chair | enh_MBLLEN:a | O-view | 1376 | 0.001035 | identity | identity 0.001035; O-R2 composed 0.001035 | 8.7e-02 | 2.5e-07 |
| chair | enh_MBLLEN:a | O-WB | 77 | 0.000958 | O-R2 | O-R2 0.000958 | 3.2e-10 | 0.0e+00 |
| chair | enh_MBLLEN:a | O-RGB | 139 | 0.000874 | O-R2 | O-R2 0.000874 | 1.2e-05 | 4.5e-07 |
| sofa | GT | O-R2 | 61 | 0.000660 | identity | identity 0.000660 | 2.2e-02 | 1.8e-07 |
| sofa | GT | O-view | 928 | 0.000652 | O-R2 composed | identity 0.000652; O-R2 composed 0.000652 | 1.6e-05 | 1.4e-07 |
| sofa | GT | O-WB | 63 | 0.000657 | O-R2 | O-R2 0.000657 | 0.0e+00 | 0.0e+00 |
| sofa | GT | O-RGB | 125 | 0.000624 | O-R2 | O-R2 0.000624 | 1.3e-05 | 2.1e-07 |
| sofa | enh_zerodce:u | O-R2 | 61 | 0.000207 | identity | identity 0.000208 | 7.8e-03 | 2.6e-07 |
| sofa | enh_zerodce:a | O-R2 | 61 | 0.000561 | identity | identity 0.000561 | 3.3e-02 | 4.1e-08 |
| sofa | enh_zerodce:a | O-view | 928 | 0.000554 | O-R2 composed | identity 0.000554; O-R2 composed 0.000554 | 5.0e-05 | 3.2e-07 |
| sofa | enh_zerodce:a | O-WB | 63 | 0.000472 | O-R2 | O-R2 0.000472 | 1.3e-05 | 8.5e-07 |
| sofa | enh_zerodce:a | O-RGB | 125 | 0.000446 | O-R2 | O-R2 0.000446 | 3.2e-05 | 1.3e-07 |
| sofa | enh_SCI:u | O-R2 | 61 | 0.000258 | identity | identity 0.000258 | 4.1e-01 | 3.8e-08 |
| sofa | enh_SCI:a | O-R2 | 61 | 0.000126 | identity | identity 0.000126 | 7.9e-03 | 6.8e-07 |
| sofa | enh_SCI:a | O-view | 928 | 0.000125 | O-R2 composed | identity 0.000125; O-R2 composed 0.000125 | 0.0e+00 | 0.0e+00 |
| sofa | enh_SCI:a | O-WB | 63 | 0.000048 | O-R2 | O-R2 0.000048 | 2.2e-06 | 0.0e+00 |
| sofa | enh_SCI:a | O-RGB | 125 | 0.000048 | O-R2 | O-R2 0.000048 | 7.0e-06 | 0.0e+00 |
| sofa | enh_MBLLEN:u | O-R2 | 61 | 0.000557 | identity | identity 0.000557 | 3.1e-02 | 4.8e-08 |
| sofa | enh_MBLLEN:a | O-R2 | 61 | 0.000586 | identity | identity 0.000586 | 4.3e-02 | 3.4e-08 |
| sofa | enh_MBLLEN:a | O-view | 928 | 0.000525 | O-R2 composed | identity 0.000525; O-R2 composed 0.000525 | 6.3e-05 | 4.4e-07 |
| sofa | enh_MBLLEN:a | O-WB | 63 | 0.000485 | O-R2 | O-R2 0.000485 | 2.2e-04 | 6.0e-08 |
| sofa | enh_MBLLEN:a | O-RGB | 125 | 0.000472 | O-R2 | O-R2 0.000472 | 2.5e-05 | 4.7e-07 |
| bike | GT | O-R2 | 68 | 0.003930 | identity | identity 0.003930 | 1.6e-02 | 1.9e-11 |
| bike | GT | O-view | 1152 | 0.003922 | O-R2 composed | identity 0.003922; O-R2 composed 0.003922 | 0.0e+00 | 0.0e+00 |
| bike | GT | O-WB | 70 | 0.003804 | O-R2 | O-R2 0.003804 | 2.2e-04 | 1.4e-07 |
| bike | GT | O-RGB | 132 | 0.003767 | O-R2 | O-R2 0.003767 | 3.8e-05 | 2.9e-07 |
| bike | enh_zerodce:u | O-R2 | 68 | 0.000270 | identity | identity 0.000270 | 3.7e-03 | 3.6e-08 |
| bike | enh_zerodce:a | O-R2 | 68 | 0.002354 | identity | identity 0.002354 | 4.1e-02 | 0.0e+00 |
| bike | enh_zerodce:a | O-view | 1152 | 0.002318 | O-R2 composed | identity 0.002318; O-R2 composed 0.002318 | 1.1e-05 | 7.6e-09 |
| bike | enh_zerodce:a | O-WB | 70 | 0.002098 | O-R2 | O-R2 0.002098 | 7.3e-08 | 2.7e-09 |
| bike | enh_zerodce:a | O-RGB | 132 | 0.002097 | O-R2 | O-R2 0.002097 | 7.0e-05 | 8.7e-08 |
| bike | enh_SCI:u | O-R2 | 68 | 0.000273 | identity | identity 0.000273 | 2.4e-02 | 1.1e-07 |
| bike | enh_SCI:a | O-R2 | 68 | 0.001049 | identity | identity 0.001049 | 1.7e-01 | 1.1e-09 |
| bike | enh_SCI:a | O-view | 1152 | 0.001049 | identity | identity 0.001049; O-R2 composed 0.001049 | 1.8e-01 | 8.2e-10 |
| bike | enh_SCI:a | O-WB | 70 | 0.000513 | O-R2 | O-R2 0.000513 | 5.8e-08 | 9.7e-10 |
| bike | enh_SCI:a | O-RGB | 132 | 0.000512 | O-R2 | O-R2 0.000512 | 3.5e-08 | 0.0e+00 |
| bike | enh_MBLLEN:u | O-R2 | 68 | 0.000731 | identity | identity 0.000731 | 2.2e-02 | 7.4e-07 |
| bike | enh_MBLLEN:a | O-R2 | 68 | 0.002256 | identity | identity 0.002256 | 6.1e-02 | 7.1e-10 |
| bike | enh_MBLLEN:a | O-view | 1152 | 0.002114 | identity | identity 0.002114; O-R2 composed 0.002114 | 7.3e-02 | 2.6e-08 |
| bike | enh_MBLLEN:a | O-WB | 70 | 0.002254 | O-R2 | O-R2 0.002254 | 2.3e-10 | 0.0e+00 |
| bike | enh_MBLLEN:a | O-RGB | 132 | 0.002231 | O-R2 | O-R2 0.002231 | 6.9e-06 | 1.5e-09 |
| shrub | GT | O-R2 | 62 | 0.008270 | identity | identity 0.008270 | 6.4e-03 | 3.8e-09 |
| shrub | GT | O-view | 960 | 0.008228 | O-R2 composed | identity 0.008228; O-R2 composed 0.008228 | 0.0e+00 | 0.0e+00 |
| shrub | GT | O-WB | 64 | 0.007682 | O-R2 | O-R2 0.007682 | 1.1e-06 | 3.2e-10 |
| shrub | GT | O-RGB | 126 | 0.007597 | O-R2 | O-R2 0.007597 | 1.6e-05 | 2.1e-08 |
| shrub | enh_zerodce:u | O-R2 | 62 | 0.000362 | identity | identity 0.000362 | 5.7e-04 | 4.1e-07 |
| shrub | enh_zerodce:a | O-R2 | 62 | 0.003154 | identity | identity 0.003154 | 3.4e-02 | 1.7e-09 |
| shrub | enh_zerodce:a | O-view | 960 | 0.003152 | identity | identity 0.003152; O-R2 composed 0.003152 | 3.4e-02 | 1.4e-10 |
| shrub | enh_zerodce:a | O-WB | 64 | 0.002806 | O-R2 | O-R2 0.002806 | 3.3e-05 | 0.0e+00 |
| shrub | enh_zerodce:a | O-RGB | 126 | 0.002799 | O-R2 | O-R2 0.002799 | 1.8e-05 | 1.4e-07 |
| shrub | enh_SCI:u | O-R2 | 62 | 0.000606 | identity | identity 0.000606 | 4.0e-02 | 1.5e-07 |
| shrub | enh_SCI:a | O-R2 | 62 | 0.001191 | identity | identity 0.001191 | 1.4e-01 | 1.0e-10 |
| shrub | enh_SCI:a | O-view | 960 | 0.001191 | identity | identity 0.001191; O-R2 composed 0.001191 | 1.4e-01 | 3.4e-10 |
| shrub | enh_SCI:a | O-WB | 64 | 0.000755 | O-R2 | O-R2 0.000755 | 1.3e-04 | 9.3e-09 |
| shrub | enh_SCI:a | O-RGB | 126 | 0.000721 | O-R2 | O-R2 0.000721 | 0.0e+00 | 0.0e+00 |
| shrub | enh_MBLLEN:u | O-R2 | 62 | 0.005608 | identity | identity 0.005608 | 5.7e-03 | 4.2e-11 |
| shrub | enh_MBLLEN:a | O-R2 | 62 | 0.011290 | identity | identity 0.011290 | 8.1e-03 | 0.0e+00 |
| shrub | enh_MBLLEN:a | O-view | 960 | 0.011247 | O-R2 composed | identity 0.011247; O-R2 composed 0.011247 | 0.0e+00 | 0.0e+00 |
| shrub | enh_MBLLEN:a | O-WB | 64 | 0.009878 | O-R2 | O-R2 0.009878 | 0.0e+00 | 0.0e+00 |
| shrub | enh_MBLLEN:a | O-RGB | 126 | 0.009791 | O-R2 | O-R2 0.009791 | 2.5e-06 | 3.6e-09 |


## Built-in checks (plan section 2)

| scene | GT fits vs A3, max Δ dB | raw T vs A3, max Δ dB | actual vs its rescore, max Δ dB | actual vs A3, Δ dB | m vs CSV mean_pseudo | shapes | anchor max |mean(T_a) − m| | O-WB, O-RGB ≤ O-R2 (all targets) | converged (all fits) | extra L-BFGS passes | targets round trip, max Δ dB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| buu | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 2.9e-08 | True | 2.4e-06 | True | True | 1 | 0.0000 |
| chair | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 3.6e-08 | True | 1.2e-07 | True | True | 3 | 0.0000 |
| sofa | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 3.1e-08 | True | 5.1e-08 | True | True | 3 | 0.0000 |
| bike | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 3.2e-08 | True | 3.2e-08 | True | True | 1 | 0.0000 |
| shrub | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 2.2e-08 | True | 3.9e-07 | True | True | 1 | 0.0000 |
