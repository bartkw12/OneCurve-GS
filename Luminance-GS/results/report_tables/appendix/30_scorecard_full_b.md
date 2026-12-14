**TABLE XXX.** Every Reading: Claims, Predictions and Provenance

| ID | Claim | Logged prediction | Note | Pre-registered |
|:---|:---|:---|:---|:---|
| *From `results/rung2/summary/numbers.json`* | | | | |
| H1 | On LOM, Rung 2 matches `detach` within the detectable effect | — | pooled bm PSNR −0.02 (−0.3×) | M2_rung2_plan.md 6.5 (2026-11-11) |
| H2 | On the varying set, Rung 2 beats `detach` | — | pooled leak, `rung2` − `detach` −0.500 (−720.6×)* | M2_rung2_plan.md 6.5 (2026-11-11) |
| *From `results/h1b/summary/numbers.json`* | | | | |
| H1b | The identity-init variant meets the H1 rule on fresh seeds 3–5 | — | 12 of 12 checks meet | log 2026-11-24 (M5 readings) |
| *From `results/overexp/summary/numbers.json`* | | | | |
| H1-over | The H1 rule holds on LOM's overexposure set | — | 3 of 12 checks meet; `detach` − official −0.94 (−9.7×)* | log 2026-11-24 (M5 readings) |
| *From `results/rung2/summary_h2b/numbers.json`* | | | | |
| H2b(a) | The identity init helps on the varying set | — |  | log 2026-11-24 (M5 readings) |
| *From `results/rung2/summary_rung2id/numbers.json`* | | | | |
| H2b(b) | The H2 rule holds for the identity-init variant | — |  | log 2026-11-24 (M5 readings) |
| *From `results/vexp2/summary/numbers.json`* | | | | |
| H2 ±2 | H2's rule replicates at ±2 stops | — |  | log 2026-12-03 (E7/E8/E9/V1 step 1) |
| E9 I | Rung 2's advantage over `detach` grows with the exposure spread | grows (matched) |  | log 2026-12-03 (E7/E8/E9/V1 step 1) |
| *From `results/rung2/summary_h3/numbers.json`* | | | | |
| H3 | Sending the image loss into the exposures s_k changes quality | — | ±1: −0.01 (−0.1×) | log 2026-11-24 (M5 readings) |
| *From `results/rung2/summary_e5/numbers.json`* | | | | |
| E5 | Applying F to luminance fixes bike's hue without a cost | — | costs: LOM buu bm PSNR −2.24 (−9.4×); varying buu bm PSNR −1.64 (−5.8×); varying sofa bm PSNR −1.91 (−3.1×) | E5_luminance_plan.md 4 (2026-11-25)<sup>a</sup> |
| E5 adopt | E5's adoption rule: `rung2idlum` replaces `rung2id` as M6's base | — |  | E5_luminance_plan.md 4 (2026-11-25)<sup>a</sup> |
| *From `results/rung3/summary/numbers.json`* | | | | |
| H4 | Rung 3 (two zone curves, mixed per pixel) changes quality | — | ±1: −3.64 (−31.2×)* | log 2026-11-26 (M6 step 1) |
| *From `results/rung3b/summary/numbers.json`* | | | | |
| H4b | With anchored targets, letting the two curves separate changes quality | — | harm: varying sofa bm PSNR; ±1 pooled bm −0.00 (−0.0×) | log 2026-12-02 (M6b step 1) |
| H4c | M6's loss comes from its zone targets' brightness allocation | explained (matched) | R′ 1.10 (LOM), 1.00 (±1) | log 2026-12-02 (M6b step 1) |
| *From `results/long50k/summary/numbers.json`* | | | | |
| E8 R1 | `rung2id`'s 10k gain over `rung2` closes with a 50k budget | closes (matched) | Δ10 +0.540 (+6.2×)* | log 2026-12-03 (E7/E8/E9/V1 step 1) |
| *From `results/rung0/summary_rung05/numbers.json`* | | | | |
| old H3 | A fixed RGB color basis removes the hue flips and explains most of the `detach` gain | — | freezing the basis explains 10–42% (needs ≥ 75%); detaching the curve 90% | Rung0.5_diagnostics_plan.md |
| *From `results/rung2/summary_e7/numbers.json`* | | | | |
| E7 | A fixed ½ RGB + ½ luminance blend changes quality | — | harm: pooled SSIM on both sets (shrub) | log 2026-12-03 (E7/E8/E9/V1 step 1) |
| *From `results/long50k/summary/numbers.json`* | | | | |
| E8 R1b | Inside the 50k runs, the 10k gap is smaller than Δ10 | smaller than Δ10 (matched) |  | log 2026-12-03 (E7/E8/E9/V1 step 1) |
| *From `results/rung3/summary/numbers.json`* | | | | |
| M6 4.2 | Bike's hue error falls ("fixes") without a bike bm PSNR cost | — |  | log 2026-11-26 (M6 step 1) |
| *From `results/rung3b/summary/numbers.json`* | | | | |
| M6b 4.3 | Bike's hue error falls ("fixes") without a bike bm PSNR cost | — |  | log 2026-12-02 (M6b step 1) |
| *From `results/rung2/summary_e7/numbers.json`* | | | | |
| E7 hue | Bike's hue error falls ("fixes") without a bike bm PSNR cost | — |  | log 2026-12-03 (E7/E8/E9/V1 step 1) |
| *From `results/rung3/summary/numbers.json`* | | | | |
| M6 4.3 | The saturation change follows the photo-only preview's predicted direction | as predicted (matched) | 4 of 4 scenes with a prediction | log 2026-11-27 (M6 step 3, test 5) |
| *From `results/rung3b/summary/numbers.json`* | | | | |
| M6b 4.4 | The saturation change follows the photo-only preview's predicted direction | as predicted (matched) | 3 of 3 scenes with a prediction | log 2026-12-02 (M6b step 3) |
| *From `results/rung2/summary_e7/numbers.json`* | | | | |
| E7 mech | The saturation change follows the photo-only preview's predicted direction | as predicted (matched) | 4 of 4 scenes | log 2026-12-03 (E7/E8/E9/V1 step 1) |
| *From `results/oracle/summary/numbers.json`* | | | | |
| A3 P1 | Per-view curves beat one curve + exposure by < 0.5 dB with perfect targets | holds (matched) | largest +0.21 dB (buu) | log 2026-12-02 (A3 predictions) |
| A3 P2 | Two zone curves gain < 0.5 dB pooled with perfect targets | holds (matched) | pooled +0.30 dB | log 2026-12-02 (A3 predictions) |
| A3 P3 | The target costs more than locality could gain, in every decision scene | holds (matched) | tightest chair: +1.59 against +0.62 dB | log 2026-12-02 (A3 predictions) |
| A3 P4 | A luminance-only curve fits worse than RGB, in every decision scene | holds (not matched) | O-lum − O-R2 ≥ 0 in chair +0.74, bike +0.49 | log 2026-12-02 (A3 predictions) |
| A3 P5 | Per-channel curves gain < 0.5 dB, in every decision scene | holds (not matched) | O-RGB − O-R2 ≥ 0.5 in buu +1.02, chair +5.13 | log 2026-12-02 (A3 predictions) |
| *From `results/enhfit/summary/numbers.json`* | | | | |
| A4 Q1 | The shared-curve fit of the anchored enhancer target beats `rung2id`'s own target | beats (matched) | +0.72 dB | log 2026-12-06 (A4/E10 step 0) |
| A4 Q2a | The shared-curve projection keeps the target's quality (net) | level (matched) | +0.21 dB | log 2026-12-06 (A4/E10 step 0) |
| A4 Q2b | One shared curve loses little against per-view curves on the same target | level (matched) | +0.01 dB | log 2026-12-06 (A4/E10 step 0) |
| A4 Q3 | Per-channel curves carry chair's color gain | carries (matched) | +1.22 dB | log 2026-12-06 (A4/E10 step 0) |
| *From `results/enhfit/summary_e10/numbers.json`* | | | | |
| E10 R0 | Freezing `rung2id`'s own target (`r2idfix`) changes nothing against the evolving one | no effect (not matched) | harm: bike bm PSNR −0.05 (−4.1×) | log 2026-12-06 (A4/E10 step 0) |
| E10 R1 | Training on the shared-curve fit of the Zero-DCE target improves on `rung2id` | improves (not matched) | harm: pooled SSIM −0.0032 | log 2026-12-06 (A4/E10 step 0) |
| E10 R1b | The shared-curve Zero-DCE target improves on `rung2id`'s own target, both fixed | improves (not matched) | harm: pooled SSIM −0.0040 | log 2026-12-06 (A4/E10 step 0) |
| E10 R2 | The shared-curve projection improves on the raw Zero-DCE output | improves (not matched) | harm: chair bm PSNR −1.11 (−2.7×); bike bm PSNR −0.74 (−9.4×) | log 2026-12-06 (A4/E10 step 0) |
| E10 R3 | Per-channel curves on the Zero-DCE target improve on the shared curve | mixed (not matched) |  | log 2026-12-06 (A4/E10 step 0) |
| *From `results/enhfit/summary_more/numbers.json`* | | | | |
| A4+ S1 | LOM's other enhancers beat Zero-DCE as a target | worse (matched) | IAT −2.90, LLVE −4.34, RetinexNet −4.85 dB | log 2026-12-07 (A4+ step 1 readings) |
| *From `results/rung2/summary_headstart_seeds012/numbers.json`* | | | | |
| head start | Initializing F at the identity (`rung2id`) beats the cdf init on LOM | — | not adopted: F never converges to the cdf one (A1: early stopping) | M2_rung2_plan.md 5.3; judged post hoc (2026-11-16) |
| *From `results/long50k/summary/numbers.json`* | | | | |
| R2-PH | The H1 rule at 50k with the one diverged `detach` run left out | — | `rung2id`: +0.200 (+0.9×) | added 2026-12-04, not pre-registered |
| *From `results/enhfit/summary_more/numbers.json`* | | | | |
| A4+ D | Where one enhancer's per-view outputs drift most, one shared curve beats per-view curves against the GT | — | pattern read after the results; see the log | log 2026-12-07 (A4+ step 1 results) |

Note: The readings of Table XXIX, in the same order, grouped by the summary file each number comes from. Logged prediction: the outcome logged before the runs, and whether it matched. Note: a second number or a caveat (×: divided by the seed noise; *: beyond 2× noise). Pre-registered: where the rule was fixed, a plan section or a research-log entry, with its date. bm PSNR: brightness-matched PSNR. ±1, ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views and ground truth are unchanged).  
<sup>a</sup> The final scorecard (T2) cites the research-log entry “log 2026-11-25 (E5 readings)”, committed after E5's first run; the same rules were committed earlier in this plan section (Table XXXVII).  
