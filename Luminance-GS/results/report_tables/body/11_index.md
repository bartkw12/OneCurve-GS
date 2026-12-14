**TABLE XI.** Experiment Index

| ID | Question | Runs | GPU-h | Section |
|:---|:---|:---:|:---:|:---|
| Rung 0 | Diagnostics of the official curve | 30 | 5.0<sup>a</sup> | IV-D |
| Rung 0.5 | Color basis × curve detach, a 2×2 | 30 | 6.1 | IV-E |
| M1 | Varying-exposure set: official and `detach` (the H2 bar) | 30 | 5.3 | IV-F |
| M2 | Exposure-aware dark branch (`detachexp`) | 15 | 2.1 | V, VII-C |
| M3 | Rung 2: H1 on LOM, H2 on the varying set | 45 | 3.5 | VII-A–C |
| M3 5.3 | Head start: F initialized at the identity (`rung2id`), LOM | 15 | 1.1 | VII-B |
| M5 | H1b, H2b, H3, no prior, overexposure (E1–E4, E6) | 165 | 15.6<sup>a</sup> | VII-B–D, VII-G |
| E5 | Color-preserving luminance variant (`rung2idlum`) | 45 | 3.3 | VII-E |
| M6 | Rung 3: two zone curves (H4) | 45 | 3.8 | VII-F |
| M6b | Rung 3b: anchored zone targets and a tied control (H4b, H4c) | 75 | 6.2 | VII-F |
| E7 | Fixed color half-blend (`rung2idmix`) | 30 | 2.2 | VII-E |
| E8 | 50k-step budget | 45 | 19.1 | VII-B |
| E9 | H2 dose-response at ±2 stops | 45 | 4.1 | VII-C |
| E10 | 2D-enhancer targets trained into 3DGS (future work) | 60 | 4.2 | X |
| A1 | Long curve replay (identity against cdf init) | CPU | — | VII-B |
| A2 | Rung 3 long replay (10k against 50k) | CPU | — | VII-F |
| A3 | Oracle error budget | CPU | — | VIII |
| A4 | 2D-enhancer targets through the shared curve | CPU | — | X |
| A4+ | LOM's other enhancers through A4 (step 1) | CPU | — | X |
| total |  | 675 | 81.6<sup>b</sup> |  |

Note: Every experiment, its question, its training runs (CPU: no training) and GPU-hours (wall-clock, one GPU), and the report section where it appears. ±2: the varying-exposure set with gains up to ±2 stops.  
<sup>a</sup> Leaves out one run interrupted by the PC sleeping.  
<sup>b</sup> 81.6 GPU-hours without the sleep-interrupted runs; 94.7 as logged, including the two interrupted runs.  
