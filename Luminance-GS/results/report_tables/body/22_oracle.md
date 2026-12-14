**TABLE XXII.** Oracle Error Budget (A3): Curve Classes Fitted to the Ground Truth

| Class | What | buu | chair | sofa | bike | shrub | Pooled | W/o shrub |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| *(a) Fitted to the ground truth (bounds)* | | | | | | | | |
| O-R2 | one shared curve + exposure (Rung 2's class) | 30.66 | 25.35 | 31.82 | 24.11 | 21.03 | 26.59 | 27.98 |
| O-view | one curve per view | 30.87 | 25.41 | 31.88 | 24.12 | 21.06 | 26.67 | 28.07 |
| O-R3 | two zone curves (Rung 3's class) | 31.15 | 25.97 | 32.08 | 24.21 | 21.06 | 26.90 | 28.35 |
| O-lum | one curve on luminance | 24.81 | 26.09 | 28.46 | 24.60 | 20.77 | 24.95 | 25.99 |
| O-RGB | one curve per channel | 31.68 | 30.48 | 32.06 | 24.30 | 21.41 | 27.98 | 29.63 |
| *(b) Trained model (no ground truth)* | | | | | | | | |
| actual | `rung2id`'s own pseudo-targets | 27.57 | 23.76 | 29.65 | 22.83 | 17.73 | 24.31 | 25.95 |

Note: Pseudo-target bm PSNR (dB) against the ground truth of the training views. bm PSNR: brightness-matched PSNR (PSNR after scaling the image to the ground truth's mean brightness). (a) CPU least-squares fits of each curve class to the ground truth: bounds, not methods. (b) The final pseudo-targets of the trained `rung2id` runs, mean over seeds 0–2. These are 2D images, not renders; the fits in (a) are deterministic, so they have no seed noise.  
