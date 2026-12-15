**TABLE XX.** Rung 3 and Rung 3b: Zone Targets and Curve Freedom

| Arm or reading | Definition | LOM | ±1 stop |
|:---|:---|:---:|:---:|
| *(a) The four arms: pooled bm PSNR (dB), mean ± sd* | | | |
| `rung2id` | M6's zone targets, curves tied (one curve) | 23.67 ± 0.07 | 23.71 ± 0.14 |
| `rung3` | M6's zone targets, curves free | 20.21 ± 0.08 | 20.07 ± 0.09 |
| `rung3bt` | anchored targets, curves tied | 23.31 ± 0.13 | 23.43 ± 0.05 |
| `rung3b` | anchored targets, curves free | 23.66 ± 0.01 | 23.43 ± 0.07 |
| *(b) The readings: pooled bm PSNR effect (dB) and its size in seed noise* | | | |
| H4: hurts | L_z = `rung3` − `rung2id` | −3.45 (−45.1×)* | −3.64 (−31.2×)* |
| A | A = `rung3bt` − `rung2id` | −0.36 (−3.4×)* | −0.28 (−2.7×)* |
| H4b: mixed | L_a = `rung3b` − `rung3bt` | +0.35 (+3.8×)* | −0.00 (−0.0×) |
| — | `rung3b` − `rung2id` | −0.00 (−0.1×) | −0.29 (−2.6×)* |
| H4c: explained | I = L_a − L_z (four-arm noise) | +3.81 (+31.7×)* | +3.64 (+27.8×)* |
| H4c | R′ = 1 − L_a/L_z | 1.10 | 1.00 |

Note: (a) Mean ± sd over seeds 0–2 of the five-scene pooled bm PSNR; sd: sample standard deviation over the three seeds. (b) Each effect: the first arm minus the second, paired by seed; I and R′ combine the four arms (I's noise is the four-arm noise). ×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. ±1: LOM's training views with gains of up to ±1 stop (the test views are unchanged). Verdicts as in Table XIII.  
