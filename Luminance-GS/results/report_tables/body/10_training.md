**TABLE X.** Training Settings

| Setting | Luminance-GS (`official`, `detach`) | OneCurve-GS (`rung2`, `rung2id`) |
|:---|:---|:---|
| *Shared by every model* | | |
| training steps; batch size | 10,000; 1 | 10,000; 1 |
| seeds | 0, 1, 2 (and 3–5 for H1b) | 0, 1, 2 (and 3–5 for H1b) |
| SSIM weight λ in L_low and L_enh | 0.2 | 0.2 |
| loss weights: L_low, L_enh, L_spa, curve loss | 1, 0.5, 1, 10 | 1, 0.5, 1, 10 |
| Gaussians: SH degree; initial opacity | 3; 0.1 | 3; 0.1 |
| learning rates: means; scales; rotations; opacities | 1.6e-4 × scene scale; 5e-3; 1e-3; 5e-2 | 1.6e-4 × scene scale; 5e-3; 1e-3; 5e-2 |
| learning rates: SH base; SH rest; k and b | 2.5e-3; 2.5e-3 / 20; 2.5e-3 | 2.5e-3; 2.5e-3 / 20; 2.5e-3 |
| *The curve* | | |
| curve learning rate (weight decay) | global curve 1e-3 (1e-4); networks 1e-5 (1e-5); color basis 2e-4 (1e-4) | F and γ 0.01; s_k 0.001 (none) |
| curve shape | 255 values plus two networks | K = 32 increments, quadratic knots |
| curve initialization | identity | HE-CDF (`rung2`); identity (`rung2id`) |
| exposure initialization | — | log2 of the mean brightness ratio, mean zero |
| curve-loss weights: fit w; smoothness; prior | w = 1, then 0.5 from step 3,000; 0.1; 0.5 (a network per view) | same; 0.1; 0.5 (one γ on F) |
| pseudo-target in L_enh | attached (`official`); detached (`detach`) | detached (computed without gradient) |
| dark branch | shared | shared |

Note: Read from the trainer's defaults and checked against each model's saved configuration (buu, seed 0). Every run trains for 10,000 steps. Loss weights from `train()` (line 831 of `simple_trainer_ours.py`). Learning rates are Adam's. Every other setting is the official default (Appendix F).  
