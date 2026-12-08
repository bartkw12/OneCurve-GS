# A4+ step 1: LOM's untested enhancers (IAT, LLVE, RetinexNet) through A4's pipeline

Readings and guesses logged 2026-12-07 ("A4+ step 1: readings and guesses"), before any code or run. A4's form: anchor T_a = min(1, a T) with mean m (no GT); threshold 0.5 dB bm PSNR; decision scenes buu, chair, sofa, bike; shrub reported only. Zero-DCE refitted as the reproduction check; SCI and MBLLEN from A4's summary. Every number is *measured*; the venue, year and training columns are from the papers. Generated 2026-12-07 22:22 in 956 s by `enhancer_fit_more.py` (9e16586d04bfcf9f), importing `enhancer_fit.py` (f3925e7fa2f0f91c) and `oracle_budget.py` (da444d1cc746d463) unchanged.

## Readings

- **Checks:** all pass; `enhancer_fit.py` and `oracle_budget.py` unchanged; C-rep (Zero-DCE, the GT fits, actual and gray-world against A4's summary) max Δ 0.0000 dB.
- **IAT** (BMVC 2022): Q1 -2.18 (without shrub -3.08) -> **worse**; Q2a +0.60 -> **beats**; Q2b +0.38 -> **level**; Q3 chair -0.43 -> **does not**; Q4 chair n/a, buu n/a; S1 vs Zero-DCE -2.90 (without shrub -3.65) -> **worse**.
- **LLVE** (CVPR 2021): Q1 -3.62 (without shrub -4.36) -> **worse**; Q2a -0.11 -> **level**; Q2b +0.00 -> **level**; Q3 chair +0.07 -> **does not**; Q4 chair n/a, buu n/a; S1 vs Zero-DCE -4.34 (without shrub -4.92) -> **worse**.
- **RetinexNet** (BMVC 2018): Q1 -4.13 (without shrub -5.20) -> **worse**; Q2a +1.66 -> **beats**; Q2b +0.11 -> **level**; Q3 chair +0.27 -> **does not**; Q4 chair 1.04, buu n/a; S1 vs Zero-DCE -4.85 (without shrub -5.77) -> **worse**.
- **Nothing is decided by these:** exploratory, post hoc; H1–H4, A4 and E10 keep their verdicts.


## S2: the six LOM enhancers by publication year (pooled bm PSNR over five scenes; actual = rung2id 24.31)

| enhancer | venue | year | training | raw T (unanchored) | raw T_a | O-R2(T_a) | Q1 O-R2 − actual | Q1 without shrub | O-R2 − O-R2(Zero-DCE) | Q2a O-R2 − raw T_a | source |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MBLLEN | BMVC | 2018 | paired (synthetic) | 25.30 | 25.12 | 24.84 | +0.53 | +0.50 | -0.19 | -0.28 | A4 summary |
| RetinexNet | BMVC | 2018 | paired (LOL) | 18.54 | 18.52 | 20.18 | -4.13 | -5.20 | -4.85 | +1.66 | this run |
| Zero-DCE | CVPR | 2020 | zero-reference | 25.18 | 24.81 | 25.03 | +0.72 | +0.56 | +0.00 | +0.21 | this run (C-rep) |
| LLVE | CVPR | 2021 | paired + temporal consistency | 20.83 | 20.80 | 20.69 | -3.62 | -4.36 | -4.34 | -0.11 | this run |
| IAT | BMVC | 2022 | paired | 21.79 | 21.53 | 22.13 | -2.18 | -3.08 | -2.90 | +0.60 | this run |
| SCI | CVPR | 2022 | unsupervised | 20.09 | 19.91 | 20.31 | -4.00 | -5.20 | -4.72 | +0.40 | A4 summary |


## bm PSNR, Zero-DCE as the target (mean over training views; actual = rung2id, seeds 0–2)

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 26.97 | 27.96 | 26.97 | 27.96 | 27.96 | 27.77 | 27.79 | 27.57 | 30.66 |
| chair | 25.63 | 24.60 | 25.63 | 24.60 | 24.61 | 25.92 | 25.81 | 23.76 | 25.35 |
| sofa | 29.39 | 31.12 | 29.39 | 31.12 | 31.07 | 30.60 | 30.48 | 29.65 | 31.82 |
| bike | 23.54 | 22.80 | 23.05 | 22.39 | 22.40 | 22.43 | 22.42 | 22.83 | 24.11 |
| shrub | 20.36 | 20.63 | 19.03 | 19.07 | 19.07 | 19.19 | 19.19 | 17.73 | 21.03 |
| pooled | 25.18 | 25.42 | 24.81 | 25.03 | 25.02 | 25.18 | 25.14 | 24.31 | 26.59 |
| pooled_no_shrub | 26.38 | 26.62 | 26.26 | 26.52 | 26.51 | 26.68 | 26.63 | 25.95 | 27.98 |


## bm PSNR, IAT as the target (mean over training views; actual = rung2id, seeds 0–2)

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 17.25 | 17.75 | 17.76 | 18.29 | 18.30 | 18.08 | 18.10 | 27.57 | 30.66 |
| chair | 23.41 | 24.05 | 23.40 | 24.03 | 23.93 | 23.57 | 23.60 | 23.76 | 25.35 |
| sofa | 24.40 | 26.41 | 24.46 | 26.36 | 24.72 | 26.38 | 25.98 | 29.65 | 31.82 |
| bike | 22.91 | 23.82 | 22.19 | 22.80 | 22.49 | 22.83 | 22.79 | 22.83 | 24.11 |
| shrub | 20.98 | 20.19 | 19.85 | 19.17 | 19.30 | 19.27 | 19.25 | 17.73 | 21.03 |
| pooled | 21.79 | 22.44 | 21.53 | 22.13 | 21.75 | 22.03 | 21.94 | 24.31 | 26.59 |
| pooled_no_shrub | 21.99 | 23.01 | 21.95 | 22.87 | 22.36 | 22.71 | 22.62 | 25.95 | 27.98 |


## bm PSNR, LLVE as the target (mean over training views; actual = rung2id, seeds 0–2)

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 21.16 | 21.07 | 21.16 | 21.07 | 21.07 | 21.11 | 21.13 | 27.57 | 30.66 |
| chair | 21.00 | 20.87 | 21.00 | 20.87 | 20.86 | 20.92 | 20.94 | 23.76 | 25.35 |
| sofa | 22.88 | 22.98 | 22.88 | 22.98 | 22.98 | 22.98 | 22.97 | 29.65 | 31.82 |
| bike | 21.84 | 21.55 | 21.73 | 21.45 | 21.45 | 21.49 | 21.49 | 22.83 | 24.11 |
| shrub | 17.25 | 17.10 | 17.20 | 17.06 | 17.06 | 17.17 | 17.18 | 17.73 | 21.03 |
| pooled | 20.83 | 20.72 | 20.80 | 20.69 | 20.69 | 20.74 | 20.74 | 24.31 | 26.59 |
| pooled_no_shrub | 21.72 | 21.62 | 21.69 | 21.59 | 21.59 | 21.63 | 21.63 | 25.95 | 27.98 |


## bm PSNR, RetinexNet as the target (mean over training views; actual = rung2id, seeds 0–2)

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 16.80 | 20.16 | 16.80 | 20.16 | 20.35 | 18.37 | 18.76 | 27.57 | 30.66 |
| chair | 18.05 | 18.13 | 18.05 | 18.13 | 18.13 | 18.41 | 18.40 | 23.76 | 25.35 |
| sofa | 22.16 | 25.43 | 22.16 | 25.43 | 24.69 | 24.91 | 24.22 | 29.65 | 31.82 |
| bike | 19.16 | 19.27 | 19.16 | 19.27 | 19.27 | 19.31 | 19.28 | 22.83 | 24.11 |
| shrub | 16.55 | 18.09 | 16.43 | 17.89 | 17.89 | 17.42 | 17.65 | 17.73 | 21.03 |
| pooled | 18.54 | 20.22 | 18.52 | 20.18 | 20.07 | 19.68 | 19.66 | 24.31 | 26.59 |
| pooled_no_shrub | 19.04 | 20.75 | 19.04 | 20.75 | 20.61 | 20.25 | 20.16 | 25.95 | 27.98 |


## Raw PSNR, Zero-DCE as the target

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 17.96 | 18.00 | 21.17 | 21.59 | 21.57 | 21.49 | 21.48 | 21.25 | 30.66 |
| chair | 12.44 | 12.40 | 19.93 | 19.60 | 19.60 | 20.06 | 20.02 | 20.52 | 25.35 |
| sofa | 14.06 | 14.07 | 24.96 | 25.62 | 25.60 | 25.44 | 25.40 | 25.36 | 31.82 |
| bike | 10.45 | 10.42 | 16.31 | 16.20 | 16.21 | 16.20 | 16.20 | 16.99 | 24.11 |
| shrub | 12.78 | 12.78 | 11.18 | 11.27 | 11.27 | 11.30 | 11.29 | 11.88 | 21.07 |
| pooled | 13.54 | 13.53 | 18.71 | 18.85 | 18.85 | 18.90 | 18.88 | 19.20 | 26.60 |
| pooled_no_shrub | 13.73 | 13.72 | 20.59 | 20.75 | 20.75 | 20.80 | 20.77 | 21.03 | 27.99 |


## Raw PSNR, IAT as the target

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 14.07 | 14.17 | 14.50 | 14.84 | 14.84 | 14.72 | 14.75 | 21.25 | 30.66 |
| chair | 18.47 | 18.72 | 19.18 | 19.42 | 19.46 | 19.18 | 19.20 | 20.52 | 25.35 |
| sofa | 17.04 | 17.40 | 20.02 | 21.08 | 20.15 | 21.08 | 20.85 | 25.36 | 31.82 |
| bike | 13.62 | 13.74 | 16.63 | 17.02 | 16.83 | 17.04 | 17.02 | 16.99 | 24.11 |
| shrub | 14.48 | 14.23 | 12.68 | 12.70 | 12.76 | 12.72 | 12.71 | 11.88 | 21.07 |
| pooled | 15.54 | 15.65 | 16.60 | 17.01 | 16.81 | 16.95 | 16.91 | 19.20 | 26.60 |
| pooled_no_shrub | 15.80 | 16.01 | 17.58 | 18.09 | 17.82 | 18.00 | 17.96 | 21.03 | 27.99 |


## Raw PSNR, LLVE as the target

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 20.62 | 20.55 | 19.51 | 19.45 | 19.45 | 19.48 | 19.49 | 21.25 | 30.66 |
| chair | 15.18 | 15.15 | 19.33 | 19.22 | 19.22 | 19.27 | 19.28 | 20.52 | 25.35 |
| sofa | 17.69 | 17.71 | 22.11 | 22.21 | 22.21 | 22.21 | 22.20 | 25.36 | 31.82 |
| bike | 13.98 | 13.93 | 17.03 | 16.93 | 16.93 | 16.95 | 16.95 | 16.99 | 24.11 |
| shrub | 16.22 | 15.91 | 12.52 | 12.66 | 12.66 | 12.70 | 12.70 | 11.88 | 21.07 |
| pooled | 16.74 | 16.65 | 18.10 | 18.10 | 18.10 | 18.12 | 18.12 | 19.20 | 26.60 |
| pooled_no_shrub | 16.87 | 16.83 | 19.49 | 19.45 | 19.45 | 19.48 | 19.48 | 21.03 | 27.99 |


## Raw PSNR, RetinexNet as the target

| scene | raw T (unanchored) | O-R2(T) (unanchored) | raw T_a | O-R2 | O-view | O-WB | O-RGB | actual | O-R2(GT) |
|---|---|---|---|---|---|---|---|---|---|
| buu | 16.61 | 19.17 | 15.30 | 18.71 | 18.73 | 16.89 | 17.21 | 21.25 | 30.66 |
| chair | 16.86 | 16.84 | 16.96 | 17.15 | 17.15 | 17.34 | 17.32 | 20.52 | 25.35 |
| sofa | 18.12 | 18.72 | 18.90 | 20.58 | 20.18 | 20.38 | 20.30 | 25.36 | 31.82 |
| bike | 18.14 | 18.13 | 15.75 | 16.01 | 16.01 | 16.03 | 16.00 | 16.99 | 24.11 |
| shrub | 15.66 | 16.36 | 11.26 | 12.43 | 12.42 | 12.00 | 12.08 | 11.88 | 21.07 |
| pooled | 17.08 | 17.84 | 15.63 | 16.98 | 16.90 | 16.53 | 16.58 | 19.20 | 26.60 |
| pooled_no_shrub | 17.43 | 18.21 | 16.73 | 18.11 | 18.02 | 17.66 | 17.71 | 21.03 | 27.99 |


## Gaps, Zero-DCE (dB bm PSNR)

| scene | Q1 O-R2 − actual | Q2a O-R2 − raw T_a | Q2b O-R2 − O-view | Q3 O-RGB − O-R2 | O-WB − O-R2 |
|---|---|---|---|---|---|
| buu | +0.39 | +1.00 | +0.00 | -0.17 | -0.19 |
| chair | +0.84 | -1.03 | -0.01 | +1.22 | +1.33 |
| sofa | +1.47 | +1.72 | +0.05 | -0.64 | -0.52 |
| bike | -0.44 | -0.66 | -0.02 | +0.03 | +0.04 |
| shrub | +1.34 | +0.03 | +0.00 | +0.12 | +0.12 |
| pooled | +0.72 | +0.21 | +0.01 | +0.11 | +0.15 |
| pooled_no_shrub | +0.56 | +0.26 | +0.01 | +0.11 | +0.16 |


## Gaps, IAT (dB bm PSNR)

| scene | Q1 O-R2 − actual | Q2a O-R2 − raw T_a | Q2b O-R2 − O-view | Q3 O-RGB − O-R2 | O-WB − O-R2 | S1 O-R2 − O-R2(Zero-DCE) |
|---|---|---|---|---|---|---|
| buu | -9.28 | +0.53 | -0.01 | -0.19 | -0.21 | -9.67 |
| chair | +0.27 | +0.64 | +0.11 | -0.43 | -0.46 | -0.56 |
| sofa | -3.29 | +1.90 | +1.64 | -0.38 | +0.02 | -4.76 |
| bike | -0.03 | +0.61 | +0.31 | -0.01 | +0.02 | +0.41 |
| shrub | +1.45 | -0.68 | -0.13 | +0.07 | +0.10 | +0.11 |
| pooled | -2.18 | +0.60 | +0.38 | -0.19 | -0.11 | -2.90 |
| pooled_no_shrub | -3.08 | +0.92 | +0.51 | -0.25 | -0.16 | -3.65 |


## Gaps, LLVE (dB bm PSNR)

| scene | Q1 O-R2 − actual | Q2a O-R2 − raw T_a | Q2b O-R2 − O-view | Q3 O-RGB − O-R2 | O-WB − O-R2 | S1 O-R2 − O-R2(Zero-DCE) |
|---|---|---|---|---|---|---|
| buu | -6.49 | -0.08 | +0.00 | +0.06 | +0.04 | -6.89 |
| chair | -2.89 | -0.14 | +0.00 | +0.07 | +0.05 | -3.73 |
| sofa | -6.67 | +0.10 | +0.01 | -0.01 | -0.00 | -8.14 |
| bike | -1.38 | -0.29 | -0.00 | +0.04 | +0.04 | -0.94 |
| shrub | -0.66 | -0.14 | -0.00 | +0.12 | +0.11 | -2.00 |
| pooled | -3.62 | -0.11 | +0.00 | +0.06 | +0.05 | -4.34 |
| pooled_no_shrub | -4.36 | -0.10 | +0.00 | +0.04 | +0.03 | -4.92 |


## Gaps, RetinexNet (dB bm PSNR)

| scene | Q1 O-R2 − actual | Q2a O-R2 − raw T_a | Q2b O-R2 − O-view | Q3 O-RGB − O-R2 | O-WB − O-R2 | S1 O-R2 − O-R2(Zero-DCE) |
|---|---|---|---|---|---|---|
| buu | -7.40 | +3.37 | -0.18 | -1.40 | -1.80 | -7.80 |
| chair | -5.63 | +0.08 | -0.00 | +0.27 | +0.28 | -6.47 |
| sofa | -4.22 | +3.28 | +0.74 | -1.22 | -0.53 | -5.69 |
| bike | -3.56 | +0.12 | +0.00 | +0.01 | +0.04 | -3.11 |
| shrub | +0.16 | +1.46 | -0.00 | -0.24 | -0.47 | -1.18 |
| pooled | -4.13 | +1.66 | +0.11 | -0.52 | -0.49 | -4.85 |
| pooled_no_shrub | -5.20 | +1.71 | +0.14 | -0.59 | -0.50 | -5.77 |


## Anchor: m (rung2id's pseudo-target mean), the enhancers' means, the gain a and the clipped share

| scene | m | mean T, Zero-DCE | mean T, IAT | mean T, LLVE | mean T, RetinexNet | gain a, Zero-DCE | gain a, IAT | gain a, LLVE | gain a, RetinexNet | clipped, Zero-DCE | clipped, IAT | clipped, LLVE | clipped, RetinexNet |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| buu | 0.5660 | 0.382 | 0.297 | 0.472 | 0.454 | 1.483 | 1.999 | 1.200 | 1.248 | 0.0000 | 0.2240 | 0.0000 | 0.0001 |
| chair | 0.5961 | 0.298 | 0.434 | 0.389 | 0.462 | 2.003 | 1.373 | 1.534 | 1.291 | 0.0014 | 0.0031 | 0.0000 | 0.0000 |
| sofa | 0.5874 | 0.357 | 0.403 | 0.447 | 0.465 | 1.645 | 1.463 | 1.314 | 1.264 | 0.0000 | 0.0338 | 0.0000 | 0.0000 |
| bike | 0.6103 | 0.200 | 0.289 | 0.316 | 0.436 | 3.127 | 2.155 | 1.934 | 1.400 | 0.0437 | 0.0674 | 0.0141 | 0.0001 |
| shrub | 0.5797 | 0.173 | 0.227 | 0.318 | 0.304 | 3.714 | 2.641 | 1.824 | 1.916 | 0.2173 | 0.1013 | 0.0063 | 0.0257 |


## S3: drift index D = fit MSE of O-R2 / fit MSE of O-view, anchored targets (SCI, MBLLEN from A4)

| scene | D(GT) | D(MBLLEN) | D(RetinexNet) | D(Zero-DCE) | D(LLVE) | D(IAT) | D(SCI) |
|---|---|---|---|---|---|---|---|
| buu | 1.049 | 1.058 | 1.052 | 1.027 | 1.033 | 1.008 | 1.010 |
| chair | 1.014 | 1.069 | 1.024 | 1.006 | 1.009 | 1.637 | 1.041 |
| sofa | 1.013 | 1.116 | 1.130 | 1.014 | 1.014 | 3.184 | 1.010 |
| bike | 1.002 | 1.067 | 1.002 | 1.015 | 1.005 | 1.317 | 1.000 |
| shrub | 1.005 | 1.004 | 1.002 | 1.000 | 1.000 | 1.038 | 1.000 |


## Fits: parameters, training MSE (to the target), start kept, convergence

| scene | target | class | params | fit MSE | start (chosen) | last-10% change (rel.) | extra L-BFGS passes |
|---|---|---|---|---|---|---|---|
| buu | GT | O-R2 | 54 | 0.000868 | identity | 1.1e-08 | 0 |
| buu | GT | O-view | 704 | 0.000827 | O-R2 composed | 0.0e+00 | 0 |
| buu | GT | O-WB | 56 | 0.000793 | O-R2 | 0.0e+00 | 0 |
| buu | GT | O-RGB | 118 | 0.000688 | O-R2 | 2.0e-07 | 0 |
| buu | enh_zerodce:u | O-R2 | 54 | 0.000616 | identity | 1.2e-07 | 0 |
| buu | enh_zerodce:a | O-R2 | 54 | 0.001355 | identity | 1.3e-08 | 0 |
| buu | enh_zerodce:a | O-view | 704 | 0.001320 | O-R2 composed | 1.1e-07 | 0 |
| buu | enh_zerodce:a | O-WB | 56 | 0.001009 | O-R2 | 0.0e+00 | 0 |
| buu | enh_zerodce:a | O-RGB | 118 | 0.000825 | O-R2 | 4.5e-07 | 0 |
| buu | enh_IAT:u | O-R2 | 54 | 0.000716 | identity | 7.7e-07 | 0 |
| buu | enh_IAT:a | O-R2 | 54 | 0.002455 | identity | 2.7e-07 | 0 |
| buu | enh_IAT:a | O-view | 704 | 0.002436 | identity | 4.1e-08 | 0 |
| buu | enh_IAT:a | O-WB | 56 | 0.001654 | O-R2 | 0.0e+00 | 0 |
| buu | enh_IAT:a | O-RGB | 118 | 0.001573 | O-R2 | 2.3e-07 | 0 |
| buu | enh_LLVE:u | O-R2 | 54 | 0.000259 | identity | 4.2e-08 | 0 |
| buu | enh_LLVE:a | O-R2 | 54 | 0.000372 | identity | 1.4e-08 | 0 |
| buu | enh_LLVE:a | O-view | 704 | 0.000361 | identity | 1.6e-07 | 0 |
| buu | enh_LLVE:a | O-WB | 56 | 0.000322 | O-R2 | 4.5e-07 | 0 |
| buu | enh_LLVE:a | O-RGB | 118 | 0.000261 | O-R2 | 0.0e+00 | 0 |
| buu | enh_RetiNexNet:u | O-R2 | 54 | 0.011980 | identity | 0.0e+00 | 0 |
| buu | enh_RetiNexNet:a | O-R2 | 54 | 0.018656 | identity | 0.0e+00 | 0 |
| buu | enh_RetiNexNet:a | O-view | 704 | 0.017730 | O-R2 composed | 2.3e-09 | 0 |
| buu | enh_RetiNexNet:a | O-WB | 56 | 0.009749 | O-R2 | 0.0e+00 | 0 |
| buu | enh_RetiNexNet:a | O-RGB | 118 | 0.009429 | O-R2 | 0.0e+00 | 0 |
| chair | GT | O-R2 | 75 | 0.002957 | identity | 8.4e-07 | 0 |
| chair | GT | O-view | 1376 | 0.002916 | O-R2 composed | 5.7e-08 | 0 |
| chair | GT | O-WB | 77 | 0.000963 | O-R2 | 0.0e+00 | 0 |
| chair | GT | O-RGB | 139 | 0.000908 | O-R2 | 3.2e-07 | 0 |
| chair | enh_zerodce:u | O-R2 | 75 | 0.000174 | identity | 5.3e-08 | 0 |
| chair | enh_zerodce:a | O-R2 | 75 | 0.000698 | identity | 3.5e-08 | 0 |
| chair | enh_zerodce:a | O-view | 1376 | 0.000694 | O-R2 composed | 0.0e+00 | 0 |
| chair | enh_zerodce:a | O-WB | 77 | 0.000488 | O-R2 | 0.0e+00 | 0 |
| chair | enh_zerodce:a | O-RGB | 139 | 0.000461 | O-R2 | 3.3e-09 | 0 |
| chair | enh_IAT:u | O-R2 | 75 | 0.000364 | identity | 2.0e-07 | 0 |
| chair | enh_IAT:a | O-R2 | 75 | 0.000683 | identity | 1.4e-08 | 0 |
| chair | enh_IAT:a | O-view | 1376 | 0.000417 | identity | 2.4e-07 | 0 |
| chair | enh_IAT:a | O-WB | 77 | 0.000655 | O-R2 | 8.6e-09 | 0 |
| chair | enh_IAT:a | O-RGB | 139 | 0.000617 | O-R2 | 0.0e+00 | 0 |
| chair | enh_LLVE:u | O-R2 | 75 | 0.000079 | identity | 9.7e-09 | 0 |
| chair | enh_LLVE:a | O-R2 | 75 | 0.000187 | identity | 4.6e-08 | 0 |
| chair | enh_LLVE:a | O-view | 1376 | 0.000185 | O-R2 composed | 0.0e+00 | 0 |
| chair | enh_LLVE:a | O-WB | 77 | 0.000182 | O-R2 | 2.5e-07 | 0 |
| chair | enh_LLVE:a | O-RGB | 139 | 0.000164 | O-R2 | 5.1e-07 | 0 |
| chair | enh_RetiNexNet:u | O-R2 | 75 | 0.002566 | identity | 1.6e-09 | 0 |
| chair | enh_RetiNexNet:a | O-R2 | 75 | 0.004277 | identity | 0.0e+00 | 0 |
| chair | enh_RetiNexNet:a | O-view | 1376 | 0.004177 | O-R2 composed | 2.6e-08 | 0 |
| chair | enh_RetiNexNet:a | O-WB | 77 | 0.002068 | O-R2 | 0.0e+00 | 0 |
| chair | enh_RetiNexNet:a | O-RGB | 139 | 0.001928 | O-R2 | 2.6e-07 | 0 |
| sofa | GT | O-R2 | 61 | 0.000660 | identity | 1.8e-07 | 0 |
| sofa | GT | O-view | 928 | 0.000652 | O-R2 composed | 1.4e-07 | 0 |
| sofa | GT | O-WB | 63 | 0.000657 | O-R2 | 0.0e+00 | 0 |
| sofa | GT | O-RGB | 125 | 0.000624 | O-R2 | 2.1e-07 | 0 |
| sofa | enh_zerodce:u | O-R2 | 61 | 0.000207 | identity | 2.6e-07 | 1 |
| sofa | enh_zerodce:a | O-R2 | 61 | 0.000561 | identity | 4.1e-08 | 0 |
| sofa | enh_zerodce:a | O-view | 928 | 0.000554 | O-R2 composed | 3.2e-07 | 0 |
| sofa | enh_zerodce:a | O-WB | 63 | 0.000472 | O-R2 | 8.5e-07 | 0 |
| sofa | enh_zerodce:a | O-RGB | 125 | 0.000446 | O-R2 | 1.3e-07 | 0 |
| sofa | enh_IAT:u | O-R2 | 61 | 0.000540 | identity | 4.2e-07 | 0 |
| sofa | enh_IAT:a | O-R2 | 61 | 0.001121 | identity | 0.0e+00 | 0 |
| sofa | enh_IAT:a | O-view | 928 | 0.000352 | identity | 5.2e-07 | 0 |
| sofa | enh_IAT:a | O-WB | 63 | 0.001109 | O-R2 | 4.9e-08 | 0 |
| sofa | enh_IAT:a | O-RGB | 125 | 0.000982 | O-R2 | 0.0e+00 | 0 |
| sofa | enh_LLVE:u | O-R2 | 61 | 0.000145 | identity | 0.0e+00 | 0 |
| sofa | enh_LLVE:a | O-R2 | 61 | 0.000251 | identity | 0.0e+00 | 0 |
| sofa | enh_LLVE:a | O-view | 928 | 0.000247 | identity | 5.5e-07 | 0 |
| sofa | enh_LLVE:a | O-WB | 63 | 0.000248 | O-R2 | 0.0e+00 | 0 |
| sofa | enh_LLVE:a | O-RGB | 125 | 0.000227 | O-R2 | 7.5e-07 | 0 |
| sofa | enh_RetiNexNet:u | O-R2 | 61 | 0.002247 | identity | 8.4e-08 | 0 |
| sofa | enh_RetiNexNet:a | O-R2 | 61 | 0.003588 | identity | 2.8e-07 | 0 |
| sofa | enh_RetiNexNet:a | O-view | 928 | 0.003176 | O-R2 composed | 4.6e-08 | 0 |
| sofa | enh_RetiNexNet:a | O-WB | 63 | 0.003455 | O-R2 | 0.0e+00 | 0 |
| sofa | enh_RetiNexNet:a | O-RGB | 125 | 0.002941 | O-R2 | 0.0e+00 | 0 |
| bike | GT | O-R2 | 68 | 0.003930 | identity | 1.9e-11 | 0 |
| bike | GT | O-view | 1152 | 0.003922 | O-R2 composed | 0.0e+00 | 0 |
| bike | GT | O-WB | 70 | 0.003804 | O-R2 | 1.4e-07 | 0 |
| bike | GT | O-RGB | 132 | 0.003767 | O-R2 | 2.9e-07 | 0 |
| bike | enh_zerodce:u | O-R2 | 68 | 0.000270 | identity | 3.6e-08 | 1 |
| bike | enh_zerodce:a | O-R2 | 68 | 0.002354 | identity | 0.0e+00 | 0 |
| bike | enh_zerodce:a | O-view | 1152 | 0.002318 | O-R2 composed | 7.6e-09 | 0 |
| bike | enh_zerodce:a | O-WB | 70 | 0.002098 | O-R2 | 2.7e-09 | 0 |
| bike | enh_zerodce:a | O-RGB | 132 | 0.002097 | O-R2 | 8.7e-08 | 0 |
| bike | enh_IAT:u | O-R2 | 68 | 0.000613 | identity | 4.9e-07 | 0 |
| bike | enh_IAT:a | O-R2 | 68 | 0.001902 | identity | 0.0e+00 | 0 |
| bike | enh_IAT:a | O-view | 1152 | 0.001444 | O-R2 composed | 1.1e-07 | 0 |
| bike | enh_IAT:a | O-WB | 70 | 0.001695 | O-R2 | 0.0e+00 | 0 |
| bike | enh_IAT:a | O-RGB | 132 | 0.001669 | O-R2 | 0.0e+00 | 0 |
| bike | enh_LLVE:u | O-R2 | 68 | 0.000204 | identity | 4.1e-07 | 1 |
| bike | enh_LLVE:a | O-R2 | 68 | 0.000760 | identity | 4.3e-08 | 0 |
| bike | enh_LLVE:a | O-view | 1152 | 0.000757 | identity | 5.0e-07 | 0 |
| bike | enh_LLVE:a | O-WB | 70 | 0.000722 | O-R2 | 0.0e+00 | 0 |
| bike | enh_LLVE:a | O-RGB | 132 | 0.000698 | O-R2 | 0.0e+00 | 0 |
| bike | enh_RetiNexNet:u | O-R2 | 68 | 0.002933 | identity | 1.2e-07 | 0 |
| bike | enh_RetiNexNet:a | O-R2 | 68 | 0.005747 | identity | 7.9e-09 | 0 |
| bike | enh_RetiNexNet:a | O-view | 1152 | 0.005737 | O-R2 composed | 2.3e-08 | 0 |
| bike | enh_RetiNexNet:a | O-WB | 70 | 0.005627 | O-R2 | 0.0e+00 | 0 |
| bike | enh_RetiNexNet:a | O-RGB | 132 | 0.005480 | O-R2 | 4.6e-08 | 0 |
| shrub | GT | O-R2 | 62 | 0.008270 | identity | 3.8e-09 | 0 |
| shrub | GT | O-view | 960 | 0.008228 | O-R2 composed | 0.0e+00 | 0 |
| shrub | GT | O-WB | 64 | 0.007682 | O-R2 | 3.2e-10 | 0 |
| shrub | GT | O-RGB | 126 | 0.007597 | O-R2 | 2.1e-08 | 0 |
| shrub | enh_zerodce:u | O-R2 | 62 | 0.000362 | identity | 4.1e-07 | 1 |
| shrub | enh_zerodce:a | O-R2 | 62 | 0.003154 | identity | 1.7e-09 | 0 |
| shrub | enh_zerodce:a | O-view | 960 | 0.003152 | identity | 1.4e-10 | 0 |
| shrub | enh_zerodce:a | O-WB | 64 | 0.002806 | O-R2 | 0.0e+00 | 0 |
| shrub | enh_zerodce:a | O-RGB | 126 | 0.002799 | O-R2 | 1.4e-07 | 0 |
| shrub | enh_IAT:u | O-R2 | 62 | 0.001819 | identity | 5.6e-08 | 0 |
| shrub | enh_IAT:a | O-R2 | 62 | 0.011663 | identity | 2.2e-10 | 0 |
| shrub | enh_IAT:a | O-view | 960 | 0.011233 | identity | 2.2e-08 | 0 |
| shrub | enh_IAT:a | O-WB | 64 | 0.011167 | O-R2 | 0.0e+00 | 0 |
| shrub | enh_IAT:a | O-RGB | 126 | 0.011026 | O-R2 | 5.0e-10 | 0 |
| shrub | enh_LLVE:u | O-R2 | 62 | 0.003314 | identity | 2.0e-07 | 0 |
| shrub | enh_LLVE:a | O-R2 | 62 | 0.011025 | identity | 2.1e-09 | 0 |
| shrub | enh_LLVE:a | O-view | 960 | 0.011021 | O-R2 composed | 0.0e+00 | 0 |
| shrub | enh_LLVE:a | O-WB | 64 | 0.010522 | O-R2 | 0.0e+00 | 0 |
| shrub | enh_LLVE:a | O-RGB | 126 | 0.010395 | O-R2 | 0.0e+00 | 0 |
| shrub | enh_RetiNexNet:u | O-R2 | 62 | 0.005942 | identity | 3.2e-09 | 0 |
| shrub | enh_RetiNexNet:a | O-R2 | 62 | 0.021377 | identity | 8.1e-11 | 0 |
| shrub | enh_RetiNexNet:a | O-view | 960 | 0.021324 | O-R2 composed | 0.0e+00 | 0 |
| shrub | enh_RetiNexNet:a | O-WB | 64 | 0.012719 | O-R2 | 0.0e+00 | 0 |
| shrub | enh_RetiNexNet:a | O-RGB | 126 | 0.011980 | O-R2 | 0.0e+00 | 0 |


## Checks (A4's, and C-rep against A4's summary)

| scene | GT fits vs A3, max Δ dB | raw T vs A3 (4 enhancers), max Δ dB | actual vs its rescore, max Δ dB | anchor max |mean(T_a) − m| | O-WB, O-RGB ≤ O-R2 (all targets) | converged (all fits) | C-rep vs A4 summary | all pass |
|---|---|---|---|---|---|---|---|---|
| buu | 0.0000 | 0.0000 | 0.0000 | 1.9e-07 | True | True | 13 scores, max Δ 0.0000 dB; gain Δ 0.0e+00; m Δ 0.0e+00 | True |
| chair | 0.0000 | 0.0000 | 0.0000 | 1.1e-07 | True | True | 13 scores, max Δ 0.0000 dB; gain Δ 0.0e+00; m Δ 0.0e+00 | True |
| sofa | 0.0000 | 0.0000 | 0.0000 | 9.8e-08 | True | True | 13 scores, max Δ 0.0000 dB; gain Δ 0.0e+00; m Δ 0.0e+00 | True |
| bike | 0.0000 | 0.0000 | 0.0000 | 2.7e-07 | True | True | 13 scores, max Δ 0.0000 dB; gain Δ 0.0e+00; m Δ 0.0e+00 | True |
| shrub | 0.0000 | 0.0000 | 0.0000 | 2.1e-06 | True | True | 13 scores, max Δ 0.0000 dB; gain Δ 0.0e+00; m Δ 0.0e+00 | True |
