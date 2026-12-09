### T4a: A3: oracle error budget (pseudo-target bm PSNR against the GT; deterministic least-squares fits)

| Class | What | buu | chair | sofa | bike | shrub | pooled | w/o shrub |
|---|---|---|---|---|---|---|---|---|
| O-R2 | one shared curve + exposure (Rung 2's class) | 30.66 | 25.35 | 31.82 | 24.11 | 21.03 | 26.59 | 27.98 |
| O-view | one curve per view | 30.87 | 25.41 | 31.88 | 24.12 | 21.06 | 26.67 | 28.07 |
| O-R3 | two zone curves (Rung 3's class) | 31.15 | 25.97 | 32.08 | 24.21 | 21.06 | 26.90 | 28.35 |
| O-RGB | per-channel curves | 31.68 | 30.48 | 32.06 | 24.30 | 21.41 | 27.98 | 29.63 |
| O-lum | curve on luminance | 24.81 | 26.09 | 28.46 | 24.60 | 20.77 | 24.95 | 25.99 |
| actual | rung2id's own pseudo-targets | 27.57 | 23.76 | 29.65 | 22.83 | 17.73 | 24.31 | 25.95 |

- Source: results/oracle/summary/numbers.json
