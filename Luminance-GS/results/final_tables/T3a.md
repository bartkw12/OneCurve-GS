### T3a: Ablations on the rung2 (cdf-init) base

| Change | Data | bm PSNR | raw PSNR | SSIM | LPIPS | bm PSNR w/o shrub | Reading |
|---|---|---|---|---|---|---|---|
| no shape prior (E4) | LOM | −6.47 (−130.0×)* | −2.26 (−18.4×)* | −0.1046 (−66.3×)* | +0.0065 (+3.1×)* | −8.48 (−138.7×)* | reported only |
| s_k attached to the image loss (E2, H3) | LOM | +0.08 (+1.5×) | +0.08 (+0.6×) | +0.0007 (+0.7×) | +0.0004 (+0.2×) | +0.09 (+1.4×) | no effect |
| s_k attached to the image loss (E2, H3) | ±1 | −0.01 (−0.1×) | +0.17 (+1.9×) | +0.0004 (+0.1×) | +0.0015 (+0.2×) | −0.01 (−0.1×) | no effect |

- Effects are paired by seed (seeds 0–2): mean difference (× seed noise); * = beyond 2× noise (real). Noise = sqrt(mean of the two arms' seed variances). Pooled = per seed, the mean over the five scenes.
- bm PSNR = brightness-matched PSNR (the render scaled to the GT's mean before scoring).
- Source: the summaries named in the plan
