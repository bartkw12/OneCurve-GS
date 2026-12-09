<!-- final_tables:BEGIN scorecard -->
| Reading | Claim | Metric | Effect (× noise) | Verdict | Predicted |
|---|---|---|---|---|---|
| H1 | On LOM, Rung 2 matches detach within the detectable effect | bm PSNR, bike (the check that fails) | −0.15 (−3.8×) | **not supported** | — |
| H2 | On the varying set, Rung 2 beats detach | bm PSNR, pooled | +2.11 (+5.3×) | **supported** | — |
| H1b | The identity-init variant meets the H1 rule on fresh seeds 3–5 | bm PSNR, pooled | +0.37 (+3.7×) | **supported** | — |
| H1-over | The H1 rule holds on LOM's overexposure set | bm PSNR, pooled | −1.26 (−17.6×) | **not supported** | — |
| H2b(a) | The identity init helps on the varying set | bm PSNR, pooled | +0.61 (+5.1×) | **confirmed** | — |
| H2b(b) | The H2 rule holds for the identity-init variant | bm PSNR, pooled | +2.72 (+6.8×) | **supported** | — |
| H2 ±2 | H2's rule replicates at ±2 stops | bm PSNR, pooled | +4.07 (+10.1×) | **replicates** | — |
| E9 I | Rung 2's advantage over detach grows with the exposure spread | bm PSNR, pooled (four-arm noise) | +1.98 (+3.0×) | **grows** | grows (✓) |
| H3 | Sending the image loss into the exposures s_k changes quality | bm PSNR, pooled | +0.08 (+1.5×) | **no effect** | — |
| E5 | Applying F to luminance fixes bike's hue without a cost | hue error (°), bike, ±1 | −17.67 (−4.4×) | **fixes at a cost** | — |
| E5 adopt | E5's adoption rule: rung2idlum replaces rung2id as M6's base | SSIM, pooled | −0.0131 (−6.7×) | **not adopted** | — |
| H4 | Rung 3 (two zone curves, mixed per pixel) changes quality | bm PSNR, pooled | −3.45 (−45.1×) | **hurts** | — |
| H4b | With anchored targets, letting the two curves separate changes quality | bm PSNR, pooled | +0.35 (+3.8×) | **mixed** | — |
| H4c | M6's loss comes from its zone targets' brightness allocation | bm PSNR, pooled (four-arm noise) | +3.81 (+31.7×) | **explained** | explained (✓) |
| E8 R1 | rung2id's 10k gain over rung2 closes with a 50k budget | bm PSNR, pooled (four decision scenes) | −0.064 (−0.7×) | **closes** | closes (✓) |
| old H3 | A fixed RGB colour basis removes the hue flips and explains most of the detach gain | share of the bm detach gain, pooled | freezing the basis explains 10–42% (needs ≥ 75%); detaching the curve 90% | **not supported** | — |
<!-- final_tables:END scorecard -->

<!-- final_tables:BEGIN headline -->
| Data | Model | bm PSNR ↑ | LPIPS ↓ | Curve params |
|---|---|---|---|---|
| LOM | official | 22.00 ± 0.32 | 0.2944 ± 0.0039 | 255,343–255,448 |
| LOM | detach | 23.25 ± 0.07 | 0.2704 ± 0.0116 | 255,343–255,448 |
| LOM | rung2 | 23.23 ± 0.07 | 0.2727 ± 0.0024 | 55–76 |
| LOM | rung2id | 23.67 ± 0.07 | 0.2634 ± 0.0017 | 55–76 |
| ±1 | official | 19.31 ± 0.33 | 0.3517 ± 0.0073 | 255,343–255,448 |
| ±1 | detach | 21.03 ± 0.72 | 0.3064 ± 0.0167 | 255,343–255,448 |
| ±1 | rung2 | 23.11 ± 0.11 | 0.2756 ± 0.0066 | 55–76 |
| ±1 | rung2id | 23.71 ± 0.14 | 0.2623 ± 0.0024 | 55–76 |
| ±2 | official | not run | not run | — |
| ±2 | detach | 18.52 ± 0.35 | 0.3755 ± 0.0234 | 255,343–255,448 |
| ±2 | rung2 | 22.59 ± 0.45 | 0.2868 ± 0.0101 | 55–76 |
| ±2 | rung2id | 23.28 ± 0.20 | 0.2642 ± 0.0070 | 55–76 |
<!-- final_tables:END headline -->

<!-- final_tables:BEGIN index -->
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
| **all** | | **675** | **94.7** as logged | |
<!-- final_tables:END index -->
