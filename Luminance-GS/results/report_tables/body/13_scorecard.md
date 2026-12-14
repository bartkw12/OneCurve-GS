**TABLE XIII.** Confirmatory Readings and Their Verdicts

| ID | Comparison | Metric | Effect (× noise) | Verdict | Logged prediction |
|:---|:---|:---|:---:|:---|:---|
| H1 | `rung2` − `detach`, LOM | bm PSNR, bike (the check that fails) | −0.15 (−3.8×) | not supported | — |
| H2 | curve-model main effect, ±1 (2×2) | bm PSNR, pooled | +2.11 (+5.3×) | supported | — |
| H1b | `rung2id` − `detach`, LOM, seeds 3–5 | bm PSNR, pooled | +0.37 (+3.7×) | supported | — |
| H1-over | `rung2` − `detach`, over_exp | bm PSNR, pooled | −1.26 (−17.6×) | not supported | — |
| H2b(a) | init main effect, ±1 (2×2) | bm PSNR, pooled | +0.61 (+5.1×) | confirmed | — |
| H2b(b) | curve-model main effect with `rung2id`, ±1 (2×2) | bm PSNR, pooled | +2.72 (+6.8×) | supported | — |
| H2 ±2 | `rung2` − `detach`, ±2 | bm PSNR, pooled | +4.07 (+10.1×) | replicates | — |
| E9 I | (`rung2` − `detach`)@±2 − (`rung2` − `detach`)@±1 | bm PSNR, pooled (four-arm noise) | +1.98 (+3.0×) | grows | grows (matched) |
| H3 | `rung2att` − `rung2`, LOM | bm PSNR, pooled | +0.08 (+1.5×) | no effect | — |
| E5 | `rung2idlum` − `rung2id` | hue error (°), bike, ±1 | −17.67 (−4.4×) | fixes at a cost | — |
| E5 adopt | `rung2idlum` − `rung2id`, LOM | SSIM, pooled | −0.0131 (−6.7×) | not adopted | — |
| H4 | `rung3` − `rung2id`, LOM | bm PSNR, pooled | −3.45 (−45.1×) | hurts | — |
| H4b | `rung3b` − `rung3bt`, LOM | bm PSNR, pooled | +0.35 (+3.8×) | mixed | — |
| H4c | interaction (`rung3b` − `rung3bt`) − (`rung3` − `rung2id`), LOM | bm PSNR, pooled (four-arm noise) | +3.81 (+31.7×) | explained | explained (matched) |
| E8 R1 | `rung2id` − `rung2` at 50k (Δ50) | bm PSNR, pooled (four decision scenes) | −0.064 (−0.7×) | closes | closes (matched) |
| old H3 | Rung 0.5 2×2 (basis × curve detach), LOM | share of the bm detach gain, pooled | —<sup>a</sup> | not supported | — |

Note: The 16 confirmatory readings, each with its rule fixed before its runs. Effect: the first arm minus the second, paired by seed, in dB for PSNR (SSIM unitless, hue error in degrees). ×: in parentheses, the effect divided by its seed noise. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ±1 and ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views are unchanged). Logged prediction: the outcome written in the log before the runs, where one was. The decision rules are in [[tab:hypotheses]]; all 42 readings are in Appendix C.  
<sup>a</sup> Old H3 is judged on the share of `detach`'s bm PSNR gain that the color basis explains in Rung 0.5's 2 × 2, not on a paired effect.  
