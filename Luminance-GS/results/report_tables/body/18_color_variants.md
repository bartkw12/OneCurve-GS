**TABLE XVIII.** Color Handling Variants on the Identity-Initialized Rung 2

| Data | bm PSNR (dB) ↑ | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ | bm PSNR, no shrub (dB) |
|:---|:---:|:---:|:---:|:---:|:---:|
| *F on luminance (E5): `rung2idlum` − `rung2id`; reading: fixes at a cost* | | | | | |
| LOM | +0.12 (+0.7×) | −0.74 (−4.8×)* | −0.0131 (−6.7×)* | +0.0006 (+0.2×) | +0.08 (+0.4×) |
| ±1 | −0.03 (−0.3×) | −0.83 (−7.2×)* | −0.0135 (−9.8×)* | −0.0046 (−2.2×)* | −0.12 (−0.9×) |
| overexposure<sup>a</sup> | −1.56 (−19.2×)* | −0.95 (−10.9×)* | −0.0107 (−5.7×)* | +0.0710 (+25.5×)* | −1.34 (−13.0×)* |
| *½ RGB + ½ luminance (E7): `rung2idmix` − `rung2id`; reading: mixed* | | | | | |
| LOM | +0.65 (+7.9×)* | −0.19 (−1.5×) | −0.0034 (−3.5×)* | −0.0113 (−4.3×)* | +0.68 (+6.6×)* |
| ±1 | +0.52 (+2.2×)* | −0.18 (−2.3×)* | −0.0040 (−3.8×)* | −0.0109 (−5.0×)* | +0.51 (+1.8×) |

Note: Each row: the variant minus `rung2id`, paired by seed (seeds 0–2), pooled over the five scenes; bm PSNR, no shrub: the same effect pooled over the four decision scenes. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. ±1: LOM's training views with gains of up to ±1 stop (the test views are unchanged). Overexposure: LOM's overexposed photos. Reading: the experiment's reading, as fixed before its runs.  
<sup>a</sup> Exploratory: an overexposure check outside E5's reading.  
