**TABLE XXXII.** Dose Response per Scene (E9)

| Scene | ±1 stop | ±2 stops | I = ±2 − ±1<sup>a</sup> |
|:---|:---:|:---:|:---:|
| *(a) `rung2` − `detach`* | | | |
| buu | +1.27 (+1.2×) | +4.60 (+9.7×)* | +3.33 (+2.8×)* |
| chair | +3.74 (+6.0×)* | +5.27 (+10.7×)* | +1.53 (+1.9×) |
| sofa | +2.94 (+3.7×)* | +7.29 (+4.9×)* | +4.35 (+2.6×)* |
| bike | +0.81 (+3.2×)* | +1.36 (+2.1×)* | +0.55 (+0.8×) |
| shrub | +1.68 (+60.6×)* | +1.84 (+15.5×)* | +0.16 (+1.3×) |
| pooled | +2.09 (+4.0×)* | +4.07 (+10.1×)* | +1.98 (+3.0×)* |
| pooled, no shrub | +2.19 (+3.4×)* | +4.63 (+9.1×)* | +2.44 (+3.0×)* |
| *(b) `rung2id` − `detach`* | | | |
| buu | +1.70 (+1.5×) | +5.14 (+6.6×)* | +3.44 (+2.6×)* |
| chair | +4.13 (+6.7×)* | +5.73 (+12.8×)* | +1.61 (+2.1×)* |
| sofa | +4.82 (+5.2×)* | +8.97 (+8.8×)* | +4.15 (+3.0×)* |
| bike | +1.12 (+4.5×)* | +2.12 (+3.3×)* | +1.00 (+1.4×) |
| shrub | +1.66 (+55.5×)* | +1.81 (+15.3×)* | +0.14 (+1.2×) |
| pooled | +2.69 (+5.2×)* | +4.75 (+16.5×)* | +2.07 (+3.5×)* |
| pooled, no shrub | +2.94 (+4.5×)* | +5.49 (+14.9×)* | +2.55 (+3.4×)* |

Note: bm PSNR effect (dB) of each OneCurve-GS model over `detach`: the paired difference of seed means, seeds 0–2. ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. ±1, ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views and ground truth are unchanged).  
<sup>a</sup> I: the ±2 effect minus the ±1 effect, paired by seed; its noise combines the four arms.  
