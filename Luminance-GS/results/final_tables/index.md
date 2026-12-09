### index: Experiments: runs and GPU-hours (from each root's runs.csv)

| ID | Question | Runs | GPU-h | Results |
|---|---|---|---|---|
| Rung 0 | Diagnostics of the official curve | 30 | 5.0 (+1 slept) | Rung0_results.md |
| Rung 0.5 | Colour basis × curve detach, a 2×2 | 30 | 6.1 | Rung0.5_results.md |
| M1 | Varying-exposure set: official and detach (the H2 bar) | 30 | 5.3 | M1_vexp_results.md |
| M2 | Exposure-aware dark branch (detachexp) | 15 | 2.1 | Rung2_results.md |
| M3 | Rung 2: H1 on LOM, H2 on the varying set | 45 | 3.5 | Rung2_results.md |
| M3 5.3 | Head start: F initialised at the identity (rung2id), LOM | 15 | 1.1 | Rung2_results.md |
| M5 | H1b, H2b, H3, no prior, overexposure (E1–E4, E6) | 165 | 15.6 (+1 slept) | M5_results.md |
| E5 | Colour-preserving luminance variant (rung2idlum) | 45 | 3.3 | E5_results.md |
| M6 | Rung 3: two zone curves (H4) | 45 | 3.8 | M6_results.md |
| M6b | Rung 3b: anchored zone targets and a tied control (H4b, H4c) | 75 | 6.2 | M6b_results.md |
| E7 | Fixed colour half-blend (rung2idmix) | 30 | 2.2 | E7_results.md |
| E8 | 50k-step budget | 45 | 19.1 | E8_results.md |
| E9 | H2 dose-response at ±2 stops | 45 | 4.1 | E9_results.md |
| E10 | 2D-enhancer targets trained into 3DGS (future work) | 60 | 4.2 | E10_results.md |
| A1 | Long curve replay (identity against cdf init) | CPU | — | M5_results.md |
| A2 | Rung 3 long replay (10k against 50k) | CPU | — | M6_results.md |
| A3 | Oracle error budget | CPU | — | results/oracle/summary/tables.md |
| A4 | 2D-enhancer targets through the shared curve | CPU | — | results/enhfit/summary/tables.md |
| A4+ | LOM's other enhancers through A4 (step 1) | CPU | — | results/enhfit/summary_more/tables.md |

- 675 training runs; 94.66 GPU-hours as logged, including two sleep-interrupted runs (shown as '+n slept', left out of the GPU-h column).
