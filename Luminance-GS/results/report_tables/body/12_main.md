**TABLE XII.** Main Results on LOM and the Varying-Exposure Sets

| Model | bm PSNR (dB) ↑ | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ | Curve params<sup>a</sup> | Min/run<sup>b</sup> |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| *LOM, low light* | | | | | | |
| `official` | 22.00 ± 0.32 | 18.47 ± 0.40 | 0.8032 ± 0.0049 | 0.2944 ± 0.0039 | 255,343–255,448 | 12.6 |
| `detach` | 23.25 ± 0.07 | 18.33 ± 0.02 | 0.8042 ± 0.0016 | 0.2704 ± 0.0116 | 255,343–255,448 | 7.9 |
| `rung2` | 23.23 ± 0.07 | 18.26 ± 0.17 | 0.8025 ± 0.0011 | 0.2727 ± 0.0024 | 55–76 | 4.6 |
| `rung2id` | 23.67 ± 0.07 | 18.49 ± 0.12 | 0.8135 ± 0.0003 | 0.2634 ± 0.0017 | 55–76 | 4.5 |
| *Varying exposure, ±1 stop (M1)* | | | | | | |
| `official` | 19.31 ± 0.33 | 16.35 ± 0.59 | 0.7685 ± 0.0040 | 0.3517 ± 0.0073 | 255,343–255,448 | 13.2 |
| `detach` | 21.03 ± 0.72 | 16.87 ± 1.15 | 0.7748 ± 0.0126 | 0.3064 ± 0.0167 | 255,343–255,448 | 8.1 |
| `rung2` | 23.11 ± 0.11 | 18.25 ± 0.10 | 0.7949 ± 0.0031 | 0.2756 ± 0.0066 | 55–76 | 4.7 |
| `rung2id` | 23.71 ± 0.14 | 18.57 ± 0.10 | 0.8081 ± 0.0009 | 0.2623 ± 0.0024 | 55–76 | 4.4 |
| *Varying exposure, ±2 stops (E9)* | | | | | | |
| `official`<sup>c</sup> | not run | not run | not run | not run | — | — |
| `detach` | 18.52 ± 0.35 | 15.78 ± 0.24 | 0.7357 ± 0.0108 | 0.3755 ± 0.0234 | 255,343–255,448 | 7.2 |
| `rung2` | 22.59 ± 0.45 | 18.58 ± 0.07 | 0.7841 ± 0.0049 | 0.2868 ± 0.0101 | 55–76 | 4.6 |
| `rung2id` | 23.28 ± 0.20 | 19.04 ± 0.18 | 0.8008 ± 0.0026 | 0.2642 ± 0.0070 | 55–76 | 4.6 |
| *LOM, overexposure (E6)* | | | | | | |
| `official` | 21.69 ± 0.10 | 20.12 ± 0.06 | 0.8402 ± 0.0010 | 0.2208 ± 0.0041 | 255,343–255,448 | 11.1 |
| `detach` | 20.75 ± 0.10 | 18.49 ± 0.01 | 0.8265 ± 0.0005 | 0.2126 ± 0.0021 | 255,343–255,448 | 7.9 |
| `rung2` | 19.48 ± 0.02 | 18.59 ± 0.02 | 0.8109 ± 0.0004 | 0.2218 ± 0.0001 | 55–76 | 5.1 |
| `rung2id` | 19.55 ± 0.04 | 18.57 ± 0.02 | 0.8139 ± 0.0008 | 0.2201 ± 0.0008 | 55–76 | 5.1 |

Note: Mean ± sd over seeds 0–2 of the five-scene mean (buu, chair, sofa, bike, shrub), after 10k training steps; sd: sample standard deviation over the three seeds. PSNR: peak signal-to-noise ratio of the render against the ground truth. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better. ±1 and ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views are unchanged).  
<sup>a</sup> Curve parameters, range over the five scenes. `official` and `detach`: 255,233 + 5 per training view (color basis); OneCurve-GS: K + N + 1 (K = 32 curve increments, N training views, one shape prior γ), from each run's `rung2_state.json`.  
<sup>b</sup> Minutes per 10k-step run on one GPU (measured; the two runs interrupted by the PC sleeping are left out).  
<sup>c</sup> The official code was not run at ±2 stops (E9 ran `detach`, `rung2` and `rung2id`).  
