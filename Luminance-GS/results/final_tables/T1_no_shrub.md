### T1_no_shrub: Main results, pooled over the four decision scenes (buu, chair, sofa, bike)

| Data | Model | bm PSNR | raw PSNR | SSIM | LPIPS | Curve params | Min/run |
|---|---|---|---|---|---|---|---|
| LOM low-light | official | 22.90 ± 0.16 | 20.05 ± 0.21 | 0.8499 ± 0.0019 | 0.3022 ± 0.0057 | 255,343–255,448 | 12.3 |
| LOM low-light | detach | 24.55 ± 0.08 | 19.97 ± 0.18 | 0.8561 ± 0.0018 | 0.2660 ± 0.0014 | 255,343–255,448 | 7.6 |
| LOM low-light | rung2 | 24.48 ± 0.08 | 19.85 ± 0.21 | 0.8558 ± 0.0013 | 0.2565 ± 0.0029 | 55–76 | 4.1 |
| LOM low-light | rung2id | 25.02 ± 0.09 | 20.12 ± 0.16 | 0.8700 ± 0.0001 | 0.2441 ± 0.0018 | 55–76 | 4.0 |
| varying exposure, ±1 stop (M1) | official | 19.86 ± 0.33 | 17.76 ± 0.65 | 0.8174 ± 0.0038 | 0.3589 ± 0.0080 | 255,343–255,448 | 12.8 |
| varying exposure, ±1 stop (M1) | detach | 22.11 ± 0.91 | 18.63 ± 1.41 | 0.8310 ± 0.0156 | 0.3090 ± 0.0212 | 255,343–255,448 | 7.8 |
| varying exposure, ±1 stop (M1) | rung2 | 24.30 ± 0.14 | 19.79 ± 0.11 | 0.8450 ± 0.0038 | 0.2578 ± 0.0083 | 55–76 | 4.2 |
| varying exposure, ±1 stop (M1) | rung2id | 25.05 ± 0.17 | 20.18 ± 0.12 | 0.8620 ± 0.0011 | 0.2400 ± 0.0027 | 55–76 | 3.9 |
| varying exposure, ±2 stops (E9) | official | not run | not run | not run | not run | — | — |
| varying exposure, ±2 stops (E9) | detach | 18.89 ± 0.46 | 16.63 ± 0.31 | 0.7744 ± 0.0132 | 0.3900 ± 0.0284 | 255,343–255,448 | 6.9 |
| varying exposure, ±2 stops (E9) | rung2 | 23.52 ± 0.56 | 20.08 ± 0.10 | 0.8294 ± 0.0066 | 0.2814 ± 0.0124 | 55–76 | 4.1 |
| varying exposure, ±2 stops (E9) | rung2id | 24.38 ± 0.24 | 20.63 ± 0.22 | 0.8502 ± 0.0033 | 0.2514 ± 0.0082 | 55–76 | 4.1 |
| LOM overexposure (E6) | official | 22.00 ± 0.12 | 21.20 ± 0.07 | 0.8557 ± 0.0013 | 0.2322 ± 0.0055 | 255,343–255,448 | 10.7 |
| LOM overexposure (E6) | detach | 20.52 ± 0.12 | 18.95 ± 0.01 | 0.8335 ± 0.0007 | 0.2266 ± 0.0028 | 255,343–255,448 | 7.1 |
| LOM overexposure (E6) | rung2 | 18.96 ± 0.02 | 19.09 ± 0.02 | 0.8142 ± 0.0008 | 0.2378 ± 0.0002 | 55–76 | 4.3 |
| LOM overexposure (E6) | rung2id | 19.04 ± 0.05 | 19.07 ± 0.04 | 0.8181 ± 0.0009 | 0.2356 ± 0.0010 | 55–76 | 4.3 |

- Source: per-run rescore/val_summary.json (seeds 0–2), via rung2_ablation.load_arm; checked against the summaries
