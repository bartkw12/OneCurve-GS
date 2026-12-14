**TABLE XXVI.** Every Variant and Its Exact Flags

| Code name | Script | Flags |
|:---|:---|:---|
| *Luminance-GS and its cells* | | |
| `official` | `simple_trainer_ours.py` | `(none)` |
| `detach` | `simple_trainer_ours.py` | `--detach_pseudo_target` |
| `frozenbasis` | `simple_trainer_ours.py` | `--freeze_color_basis` |
| `detachcurve` | `simple_trainer_ours.py` | `--detach_curve_in_target` |
| `detachexp` | `simple_trainer_ours.py` | `--detach_pseudo_target --dark_branch measured` |
| *OneCurve-GS (Rung 2) and its ablations* | | |
| `rung2` | `simple_trainer_ours.py` | `--curve_model rung2` |
| `rung2exp` | `simple_trainer_ours.py` | `--curve_model rung2 --dark_branch model` |
| `rung2id` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_F_init identity` |
| `rung2idexp` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_F_init identity --dark_branch model` |
| `rung2att` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_attach s` |
| `rung2noprior` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_prior none` |
| `rung2idlum` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_F_init identity --rung2_color luminance` |
| `rung2idmix` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_F_init identity --rung2_color mix` |
| *Two-zone curves (Rung 3 and 3b)* | | |
| `rung3` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_F_init identity --rung3_zones 2` |
| `rung3b` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_F_init identity --rung3_zones 2 --rung3_target anchored` |
| `rung3bt` | `simple_trainer_ours.py` | `--curve_model rung2 --rung2_F_init identity --rung3_zones 2 --rung3_target anchored --rung3_curves tied` |
| *Future-work pilot (E10): fixed targets on `rung2id`* | | |
| `enhraw` | `e10_train.py` | `--pseudo_target_dir results/enhfit/targets --e10_kind raw --curve_model rung2 --rung2_F_init identity` |
| `enhfit` | `e10_train.py` | `--pseudo_target_dir results/enhfit/targets --e10_kind fit --curve_model rung2 --rung2_F_init identity` |
| `enhfitrgb` | `e10_train.py` | `--pseudo_target_dir results/enhfit/targets --e10_kind fitrgb --curve_model rung2 --rung2_F_init identity` |
| `r2idfix` | `e10_train.py` | `--pseudo_target_dir results/enhfit/targets --e10_kind r2idfix_seedS --curve_model rung2 --rung2_F_init identity` |

Note: The flags each of the 20 variants adds to the training command, verbatim from `run_rung0.py` (`VARIANTS`) and, for E10's four arms, from `e10_runs.py`. Every run also gets `--data_dir`, `--exp_name`, `--result_dir`, `--seed`, `--max_steps`, `--diagnostics`. E10's arms run `e10_train.py`, a wrapper around the unchanged trainer that swaps in fixed pseudo-targets; S: the run's seed. What each variant changes: Table VII.  
