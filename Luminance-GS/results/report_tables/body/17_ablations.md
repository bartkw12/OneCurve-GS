**TABLE XVII.** Ablations of the Curve Model on the Rung 2 Base

| Data | bm PSNR (dB) ↑ | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ | bm PSNR, no shrub (dB) |
|:---|:---:|:---:|:---:|:---:|:---:|
| *no shape prior (E4): `rung2noprior` − `rung2`; reading: reported only* | | | | | |
| LOM | −6.47 (−130.0×)* | −2.26 (−18.4×)* | −0.1046 (−66.3×)* | +0.0065 (+3.1×)* | −8.48 (−138.7×)* |
| *s_k attached to the image loss (E2, H3): `rung2att` − `rung2`; reading: no effect* | | | | | |
| LOM | +0.08 (+1.5×) | +0.08 (+0.6×) | +0.0007 (+0.7×) | +0.0004 (+0.2×) | +0.09 (+1.4×) |
| ±1 | −0.01 (−0.1×) | +0.17 (+1.9×) | +0.0004 (+0.1×) | +0.0015 (+0.2×) | −0.01 (−0.1×) |

Note: Each row: the change minus `rung2`, paired by seed (seeds 0–2), pooled over the five scenes; bm PSNR, no shrub: the same effect pooled over the four decision scenes. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. ±1: LOM's training views with gains of up to ±1 stop (the test views are unchanged). Reading: the experiment's reading, as fixed before its runs.  
