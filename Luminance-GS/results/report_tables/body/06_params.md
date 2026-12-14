**TABLE VI.** Curve Parameters and Cost per Model

| Component | Luminance-GS (`official`, `detach`) | OneCurve-GS (`rung2`, `rung2id`) |
|:---|:---:|:---:|
| *Curve parameters* | | |
| global curve (one value per level) | 255 | — |
| bias network | 143,743 | — |
| shape network | 111,235 | — |
| color basis, per training view | 5 | — |
| shared curve F (K increments) | — | 32 |
| exposure s_k, per training view | — | 1 |
| shape prior γ | — | 1 |
| total for N training views | 255,233 + 5N | 32 + N + 1 |
| total on LOM (five scenes) | 255,343–255,448 | 55–76 |
| *Cost (LOM, mean of the runs)* | | |
| minutes per 10k-step run | 12.6, 7.9 | 4.6, 4.5 |

Note: Counts of the parameters that make the curves, built from the code: Luminance-GS's modules as the trainer creates them; OneCurve-GS's from each run's saved state (K + N + 1). N: the number of training views. The Gaussians' own parameters are not counted; every model has them. Minutes: wall-clock time per run on one GPU, the mean of the LOM runs, listed in the order of the column heading.  
