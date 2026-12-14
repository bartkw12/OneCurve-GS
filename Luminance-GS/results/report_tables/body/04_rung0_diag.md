**TABLE IV.** Diagnostics of the Official Learned Curves (Rung 0)

| Scene | Training views | Decreasing steps, max | Negative mass, max (1/255) | PC1 share (%) | PC1–brightness correlation (abs.) | Cross-view spread (1/255) | Levels used (%) |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| buu | 22 | 0 | 0.01 | 99.8 | 1.000 | 4.3 | 24.8 |
| chair | 43 | 0 | 0.00 | 99.3 | 0.987 | 2.2 | 14.1 |
| sofa | 29 | 0 | 0.00 | 99.5 | 0.976 | 2.7 | 18.9 |
| bike | 36 | 1 | 0.05 | 99.3 | 0.998 | 1.6 | 21.1 |
| shrub | 30 | 11 | 5.13 | 99.5 | 0.996 | 2.8 | 23.2 |

Note: The released code (runs named baseline), seeds 0–2, at step 10k; means over seeds, except the two "max" columns (the worst view in any seed). Decreasing steps: adjacent levels where a view's curve falls; negative mass: the total fall, in 1/255. PC1 share: the share of the variance of the centered per-view curves that the first principal component explains; correlation: of its score with the view's mean input level. Cross-view spread: the per-level standard deviation across views, over the levels the pixels use. Levels used: the share of the 255 levels that any pixel uses.  
