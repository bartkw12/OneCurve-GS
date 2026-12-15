**TABLE XXI.** Overexposure (E6): The H1 Checks on LOM's Overexposed Photos

| Scene | bm PSNR (dB) ↑ | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ |
|:---|:---:|:---:|:---:|:---:|
| *`rung2` − `detach` on LOM's overexposure set (3 of 12 checks met; not supported)* | | | | |
| buu | −5.35 (−28.1×)*† | +1.68 (+8.7×)* | −0.0584 (−30.3×)*† | +0.0218 (+8.3×)*† |
| chair | −0.40 (−3.1×)*† | −0.54 (−4.4×)* | −0.0044 (−4.4×)*† | +0.0075 (+5.4×)*† |
| sofa | −0.35 (−3.3×)*† | −0.49 (−4.7×)* | −0.0134 (−9.4×)*† | +0.0106 (+3.9×)*† |
| bike | −0.14 (−0.9×) | −0.10 (−0.7×) | −0.0011 (−0.4×) | +0.0050 (+0.7×) |
| shrub<sup>a</sup> | −0.08 (−1.1×) | −0.06 (−0.8×) | −0.0007 (−0.4×) | +0.0010 (+1.2×) |
| pooled | −1.26 (−17.6×)* | +0.09 (+5.5×)* | −0.0156 (−34.6×)* | +0.0092 (+6.1×)* |

Note: Each cell: `rung2` − `detach`, paired by seed (seeds 0–2), on LOM's overexposed photos (the same views and ground truth). The rule, fixed before the runs: a decision scene (buu, chair, sofa, bike) fails a check if its bm PSNR is lower, its SSIM lower or its LPIPS higher, each beyond 2× noise. †: a failed check. Raw PSNR is shown beside bm PSNR but is not part of the rule. Pooled: the mean over the five scenes; it decides nothing. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. For reference, `detach` − `official`, pooled bm PSNR: −0.94 (−9.7×)*.  
<sup>a</sup> Shrub is shown but never decides; its checks carry no †.  
