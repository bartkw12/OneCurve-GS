**TABLE XIX.** Hue Error on Bike's Saturated Pixels

| Model | LOM (°) ↓ | ±1 stop (°) ↓ |
|:---|:---:|:---:|
| *The main models* | | |
| `official` | 21.5 ± 1.3 | 16.9 ± 0.8 |
| `detach` | 31.8 ± 1.9 | 12.3 ± 1.0 |
| `rung2` | 38.5 ± 2.2 | 35.4 ± 0.7 |
| `rung2id` | 33.6 ± 0.5 | 27.0 ± 5.6 |
| *Variants built on `rung2id`* | | |
| `rung2idlum` (E5) | 9.6 ± 0.8 | 9.3 ± 0.9 |
| `rung2idmix` (E7) | 16.9 ± 3.2 | 15.3 ± 3.3 |
| `rung3` (M6) | 23.4 ± 2.0 | 23.1 ± 2.5 |
| `rung3b` (M6b) | 35.0 ± 3.2 | 27.8 ± 5.8 |
| `enhfit` (E10) | 8.1 ± 0.2 | not run<sup>a</sup> |

Note: Mean ± sd over seeds 0–2 of the hue error on bike's test views: the mean circular difference in HSV hue between render and ground truth, over pixels where the ground truth has saturation above 0.3 and value above 0.1 and the render has saturation above 0.05. sd: sample standard deviation over the three seeds. ↑/↓: higher/lower is better. ±1: LOM's training views with gains of up to ±1 stop (the test views are unchanged).  
<sup>a</sup> E10 was run on LOM only.  
