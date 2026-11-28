# M6 A2: are Rung 3's zone curves early-stopped at 10k? (curve loss only, no 3DGS)

LOM low-light training photos, `rung3` (fixed zone weights at s_init, 16-px guide) and `rung2id` (its base), identity init, replayed for 10000 and 50000 steps (the learning rate decays to 1% over each replay, so a 50000-step replay models a 50000-step run), seed 0, the same view order. Generated 2026-11-28 10:47 in 878 s by `rung2_replay.py` (bdfb0c2788cfae13; rung3.py 77beed49af5ae30a). Every number is *measured* on the replays; no normal-light image is read.

**Reading** (log, 2026-11-28, before the run; no decision depends on it): D = max over the grid of |F(10k) − F(50k)|; early-stopped if the largest D ≥ 0.01, converged by 10k otherwise. Built-in check: the 10k replays reproduce the preview's final objectives within 1e-06.

## Distance from the 50k end, outcome, built-in check

| scene | D_sh | D_lit | outcome_rung3 | D_rung2id | outcome_rung2id | check_d_objective_rung3 | check_d_objective_rung2id | check_ok | dist_10k_replay_to_trainer_mean |
|---|---|---|---|---|---|---|---|---|---|
| buu | 0.04710 | 0.04589 | early-stopped | 0.03364 | early-stopped | 0.00000 | 0.00000 | True | 0.00006 |
| chair | 0.02946 | 0.05490 | early-stopped | 0.03629 | early-stopped | 0.00000 | 0.00000 | True | 0.00005 |
| sofa | 0.05397 | 0.03768 | early-stopped | 0.03812 | early-stopped | 0.00000 | 0.00000 | True | 0.00007 |
| bike | 0.06803 | 0.06959 | early-stopped | 0.05909 | early-stopped | 0.00000 | 0.00000 | True | 0.00005 |
| shrub | 0.02115 | 0.05960 | early-stopped | 0.04495 | early-stopped | 0.00000 | 0.00000 | True | 0.00002 |


## Split and lit/shadow ratio of the pseudo-targets at both lengths (photo-only; the preview's definition)

| scene | split_short | split_long | ratio_photo_preview | ratio_rung2id_short | ratio_rung2id_long | ratio_rung3_short | ratio_rung3_long |
|---|---|---|---|---|---|---|---|
| buu | 0.386 | 0.395 | 2.066 | 1.544 | 1.549 | 1.231 | 1.241 |
| chair | 0.344 | 0.365 | 2.319 | 1.568 | 1.566 | 1.267 | 1.280 |
| sofa | 0.375 | 0.392 | 2.268 | 1.558 | 1.564 | 1.238 | 1.249 |
| bike | 0.175 | 0.260 | 1.719 | 1.292 | 1.357 | 1.124 | 1.162 |
| shrub | 0.171 | 0.192 | 1.850 | 1.280 | 1.278 | 1.132 | 1.134 |


## Curves at 50k on the grid at b = 1, 2, 4, 8, 16, 32, 64 (×255), γ, s, objectives

| scene | F_sh_long_x255 | F_lit_long_x255 | F_rung2id_long_x255 | gamma_rung3_short | gamma_rung3_long | gamma_rung2id_short | gamma_rung2id_long | s_rms_short_vs_long_rung3 | s_rms_short_vs_long_rung2id |
|---|---|---|---|---|---|---|---|---|---|
| buu | [50.3, 54.3, 69.6, 93.7, 148.7, 215.7, 229.1] | [49.2, 54.8, 65.8, 72.7, 85.1, 146.4, 229.3] | [50.8, 53.8, 68.7, 83.7, 117.7, 185.3, 229.3] | 0.1649 | 0.1645 | 0.1647 | 0.1643 | 0.0226 | 0.0100 |
| chair | [66.1, 72.4, 111.6, 162.9, 217.8, 229.3, 237.4] | [65.7, 73.4, 82.8, 88.9, 126.5, 229.6, 237.4] | [66.1, 72.7, 95.7, 121.4, 166.7, 229.2, 237.4] | 0.1087 | 0.1082 | 0.1086 | 0.1081 | 0.0174 | 0.0161 |
| sofa | [56.9, 63.4, 75.4, 98.9, 204.5, 223.6, 233.2] | [56.7, 63.8, 73.7, 79.7, 104.4, 197.4, 233.2] | [57.0, 63.4, 74.9, 89.6, 156.4, 210.9, 233.2] | 0.1372 | 0.1364 | 0.1368 | 0.1364 | 0.0141 | 0.0053 |
| bike | [80.6, 87.0, 113.8, 209.7, 231.0, 236.7, 242.5] | [80.2, 85.5, 101.0, 149.4, 220.3, 236.0, 242.5] | [80.9, 86.1, 107.3, 178.7, 225.5, 236.3, 242.6] | 0.0746 | 0.0747 | 0.0745 | 0.0747 | 0.0116 | 0.0129 |
| shrub | [86.5, 104.6, 149.7, 194.0, 227.8, 236.3, 242.3] | [82.0, 86.4, 110.9, 148.1, 211.4, 235.2, 242.3] | [85.3, 95.0, 130.0, 170.4, 219.4, 235.7, 242.3] | 0.0765 | 0.0765 | 0.0765 | 0.0764 | 0.0231 | 0.0346 |

| scene | objective_rung3_short | objective_rung3_long | objective_rung2id_short | objective_rung2id_long | ms_per_step_rung3 | ms_per_step_rung2id | seconds |
|---|---|---|---|---|---|---|---|
| buu | 0.00992 | 0.00986 | 0.00750 | 0.00746 | 1.78533 | 1.10557 | 175.70000 |
| chair | 0.00722 | 0.00714 | 0.00576 | 0.00571 | 1.78504 | 1.09926 | 177.30000 |
| sofa | 0.00860 | 0.00855 | 0.00636 | 0.00632 | 1.77441 | 1.09330 | 174.80000 |
| bike | 0.00487 | 0.00476 | 0.00450 | 0.00443 | 1.77329 | 1.09480 | 175.60000 |
| shrub | 0.00398 | 0.00394 | 0.00366 | 0.00363 | 1.76487 | 1.09277 | 174.40000 |


Figures: `figures/dist_by_step.png` (each long replay's distance to its own end); `figures/curves_short_long.png` (dark end, both lengths). Per-step values: `dist_by_step.csv`.
