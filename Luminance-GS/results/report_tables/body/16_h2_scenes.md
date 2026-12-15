**TABLE XVI.** H2 per Scene: Rung 2 Against the Detached Baseline Under Varying Exposure

| Scene | ±1 stop: bm PSNR (dB) | ±1 stop: PSNR (dB) | ±1 stop: leak, `rung2` / `detach`<sup>a</sup> | ±2 stops: bm PSNR (dB) | ±2 stops: PSNR (dB) |
|:---|:---:|:---:|:---:|:---:|:---:|
| buu | +1.27 (+1.2×) | −3.19 (−4.6×)* | 0.001 / 0.653 | +4.60 (+9.7×)* | +1.67 (+5.3×)* |
| chair | +3.74 (+6.0×)* | +4.54 (+4.6×)* | 0.008 / 0.496 | +5.27 (+10.7×)* | +3.52 (+7.0×)* |
| sofa | +2.94 (+3.7×)* | +1.36 (+0.7×) | −0.003 / 0.547 | +7.29 (+4.9×)* | +9.51 (+21.7×)* |
| bike | +0.81 (+3.2×)* | +1.93 (+2.3×)* | 0.029 / 0.506 | +1.36 (+2.1×)* | −0.93 (−1.0×) |
| shrub | +1.68 (+60.6×)* | +2.24 (+16.3×)* | 0.026 / 0.357 | +1.84 (+15.5×)* | +0.22 (+0.6×) |
| pooled | +2.09 (+4.0×)* | +1.38 (+1.7×) | 0.012 / 0.512 | +4.07 (+10.1×)* | +2.80 (+16.0×)* |
| pooled, no shrub | +2.19 (+3.4×)* | +1.16 (+1.2×) | —<sup>b</sup> | +4.63 (+9.1×)* | +3.45 (+14.8×)* |

Note: Each effect: `rung2` − `detach`, paired by seed (seeds 0–2), both with the shared dark branch. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. ±1 and ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views are unchanged). H2's confirmatory number at ±1 is the 2 × 2 main effect of the curve model (+2.11 dB, 5.3×), which averages over the dark-branch factor; the plain difference shown here is a different quantity, so its pooled value (+2.09 dB) differs.  
<sup>a</sup> Pseudo-target leak: the share of each view's applied gain that survives in its pseudo-target, paired by view, mean over seeds; lower is better.  
<sup>b</sup> The leak was recorded per scene and pooled over all five scenes only.  
