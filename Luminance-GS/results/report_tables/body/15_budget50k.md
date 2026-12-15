**TABLE XV.** Training Budget: 10k Against 50k Steps (E8)

| Comparison | bm PSNR (dB) ↑ | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ | Reading |
|:---|:---:|:---:|:---:|:---:|:---|
| `rung2id` − `rung2` at 50k (R1, Δ50) | −0.06 (−0.7×) | −0.03 (−0.6×) | +0.0024 (+1.0×) | +0.0028 (+1.2×) | closes |
| `rung2id` − `rung2` at 10k (Δ10) | +0.54 (+6.2×)* | +0.28 (+1.5×) | +0.0142 (+15.4×)* | −0.0124 (−5.1×)* | reference |
| `rung2` − `detach` at 50k (R2) | +1.93 (+0.9×) | +2.12 (+1.5×) | +0.0820 (+0.9×) | −0.0851 (−1.1×) | 11 of 12 |
| `rung2id` − `detach` at 50k (R2) | +1.87 (+0.9×) | +2.09 (+1.5×) | +0.0843 (+0.9×) | −0.0823 (−1.0×) | 11 of 12 |
| `rung2` − `detach` at 50k, diverged run left out (R2-PH, post hoc)<sup>a</sup> | +0.29 (+1.6×) | +0.95 (+7.0×)* | +0.0084 (+3.4×)* | −0.0205 (−8.0×)* | 11 of 12 |
| `rung2id` − `detach` at 50k, diverged run left out (R2-PH, post hoc)<sup>a</sup> | +0.20 (+0.9×) | +0.93 (+7.8×)* | +0.0128 (+5.3×)* | −0.0178 (−18.1×)* | 11 of 12 |
| `rung2`: 50k − 10k (R3) | +0.44 (+5.9×)* | +0.46 (+2.9×)* | −0.0088 (−7.8×)* | −0.0214 (−7.3×)* | reported |
| `rung2id`: 50k − 10k (R3) | −0.16 (−1.6×) | +0.16 (+1.4×) | −0.0206 (−9.6×)* | −0.0061 (−3.3×)* | reported |
| `detach`: 50k − 10k (R3) | −1.55 (−0.8×) | −1.77 (−1.2×) | −0.0911 (−1.0×) | +0.0542 (+0.7×) | reported |

Note: Each effect: the first arm minus the second, paired by seed, pooled over the four decision scenes (buu, chair, sofa, bike) as E8 logged it; runs of 10k and 50k steps from the same seeds. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. Reading: E8's pre-registered reading (R1), the H1 rule's checks met (R2, R2-PH) or reported only (R3); Δ10 is the 10k reference for R1.  
<sup>a</sup> Post hoc: the `detach` run that diverged (buu, seed 0; loss not finite from step 30,200) is left out, so buu is paired on two seeds.  
