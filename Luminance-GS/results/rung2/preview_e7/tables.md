# E7 preview: the exact final pseudo-targets of rung2idmix (0.5 rgb + 0.5 luminance of rung2id's curves)

Seeds 0, 1, 2; training views only, scored as the re-score does. Generated 2026-12-03 14:24 by `e7_preview.py` (9b79973447f40db9). Every number is *measured*.

**Built-in check** (rgb vs rung2id's re-score, luminance vs rung2idlum's; |Δ pseudo bm| < 5e-05 dB): **pass** (max 7.6e-06 dB).

**Gate** (mix below rgb in every decision scene on both sets): **does not fire**.

## Predictions (decision scenes; logged with this file's sha256 before the batch)

| set / scene | mix − rgb, pseudo bm PSNR (dB) | sign | sat ratio rgb / mix / luminance | mix between |
|---|---|---|---|---|
| lom/buu | -0.041 | - | 0.873 / 1.084 / 1.271 | yes |
| lom/chair | +0.812 | + | 0.465 / 0.626 / 0.770 | yes |
| lom/sofa | +0.236 | + | 0.861 / 1.110 / 1.339 | yes |
| lom/bike | +0.685 | + | 0.626 / 0.842 / 1.036 | yes |
| vexp/buu | -0.610 | - | 0.920 / 1.122 / 1.301 | yes |
| vexp/chair | +0.626 | + | 0.499 / 0.656 / 0.797 | yes |
| vexp/sofa | -0.561 | - | 0.940 / 1.179 / 1.398 | yes |
| vexp/bike | +0.593 | + | 0.664 / 0.870 / 1.056 | yes |

## Pseudo-targets per scene (mean over views, then seeds)

| set / scene | mode | pseudo bm PSNR | raw PSNR | sat ratio | hue err (°) | angle err (°) | clipped share |
|---|---|---|---|---|---|---|---|
| lom/buu | rgb | 27.57 | 21.25 | 0.873 | 8.77 | 3.13 | 0.0000 |
| lom/buu | luminance | 24.76 | 18.84 | 1.271 | 6.39 | 4.92 | 0.0826 |
| lom/buu | mix | 27.53 | 20.39 | 1.084 | 7.10 | 3.27 | 0.0826 |
| lom/chair | rgb | 23.76 | 20.52 | 0.465 | 21.46 | 6.06 | 0.0000 |
| lom/chair | luminance | 24.48 | 20.07 | 0.770 | 22.75 | 5.39 | 0.0103 |
| lom/chair | mix | 24.57 | 20.55 | 0.626 | 22.24 | 5.28 | 0.0103 |
| lom/sofa | rgb | 29.65 | 25.36 | 0.861 | 8.07 | 2.34 | 0.0000 |
| lom/sofa | luminance | 27.99 | 24.01 | 1.339 | 7.63 | 3.12 | 0.0001 |
| lom/sofa | mix | 29.88 | 25.16 | 1.110 | 7.72 | 2.33 | 0.0001 |
| lom/bike | rgb | 22.83 | 16.99 | 0.626 | 8.38 | 2.48 | 0.0000 |
| lom/bike | luminance | 23.65 | 17.20 | 1.036 | 8.68 | 2.53 | 0.0262 |
| lom/bike | mix | 23.52 | 17.21 | 0.842 | 8.15 | 2.46 | 0.0262 |
| lom/shrub | rgb | 17.73 | 11.88 | 0.738 | 6.82 | 10.50 | 0.0000 |
| lom/shrub | luminance | 17.75 | 10.43 | 1.099 | 7.40 | 8.16 | 0.1241 |
| lom/shrub | mix | 18.14 | 11.35 | 0.933 | 6.99 | 8.12 | 0.1241 |
| vexp/buu | rgb | 27.61 | 21.43 | 0.920 | 8.96 | 3.32 | 0.0000 |
| vexp/buu | luminance | 24.31 | 18.85 | 1.301 | 6.76 | 5.39 | 0.0850 |
| vexp/buu | mix | 27.00 | 20.43 | 1.122 | 7.45 | 3.74 | 0.0850 |
| vexp/chair | rgb | 24.17 | 20.94 | 0.499 | 19.27 | 5.85 | 0.0000 |
| vexp/chair | luminance | 24.39 | 20.21 | 0.797 | 20.41 | 5.55 | 0.0224 |
| vexp/chair | mix | 24.80 | 20.85 | 0.656 | 19.93 | 5.26 | 0.0224 |
| vexp/sofa | rgb | 29.31 | 25.53 | 0.940 | 9.60 | 2.57 | 0.0000 |
| vexp/sofa | luminance | 26.81 | 23.67 | 1.398 | 9.54 | 3.84 | 0.0001 |
| vexp/sofa | mix | 28.75 | 24.97 | 1.179 | 9.50 | 2.91 | 0.0001 |
| vexp/bike | rgb | 22.72 | 17.11 | 0.664 | 8.93 | 2.55 | 0.0000 |
| vexp/bike | luminance | 23.36 | 17.26 | 1.056 | 9.09 | 2.60 | 0.0265 |
| vexp/bike | mix | 23.31 | 17.29 | 0.870 | 8.68 | 2.53 | 0.0265 |
| vexp/shrub | rgb | 17.81 | 12.01 | 0.763 | 7.53 | 10.56 | 0.0000 |
| vexp/shrub | luminance | 17.75 | 10.52 | 1.110 | 8.02 | 8.54 | 0.1218 |
| vexp/shrub | mix | 18.16 | 11.45 | 0.950 | 7.68 | 8.44 | 0.1218 |