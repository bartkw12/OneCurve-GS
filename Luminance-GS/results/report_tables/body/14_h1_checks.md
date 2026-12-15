**TABLE XIV.** H1 and H1b: The Rule's Checks Against the Detached Baseline on LOM

| Scene | bm PSNR (dB) ↑ | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ |
|:---|:---:|:---:|:---:|:---:|
| *(a) H1: `rung2` − `detach`, seeds 0–2 (11 of 12 checks met; not supported)* | | | | |
| buu | −0.12 (−0.5×) | −1.54 (−3.8×)* | −0.0071 (−1.96×) | −0.0202 (−2.3×)* |
| chair | +0.40 (+2.0×) | +1.07 (+4.5×)* | +0.0065 (+7.7×)* | −0.0164 (−7.6×)* |
| sofa | −0.39 (−1.1×) | −0.34 (−1.0×) | −0.0002 (−0.1×) | −0.0090 (−1.3×) |
| bike | −0.15 (−3.8×)*† | +0.33 (+4.2×)* | −0.0004 (−0.1×) | +0.0076 (+1.4×) |
| shrub<sup>a</sup> | +0.16 (+0.5×) | +0.15 (+0.3×) | −0.0076 (−2.4×)* | +0.0498 (+1.3×) |
| pooled | −0.02 (−0.3×) | −0.07 (−0.5×) | −0.0018 (−1.2×) | +0.0023 (+0.3×) |
| *(b) H1b: `rung2id` − `detach`, seeds 3–5 (12 of 12 checks met; supported)* | | | | |
| buu | +0.62 (+4.7×)* | −0.96 (−19.2×)* | +0.0046 (+6.7×)* | −0.0380 (−14.6×)* |
| chair | +0.48 (+1.8×) | +1.12 (+3.7×)* | +0.0154 (+7.9×)* | −0.0221 (−6.9×)* |
| sofa | +0.68 (+1.7×) | +0.31 (+1.0×) | +0.0076 (+1.4×) | −0.0144 (−1.2×) |
| bike | +0.14 (+2.6×)* | +0.22 (+2.3×)* | +0.0270 (+5.3×)* | +0.0062 (+0.9×) |
| shrub<sup>a</sup> | −0.07 (−0.2×) | −0.09 (−0.1×) | −0.0043 (−0.9×) | +0.0261 (+0.7×) |
| pooled | +0.37 (+3.7×)* | +0.12 (+0.9×) | +0.0101 (+8.6×)* | −0.0084 (−1.1×) |
| *(c) Post hoc: `rung2id` − `detach`, seeds 0–2 (12 of 12 checks met)* | | | | |
| buu | +0.52 (+2.3×)* | —<sup>b</sup> | +0.0058 (+1.6×) | −0.0451 (−6.4×)* |
| chair | +0.41 (+2.4×)* | —<sup>b</sup> | +0.0165 (+16.3×)* | −0.0264 (−16.6×)* |
| sofa | +0.87 (+2.2×)* | —<sup>b</sup> | +0.0087 (+2.2×)* | −0.0274 (−4.8×)* |
| bike | +0.10 (+3.1×)* | —<sup>b</sup> | +0.0244 (+8.0×)* | +0.0111 (+1.7×) |

Note: Each cell: the first model minus `detach`, paired by seed (seeds 0–2 in (a) and (c), seeds 3–5 in (b)), pooled over the scene's test views. The rule, fixed before the runs: a decision scene (buu, chair, sofa, bike) fails a check if its bm PSNR is lower, its SSIM lower or its LPIPS higher, each beyond 2× noise. †: a failed check. Raw PSNR is shown beside bm PSNR but is not part of the rule. H1 holds only if all 12 checks are met. Pooled: the mean over the five scenes; it decides nothing. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. A check's × that one decimal would round up to the 2× threshold is printed to two decimals.  
<sup>a</sup> Shrub is shown but never decides; its checks carry no †.  
<sup>b</sup> The head-start summary records only the rule's three metrics.  
