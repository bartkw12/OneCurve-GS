**TABLE I.** Reported LOM Low-Light Results of Prior Methods

| Method | Approach | PSNR (dB) ↑ | SSIM ↑ | LPIPS ↓ |
|:---|:---|:---:|:---:|:---:|
| Luminance-GS | 3DGS with per-view curves | 18.34 | 0.799 | 0.294 |
| 3DGS | 3DGS on the dark photos | 6.88 | 0.157 | 0.662 |
| 3DGS + Z-DCE | enhance the renders | 13.64 | 0.672 | 0.408 |
| Z-DCE + 3DGS | enhance the photos first | 13.45 | 0.702 | 0.349 |
| 3DGS + SCI | enhance the renders | 15.22 | 0.748 | 0.430 |
| SCI + 3DGS | enhance the photos first | 11.73 | 0.692 | 0.407 |
| 3DGS + NeRCo | enhance the renders | 17.21 | 0.712 | 0.421 |
| NeRCo + 3DGS | enhance the photos first | 17.59 | 0.727 | 0.345 |
| LLVE + 3DGS | enhance the photos first | 16.43 | 0.728 | 0.399 |
| SGZ + 3DGS | enhance the photos first | 14.14 | 0.706 | 0.353 |
| AME-NeRF* | NeRF-based | 17.65 | 0.729 | 0.405 |
| Aleth-NeRF (0.45) | NeRF-based | 19.87 | 0.754 | 0.417 |
| Aleth-NeRF (0.4) | NeRF-based | 17.64 | 0.736 | 0.415 |

Note: Values as reported in [1], Table 6 (mean over the five LOM scenes); not rerun here. "A + 3DGS" enhances the training photos with method A first; "3DGS + A" enhances the renders, as [1] names them. ↑/↓: higher/lower is better. These numbers and ours come from different code versions and seeds; Table III is the like-for-like comparison.  
*: the mark is [1]'s, copied as printed. The value in parentheses after Aleth-NeRF is also as printed in [1].  
