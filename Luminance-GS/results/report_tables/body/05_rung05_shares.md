**TABLE V.** What Carries the Detach Gain (Rung 0.5)

| Scene | Detach gain (× noise) | Curve, cut first (%) | Basis, frozen first (%) | Basis, frozen last (%) |
|:---|:---:|:---:|:---:|:---:|
| *bm PSNR (dB)* | | | | |
| buu | +0.38 (+1.1×) | — | — | — |
| chair | +2.15 (+11.3×)* | 85 | 26 | 15 |
| sofa | +2.19 (+5.7×)* | 129 | 31 | −29 |
| bike | +1.87 (+24.2×)* | 100 | −23 | 0 |
| shrub | −0.31 (−0.4×) | — | — | — |
| pooled | +1.26 (+6.8×)* | 90 | 42 | 10 |
| *LPIPS* | | | | |
| buu | +0.016 (+2.9×)* | 85 | −125 | 15 |
| chair | −0.027 (−6.6×)* | 90 | 60 | 10 |
| sofa | −0.016 (−2.6×)* | 210 | 150 | −110 |
| bike | −0.118 (−10.5×)* | 99 | 0 | 1 |
| shrub | +0.025 (+0.7×) | — | — | — |
| pooled | −0.024 (−3.0×)* | 89 | 64 | 11 |

Note: Detach gain: `detach` minus `official`, paired by seed, mean over seeds 0–2 (×: divided by the pooled per-run seed noise; *: beyond 2× noise, taken as real); for LPIPS a gain is a decrease. Shares of that gain: from detaching the curve first (`detachcurve` − `official`), and from freezing the color basis first (`frozenbasis` − `official`) or last (`detach` − `detachcurve`). Shares are shown only where the gain is real (—: not real); a share can exceed 100% or be negative. bm PSNR: brightness-matched PSNR.  
