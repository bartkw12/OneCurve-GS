### T4c: E10: fixed targets trained into 3DGS (LOM, pooled over five scenes)

| Reading | Comparison | bm PSNR | raw PSNR | SSIM | LPIPS | Verdict | Guess |
|---|---|---|---|---|---|---|---|
| R0 | r2idfix − rung2id | +0.04 (+0.8×) | +0.02 (+0.2×) | +0.0009 (+2.3×)* | −0.0029 (−1.7×) | hurts | no effect |
| R1 | enhfit − rung2id | +1.02 (+13.4×)* | −0.21 (−2.0×)* | −0.0032 (−3.4×)* | −0.0315 (−10.8×)* | mixed | improves |
| R1b | enhfit − r2idfix | +0.97 (+16.1×)* | −0.23 (−2.5×)* | −0.0040 (−4.2×)* | −0.0285 (−9.9×)* | mixed | improves |
| R2 | enhfit − enhraw | −0.06 (−0.3×) | −0.02 (−0.2×) | +0.0044 (+4.4×)* | +0.0036 (+1.3×) | hurts | improves |
| R3 | enhfitrgb − enhfit | +0.02 (+0.1×) | +0.07 (+0.6×) | +0.0001 (+0.1×) | +0.0042 (+1.2×) | no effect | mixed |

- Effects are paired by seed (seeds 0–2): mean difference (× seed noise); * = beyond 2× noise (real). Noise = sqrt(mean of the two arms' seed variances). Pooled = per seed, the mean over the five scenes.
- bm PSNR = brightness-matched PSNR (the render scaled to the GT's mean before scoring).
- Source: results/enhfit/summary_e10/numbers.json
