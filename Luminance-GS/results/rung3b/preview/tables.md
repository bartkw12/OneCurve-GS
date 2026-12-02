# M6b preview: rung3b's, rung3bt's and rung2id's curve training replayed on the training photos (no 3DGS)

10000 steps per scene (learning rate decayed to 1%), identity init, seed 0, the same view order for every model; zone weights fixed at s_init with a 16-px guide, as the trainer builds them. rung3b: anchored zone targets, two curves; rung3bt: the same targets, one tied curve (the control). Training photos only: no normal-light image is read. Generated 2026-12-02 15:35 in 574 s by `rung2_replay.py` (6040d186d772b877; rung3.py d8d973674f20d78e). Every number is *measured* on the replay. Plan: `M6b_rung3b_plan.md` test 5 and section 4.4.

**Stop rule** (plan test 5): a curve not strictly increasing; every decision scene with max |F_sh − F_lit| < 0.01; s (rung3b or rung3bt) more than 0.05 stops RMS from the rung2id replay's; rung3b's lit/shadow ratio more than 0.05 below rung2id's in a decision scene; a failed built-in check. **pass: the batch can be proposed**.

## Built-in checks

rung2id replay against M6's preview (objective and ratio, within 1e-6); the replays against step 0's printed numbers (plan 1.3; within 0.0006 for 3-decimal values and 0.6 for x255 levels); tied rung3 (M6's targets, one curve) against the rung2id replay (within 0.0001).

| scene | d_objective_rung2id_vs_m6 | d_ratio_rung2id_vs_m6 | step0_max_gap_3dec | step0_max_gap_x255 | tied_rung3_minus_rung2id_max |
|---|---|---|---|---|---|
| buu | 0.0e+00 | 0.0e+00 | 4.6e-04 | 5.0e-01 | 1.2e-07 |
| chair | 0.0e+00 | 0.0e+00 | 4.2e-04 | 5.0e-01 | 1.2e-07 |
| sofa | 0.0e+00 | 0.0e+00 | 3.4e-04 | 5.0e-01 | 1.2e-07 |
| bike | 0.0e+00 | 0.0e+00 | 4.7e-04 | 5.0e-01 | 6.0e-08 |
| shrub | 0.0e+00 | 0.0e+00 | 3.9e-04 | 5.0e-01 | 1.2e-07 |


## Predicted directions (plan 4.4, on rung3b − rung3bt; logged before the batch)

| scene | Δ sat (rung3b − rung3bt) | prediction (LOM val sat ratio) |
|---|---|---|
| buu | 0.0390 | + |
| chair | 0.0303 | + |
| sofa | 0.0356 | + |
| bike | -0.0008 | no prediction |

| scene | Δ hue drift (°, rung3b − rung3bt) | prediction (LOM val hue error) |
|---|---|---|
| bike | -0.337 | no prediction |


## Lit/shadow brightness of the pseudo-targets (w-weighted mean grey; rung3 from M6's preview)

| scene | photo_lit_over_sh | rung2id_lit_over_sh | rung3_lit_over_sh | rung3bt_lit_over_sh | rung3b_lit_over_sh | ratio_3b_minus_2id | ratio_3b_minus_3bt | ratio_3_minus_2id | rung3b_inverted_share | rung3bt_inverted_share |
|---|---|---|---|---|---|---|---|---|---|---|
| buu | 2.066 | 1.544 | 1.231 | 1.550 | 1.504 | -0.040 | -0.046 | -0.313 | 0.000 | 0.000 |
| chair | 2.319 | 1.568 | 1.267 | 1.678 | 1.622 | 0.054 | -0.056 | -0.301 | 0.000 | 0.000 |
| sofa | 2.268 | 1.558 | 1.238 | 1.595 | 1.516 | -0.042 | -0.079 | -0.320 | 0.000 | 0.000 |
| bike | 1.719 | 1.292 | 1.124 | 1.288 | 1.279 | -0.014 | -0.009 | -0.168 | 0.000 | 0.000 |
| shrub | 1.850 | 1.280 | 1.132 | 1.283 | 1.276 | -0.004 | -0.007 | -0.147 | 0.000 | 0.000 |


## Curves at b = 1, 2, 4, 8, 16, 32, 64 (×255), split, γ, exposures, objectives (LOM)

| scene | F_sh_x255 | F_lit_x255 | F_tied_x255 | F_rung2id_x255 | split_rung3b | split_rung3 |
|---|---|---|---|---|---|---|
| buu | [42.4, 52.0, 63.8, 76.3, 123.2, 214.7, 231.2] | [44.4, 57.1, 75.2, 93.4, 118.3, 188.4, 231.8] | [43.0, 54.2, 69.0, 84.4, 120.9, 203.0, 231.5] | [42.2, 52.2, 66.1, 82.8, 118.8, 187.6, 230.0] | 0.161 | 0.386 |
| chair | [52.6, 65.7, 84.2, 118.5, 199.4, 230.4, 238.6] | [55.7, 69.0, 86.0, 108.9, 172.0, 229.7, 238.7] | [54.4, 67.6, 85.3, 113.1, 184.2, 229.9, 238.6] | [56.9, 71.6, 93.3, 120.8, 173.5, 229.4, 238.6] | 0.107 | 0.344 |
| sofa | [46.9, 57.7, 71.1, 95.1, 185.2, 226.3, 236.0] | [51.2, 63.5, 79.7, 100.6, 149.6, 214.2, 236.0] | [49.7, 61.0, 75.5, 97.9, 168.1, 220.6, 235.8] | [47.2, 57.9, 72.0, 96.3, 152.7, 209.9, 234.0] | 0.156 | 0.375 |
| bike | [65.2, 84.3, 117.4, 188.3, 231.0, 239.4, 244.7] | [70.5, 91.4, 124.0, 178.4, 226.9, 238.4, 244.6] | [68.1, 88.0, 121.0, 183.3, 228.9, 238.9, 244.6] | [65.9, 84.9, 116.7, 176.3, 225.8, 237.6, 244.0] | 0.049 | 0.175 |
| shrub | [71.4, 93.1, 127.9, 177.5, 224.3, 237.8, 244.1] | [75.7, 97.8, 130.1, 172.1, 218.1, 236.6, 244.0] | [73.6, 95.5, 129.1, 174.7, 221.2, 237.2, 244.0] | [73.8, 95.8, 128.6, 171.3, 218.0, 236.3, 243.7] | 0.033 | 0.171 |

| scene | gamma_rung3b | gamma_rung3bt | gamma_rung2id | s_rms_rung3b_vs_rung2id | s_rms_rung3bt_vs_rung2id | s_move_rung3b | s_move_rung3bt | s_move_rung2id | objective_rung3b | objective_rung3bt | objective_rung2id |
|---|---|---|---|---|---|---|---|---|---|---|---|
| buu | 0.15463 | 0.15457 | 0.16470 | 0.01871 | 0.03077 | 0.02021 | 0.03242 | 0.00258 | 0.00814 | 0.00851 | 0.00750 |
| chair | 0.10828 | 0.10826 | 0.10863 | 0.00420 | 0.00504 | 0.00294 | 0.00369 | 0.00311 | 0.00644 | 0.00655 | 0.00576 |
| sofa | 0.12460 | 0.12444 | 0.13684 | 0.01022 | 0.01131 | 0.00825 | 0.00962 | 0.00257 | 0.00696 | 0.00728 | 0.00636 |
| bike | 0.07093 | 0.07088 | 0.07449 | 0.00097 | 0.00109 | 0.00211 | 0.00225 | 0.00185 | 0.00455 | 0.00458 | 0.00450 |
| shrub | 0.07440 | 0.07439 | 0.07647 | 0.00088 | 0.00091 | 0.00195 | 0.00196 | 0.00161 | 0.00374 | 0.00375 | 0.00366 |


## Anchoring powers (median, min, max over views) and zone shares (LOM)

| scene | views | beta_sh | beta_lit | zone_shares_mean |
|---|---|---|---|---|
| buu | 22 | [1.993256060732552, 1.7249900066873274, 2.8133152136799446] | [0.37453452864537856, 0.3293935559540575, 0.4108266736105103] | [0.5350906848907471, 0.46490925550460815] |
| chair | 43 | [2.9961993721012954, 2.7077153371118508, 3.3494185625001327] | [0.4322864713765118, 0.39606332521018545, 0.4604629615497175] | [0.4390755891799927, 0.5609244108200073] |
| sofa | 29 | [2.400533906742858, 2.276615965384706, 2.5970641424115257] | [0.3543615274815661, 0.3232783775426621, 0.39886180638507884] | [0.519137442111969, 0.4808625876903534] |
| bike | 36 | [1.9344484238686017, 1.7727372215440331, 2.034149174119624] | [0.4979503717589137, 0.4798558422972829, 0.521636606390844] | [0.4849761426448822, 0.5150238871574402] |
| shrub | 30 | [1.6991549553591185, 1.6279725754550596, 1.7989162779545467] | [0.6074644076601068, 0.5702217140557877, 0.6352482694940688] | [0.4845634400844574, 0.515436589717865] |


## Colour on chromatic photo pixels (mean HSV saturation; hue drift from the photo, °)

| scene | photo_sat_chroma | rung2id_sat_chroma | rung3bt_sat_chroma | rung3b_sat_chroma | d_sat_rung3b_vs_rung3bt | d_sat_rung3b_vs_rung2id | rung2id_hue_drift_deg | rung3bt_hue_drift_deg | rung3b_hue_drift_deg | d_hue_rung3b_vs_rung3bt | d_hue_rung3b_vs_rung2id |
|---|---|---|---|---|---|---|---|---|---|---|---|
| buu | 0.5249 | 0.3555 | 0.3539 | 0.3928 | 0.0390 | 0.0374 | 4.8766 | 7.9354 | 6.1594 | -1.7760 | 1.2827 |
| chair | 0.3700 | 0.2246 | 0.2204 | 0.2507 | 0.0303 | 0.0262 | 4.2721 | 6.6517 | 5.1146 | -1.5371 | 0.8424 |
| sofa | 0.5779 | 0.3885 | 0.4070 | 0.4426 | 0.0356 | 0.0540 | 2.5804 | 3.2945 | 4.0288 | 0.7343 | 1.4484 |
| bike | 0.6325 | 0.3651 | 0.3570 | 0.3561 | -0.0008 | -0.0090 | 10.4000 | 10.9766 | 10.6399 | -0.3368 | 0.2399 |
| shrub | 0.7003 | 0.4432 | 0.4469 | 0.4474 | 0.0005 | 0.0042 | 4.4755 | 4.6024 | 4.4882 | -0.1141 | 0.0127 |


## Varying set (exposure check)

| scene | split_rung3b | s_rms_rung3b_vs_rung2id | s_rms_rung3bt_vs_rung2id | s_move_rung3b | s_move_rung3bt | s_move_rung2id | increasing_rung3b | increasing_rung3bt | increasing_rung2id |
|---|---|---|---|---|---|---|---|---|---|
| buu | 0.1638 | 0.0199 | 0.0324 | 0.0218 | 0.0345 | 0.0058 | True | True | True |
| chair | 0.1095 | 0.0060 | 0.0070 | 0.0034 | 0.0044 | 0.0039 | True | True | True |
| sofa | 0.1657 | 0.0112 | 0.0122 | 0.0082 | 0.0097 | 0.0048 | True | True | True |
| bike | 0.0484 | 0.0015 | 0.0017 | 0.0056 | 0.0056 | 0.0054 | True | True | True |
| shrub | 0.0330 | 0.0010 | 0.0011 | 0.0042 | 0.0042 | 0.0038 | True | True | True |


Figures: `figures/zone_curves.png`; `figures/bike_29_photo4_wlit_rung2id_rung3bt_rung3b.png` (photo ×4 | w_lit | rung2id | rung3bt | rung3b pseudo-targets).
