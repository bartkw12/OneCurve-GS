**TABLE II.** Key Differences Between the Paper and the Released Code

| No. | Item | Paper [1] | Released code | Consequence here |
|:---:|:---|:---|:---|:---|
| 5 | Monotonicity | not enforced | not enforced (clamp to [0, 1] only) | Curves came out monotone anyway (shrub at most 5/255); OneCurve-GS makes F monotone by construction |
| 7 | Shape prior | L_po · L_s with learnable G, A, B; ε = 1e-4 | composition S(gamma curve); gamma = 1 + 0.1g, alpha = 0.5 + 0.002a, beta = 1 + 0.002b; input clamped at 1e-3 (lifts black to 0.30 to 0.64) | Lifts the black level, the inferred cause of the gray look on bike and shrub; OneCurve-GS fixes F(0) = 0 |
| 8 | CDF weight after step 3000 | 0.1 | 0.5 for low light (0.1 only for overexposure) | With rows 9 and 10 and the ×10 weight, the curve priors dominate the loss; kept unchanged in every model |
| 12 | Regression weights | L_in + L_out with equal weight | L_low + 0.5·L_enh | The method section quotes 0.5·L_enh, not equal weights |
| 13 | Pseudo-target gradient | not discussed | not detached, so L_enh trains the curve, the bias net and the color basis | The image loss also trains the curve and the color basis; `detach` stops it (Rung 0, Rung 0.5) |
| 14 | Seed | not stated | hard-coded 42 | The reproduction's runs all used seed 42; every other run uses seeds 0–2 |

Note: The differences between the paper [1] and the authors' released code that matter here: rows 5, 7, 8, 12, 13, 14 of the 14 in Appendix A, which also gives the code locations. Every run in this report uses the released code. L_low, L_enh: the losses on the dark and the enhanced render. The authors' README reports training fixes made after publication.  
