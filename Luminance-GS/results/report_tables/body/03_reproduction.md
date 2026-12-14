**TABLE III.** The Official Code: Reported and Reproduced Results on LOM

| Scene | PSNR (dB) ↑ [1] |  ours | SSIM ↑ [1] |  ours | LPIPS ↓ [1] |  ours | bm PSNR (dB) ↑ ours |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| *(a) Low light* | | | | | | | |
| buu | 18.09 | 20.81 ± 0.21 | 0.877 | 0.909 ± 0.002 | 0.193 | 0.186 ± 0.005 | 26.00 ± 0.33 |
| chair | 19.82 | 17.76 ± 0.36 | 0.835 | 0.839 ± 0.003 | 0.367 | 0.338 ± 0.007 | 20.94 ± 0.16 |
| sofa | 20.12 | 23.22 ± 0.58 | 0.871 | 0.899 ± 0.008 | 0.259 | 0.276 ± 0.010 | 25.22 ± 0.46 |
| bike | 18.27 | 18.42 ± 0.45 | 0.749 | 0.752 ± 0.004 | 0.411 | 0.409 ± 0.021 | 19.45 ± 0.13 |
| shrub | 15.40 | 12.13 ± 1.13 | 0.666 | 0.616 ± 0.020 | 0.241 | 0.263 ± 0.005 | 18.37 ± 0.99 |
| mean | 18.34 | 18.47 ± 0.40 | 0.799 | 0.803 ± 0.005 | 0.294 | 0.294 ± 0.004 | 22.00 ± 0.32 |
| *(b) Overexposure* | | | | | | | |
| buu | 19.67 | 17.54 ± 0.37 | 0.811 | 0.854 ± 0.002 | 0.311 | 0.303 ± 0.010 | 21.60 ± 0.17 |
| chair | 22.63 | 21.85 ± 0.30 | 0.856 | 0.841 ± 0.001 | 0.207 | 0.225 ± 0.003 | 21.24 ± 0.33 |
| sofa | 21.16 | 20.63 ± 0.07 | 0.878 | 0.871 ± 0.005 | 0.204 | 0.210 ± 0.010 | 20.33 ± 0.06 |
| bike | 24.05 | 24.78 ± 0.02 | 0.851 | 0.857 ± 0.001 | 0.216 | 0.192 ± 0.005 | 24.84 ± 0.09 |
| shrub | 16.04 | 15.83 ± 0.04 | 0.780 | 0.778 ± 0.002 | 0.173 | 0.175 ± 0.001 | 20.44 ± 0.03 |
| mean | 20.71 | 20.12 ± 0.06 | 0.835 | 0.840 ± 0.001 | 0.222 | 0.221 ± 0.004 | 21.69 ± 0.10 |

Note: [1]: the values the paper reports (its Tables 6 and 7). Ours: the released code, mean ± sd over seeds 0–2; the mean row averages each seed's five scenes first. PSNR is raw PSNR, as in [1]; [1] does not report bm PSNR. bm PSNR: PSNR after scaling the render to the ground truth's mean brightness. sd: sample standard deviation over the three seeds. ↑/↓: higher/lower is better. A separate seed-42 reproduction (3 runs per scene, made before seeds were added) gave PSNR buu 21.30, chair 17.48, sofa 23.41 dB.  
