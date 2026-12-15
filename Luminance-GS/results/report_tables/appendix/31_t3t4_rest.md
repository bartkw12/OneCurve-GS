**TABLE XXXI.** Color Variants and Zone Curves on the Identity Base, in Full

| Data | bm PSNR (dB) ↑ | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ | bm PSNR, no shrub (dB) |
|:---|:---:|:---:|:---:|:---:|:---:|
| *F on luminance (E5): `rung2idlum` − `rung2id`; reading: fixes at a cost* | | | | | |
| LOM | +0.12 (+0.7×) | −0.74 (−4.8×)* | −0.0131 (−6.7×)* | +0.0006 (+0.2×) | +0.08 (+0.4×) |
| ±1 | −0.03 (−0.3×) | −0.83 (−7.2×)* | −0.0135 (−9.8×)* | −0.0046 (−2.2×)* | −0.12 (−0.9×) |
| overexposure<sup>a</sup> | −1.56 (−19.2×)* | −0.95 (−10.9×)* | −0.0107 (−5.7×)* | +0.0710 (+25.5×)* | −1.34 (−13.0×)* |
| *½ RGB + ½ luminance (E7): `rung2idmix` − `rung2id`; reading: mixed* | | | | | |
| LOM | +0.65 (+7.9×)* | −0.19 (−1.5×) | −0.0034 (−3.5×)* | −0.0113 (−4.3×)* | +0.68 (+6.6×)* |
| ±1 | +0.52 (+2.2×)* | −0.18 (−2.3×)* | −0.0040 (−3.8×)* | −0.0109 (−5.0×)* | +0.51 (+1.8×) |
| *Rung 3: two zone curves (M6, H4): `rung3` − `rung2id`; reading: hurts* | | | | | |
| LOM | −3.45 (−45.1×)* | −1.44 (−13.0×)* | −0.0218 (−12.8×)* | +0.0088 (+6.7×)* | −4.22 (−44.3×)* |
| ±1 | −3.64 (−31.2×)* | −1.64 (−15.6×)* | −0.0278 (−10.7×)* | +0.0182 (+5.1×)* | −4.45 (−31.5×)* |
| *Rung 3: two zone curves (M6): `rung3` − `rung2id`; reading: exploratory* | | | | | |
| overexposure | +0.56 (+7.4×)* | +0.56 (+7.5×)* | +0.0050 (+6.0×)* | +0.0003 (+0.3×) | +0.68 (+6.8×)* |
| *anchored targets, tied curves (M6b, A): A = `rung3bt` − `rung2id`; reading: reported* | | | | | |
| LOM | −0.36 (−3.4×)* | −1.62 (−17.8×)* | −0.0095 (−26.0×)* | +0.0145 (+6.3×)* | −0.45 (−3.3×)* |
| *curves free vs tied (M6b, H4b): L_a = `rung3b` − `rung3bt` (H4b); reading: mixed* | | | | | |
| LOM | +0.35 (+3.8×)* | +0.82 (+13.1×)* | +0.0036 (+7.7×)* | −0.0092 (−4.2×)* | +0.44 (+3.7×)* |
| *Rung 3b against the base (M6b): `rung3b` − `rung2id`; reading: reported* | | | | | |
| LOM | −0.00 (−0.1×) | −0.80 (−8.1×)* | −0.0059 (−15.1×)* | +0.0053 (+3.4×)* | −0.00 (−0.0×) |
| *anchored targets, tied curves (M6b, A): A = `rung3bt` − `rung2id`; reading: reported* | | | | | |
| ±1 | −0.28 (−2.7×)* | −1.56 (−14.8×)* | −0.0105 (−6.5×)* | +0.0145 (+8.6×)* | −0.36 (−2.8×)* |
| *curves free vs tied (M6b, H4b): L_a = `rung3b` − `rung3bt` (H4b); reading: mixed* | | | | | |
| ±1 | −0.00 (−0.0×) | +0.65 (+5.8×)* | +0.0018 (+1.1×) | −0.0059 (−5.1×)* | +0.00 (+0.0×) |
| *Rung 3b against the base (M6b): `rung3b` − `rung2id`; reading: reported* | | | | | |
| ±1 | −0.29 (−2.6×)* | −0.91 (−8.6×)* | −0.0087 (−10.1×)* | +0.0087 (+4.3×)* | −0.35 (−2.6×)* |

Note: Every row of the final ablation table T3b (the body shows the zone-curve rows as bm PSNR only, in Table XX). Each row: variant minus base, paired by seed (seeds 0–2), pooled over the five scenes; bm PSNR, no shrub: the same effect over the four decision scenes. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. ±1: LOM's training views with gains of up to ±1 stop (the test views are unchanged). Overexposure: LOM's overexposed photos. Every other ablation table is in the body.  
<sup>a</sup> Exploratory: a data set outside the reading named in the group row.  
