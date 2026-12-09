### T3c: Budget: 50k steps (E8; pooled = the four decision scenes, as logged)

| Change | Data | bm PSNR | raw PSNR | SSIM | LPIPS | Reading |
|---|---|---|---|---|---|---|
| rung2id − rung2 at 50k (R1, Δ50) | LOM | −0.06 (−0.7×) | −0.03 (−0.6×) | +0.0024 (+1.0×) | +0.0028 (+1.2×) | closes |
| rung2id − rung2 at 10k (Δ10) | LOM | +0.54 (+6.2×)* | +0.28 (+1.5×) | +0.0142 (+15.4×)* | −0.0124 (−5.1×)* | reference |
| rung2 − detach at 50k (R2) | LOM | +1.93 (+0.9×) | +2.12 (+1.5×) | +0.0820 (+0.9×) | −0.0851 (−1.1×) | 11 of 12 |
| rung2id − detach at 50k (R2) | LOM | +1.87 (+0.9×) | +2.09 (+1.5×) | +0.0843 (+0.9×) | −0.0823 (−1.0×) | 11 of 12 |
| rung2 − detach at 50k, diverged run left out (R2-PH, post hoc) | LOM | +0.29 (+1.6×) | +0.95 (+7.0×)* | +0.0084 (+3.4×)* | −0.0205 (−8.0×)* | 11 of 12 |
| rung2id − detach at 50k, diverged run left out (R2-PH, post hoc) | LOM | +0.20 (+0.9×) | +0.93 (+7.8×)* | +0.0128 (+5.3×)* | −0.0178 (−18.1×)* | 11 of 12 |
| rung2: 50k − 10k (R3) | LOM | +0.44 (+5.9×)* | +0.46 (+2.9×)* | −0.0088 (−7.8×)* | −0.0214 (−7.3×)* | reported |
| rung2id: 50k − 10k (R3) | LOM | −0.16 (−1.6×) | +0.16 (+1.4×) | −0.0206 (−9.6×)* | −0.0061 (−3.3×)* | reported |
| detach: 50k − 10k (R3) | LOM | −1.55 (−0.8×) | −1.77 (−1.2×) | −0.0911 (−1.0×) | +0.0542 (+0.7×) | reported |

- Effects are paired by seed (seeds 0–2): mean difference (× seed noise); * = beyond 2× noise (real). Noise = sqrt(mean of the two arms' seed variances). Pooled = per seed, the mean over the five scenes.
- bm PSNR = brightness-matched PSNR (the render scaled to the GT's mean before scoring).
- Source: the summaries named in the plan
