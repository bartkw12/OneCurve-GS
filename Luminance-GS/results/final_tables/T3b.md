### T3b: Ablations on the rung2id (identity-init) base

| Change | Data | bm PSNR | raw PSNR | SSIM | LPIPS | bm PSNR w/o shrub | Reading |
|---|---|---|---|---|---|---|---|
| F on luminance (E5) | LOM | +0.12 (+0.7×) | −0.74 (−4.8×)* | −0.0131 (−6.7×)* | +0.0006 (+0.2×) | +0.08 (+0.4×) | fixes at a cost |
| F on luminance (E5) | ±1 | −0.03 (−0.3×) | −0.83 (−7.2×)* | −0.0135 (−9.8×)* | −0.0046 (−2.2×)* | −0.12 (−0.9×) | fixes at a cost |
| F on luminance (E5) | over_exp | −1.56 (−19.2×)* | −0.95 (−10.9×)* | −0.0107 (−5.7×)* | +0.0710 (+25.5×)* | −1.34 (−13.0×)* | exploratory |
| ½ RGB + ½ luminance (E7) | LOM | +0.65 (+7.9×)* | −0.19 (−1.5×) | −0.0034 (−3.5×)* | −0.0113 (−4.3×)* | +0.68 (+6.6×)* | mixed |
| ½ RGB + ½ luminance (E7) | ±1 | +0.52 (+2.2×)* | −0.18 (−2.3×)* | −0.0040 (−3.8×)* | −0.0109 (−5.0×)* | +0.51 (+1.8×) | mixed |
| Rung 3: two zone curves (M6, H4) | LOM | −3.45 (−45.1×)* | −1.44 (−13.0×)* | −0.0218 (−12.8×)* | +0.0088 (+6.7×)* | −4.22 (−44.3×)* | hurts |
| Rung 3: two zone curves (M6, H4) | ±1 | −3.64 (−31.2×)* | −1.64 (−15.6×)* | −0.0278 (−10.7×)* | +0.0182 (+5.1×)* | −4.45 (−31.5×)* | hurts |
| Rung 3: two zone curves (M6) | over_exp | +0.56 (+7.4×)* | +0.56 (+7.5×)* | +0.0050 (+6.0×)* | +0.0003 (+0.3×) | +0.68 (+6.8×)* | exploratory |
| anchored targets, tied curves (M6b, A) | LOM | −0.36 (−3.4×)* | −1.62 (−17.8×)* | −0.0095 (−26.0×)* | +0.0145 (+6.3×)* | −0.45 (−3.3×)* | reported |
| curves free vs tied (M6b, H4b) | LOM | +0.35 (+3.8×)* | +0.82 (+13.1×)* | +0.0036 (+7.7×)* | −0.0092 (−4.2×)* | +0.44 (+3.7×)* | mixed |
| Rung 3b against the base (M6b) | LOM | −0.00 (−0.1×) | −0.80 (−8.1×)* | −0.0059 (−15.1×)* | +0.0053 (+3.4×)* | −0.00 (−0.0×) | reported |
| anchored targets, tied curves (M6b, A) | ±1 | −0.28 (−2.7×)* | −1.56 (−14.8×)* | −0.0105 (−6.5×)* | +0.0145 (+8.6×)* | −0.36 (−2.8×)* | reported |
| curves free vs tied (M6b, H4b) | ±1 | −0.00 (−0.0×) | +0.65 (+5.8×)* | +0.0018 (+1.1×) | −0.0059 (−5.1×)* | +0.00 (+0.0×) | mixed |
| Rung 3b against the base (M6b) | ±1 | −0.29 (−2.6×)* | −0.91 (−8.6×)* | −0.0087 (−10.1×)* | +0.0087 (+4.3×)* | −0.35 (−2.6×)* | reported |

- Effects are paired by seed (seeds 0–2): mean difference (× seed noise); * = beyond 2× noise (real). Noise = sqrt(mean of the two arms' seed variances). Pooled = per seed, the mean over the five scenes.
- bm PSNR = brightness-matched PSNR (the render scaled to the GT's mean before scoring).
- Source: the summaries named in the plan
