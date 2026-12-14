**TABLE XXV.** Differences Between the Paper and the Released Code

| No. | Item | Paper [1] | Released code | Where in the code |
|:---:|:---|:---|:---|:---|
| 1 | Color roles | base color c renders the dark image; c_out = a·c + b renders the bright one | Reversed. Base SH colors render the bright image; `c·adjust_k + adjust_b` renders the dark one | `rasterize_splats` |
| 2 | Color matrix M_k | free invertible 3×3 per view (9 numbers) | orthonormal basis from 5 numbers (3 real degrees of freedom), with min-max encoding per axis | `tools.py:pixel_project` |
| 3 | Curve length | 256 | 255 | `self.curve`, `CrossAttention` output |
| 4 | Lookup | not specified | truncation `int(254·t)`, no interpolation, no gradient to pixel values | `tools.py:LUT_mapping` |
| 5<sup>a</sup> | Monotonicity | not enforced | not enforced (clamp to [0, 1] only) | `curve_forward` |
| 6 | Curve per channel | L_k applied to the mapped image | one curve for all three projected channels | `curve_forward` |
| 7<sup>a</sup> | Shape prior | L_po · L_s with learnable G, A, B; ε = 1e-4 | composition S(gamma curve); gamma = 1 + 0.1g, alpha = 0.5 + 0.002a, beta = 1 + 0.002b; input clamped at 1e-3 (lifts black to 0.30 to 0.64) | `curve_forward`, `losses.py:gamma_curve`, `s_curve` |
| 8<sup>a</sup> | CDF weight after step 3000 | 0.1 | 0.5 for low light (0.1 only for overexposure) | `HistogramPriorLoss.forward` |
| 9 | Smoothness | separate L_tv = (1/255)·Σ squared differences | inside L_hist as 0.1·mean of squared differences, then ×10 with the rest | `HistogramPriorLoss.forward` |
| 10 | Extra term | none | 0.01·MSE(P_k, CDF_k) | `HistogramPriorLoss.forward` |
| 11 | CDF source | input image | channel mean of a ¼-size image, 255 bins | `HistogramPriorLoss.` `compute_histogram_equalization` |
| 12<sup>a</sup> | Regression weights | L_in + L_out with equal weight | L_low + 0.5·L_enh | `train()` |
| 13<sup>a</sup> | Pseudo-target gradient | not discussed | not detached, so L_enh trains the curve, the bias net and the color basis | `train()`; our `--detach_pseudo_target` |
| 14<sup>a</sup> | Seed | not stated | hard-coded 42 | our `--seed` (default 42) |

Note: All 14 differences we found between the paper [1] and the authors' released code, with where each one is in the code: functions and classes of `simple_trainer_ours.py`, `losses.py` and `tools.py`. Every run in this report uses the released code. L_low, L_enh: the losses on the dark and the enhanced render.  
<sup>a</sup> One of the 6 rows in Table II, which gives its consequence here.  
