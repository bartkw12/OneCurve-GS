# Results: every run and every summary

Each training run is a folder `<root>/<scene>_<variant>_seed<seed>/`, and each root's `runs.csv` lists its runs: when each finished, whether it was ok, and its wall time. Each analysis writes a summary folder holding `tables.md`, `numbers.json` and `figures/`. All final numbers are in [`final_tables/`](final_tables/tables.md).

## The roots

| Root | Runs | What is in it | Results |
|---|---|---|---|
| [`rung0/`](rung0/) | 60 | Rung 0 and 0.5 on LOM: `baseline` (official), `detach`, `detachcurve`, `frozenbasis`. `<scene>_baseline_seed0` is the shared reference depth for every re-score | [Rung 0](../Implementation_guides/Rung0_results.md), [Rung 0.5](../Implementation_guides/Rung0.5_results.md) |
| [`vexp/`](vexp/) | 195 | The ±1-stop varying-exposure set: every model's runs there, and the set's manifest (`dataset/gains.json`) | [M1](../Implementation_guides/M1_vexp_results.md) and the later results |
| [`rung2/`](rung2/) | 90 | Rung 2 on LOM: `rung2`, `rung2id`, `rung2att`, `rung2noprior`, `rung2idlum`, `rung2idmix`, plus the curve previews and replays | [Rung 2](../Implementation_guides/Rung2_results.md), [M5](../Implementation_guides/M5_results.md), [E5](../Implementation_guides/E5_results.md), [E7](../Implementation_guides/E7_results.md) |
| [`h1b/`](h1b/) | 30 | H1b: `detach` and `rung2id` on LOM, seeds 3–5 | [M5](../Implementation_guides/M5_results.md) |
| [`overexp/`](overexp/) | 105 | Every run on LOM's overexposure set (`--exp_name over_exp`) | [M5](../Implementation_guides/M5_results.md) |
| [`rung3/`](rung3/), [`rung3b/`](rung3b/) | 15, 30 | Rung 3 and Rung 3b on LOM; their previews hold the logged predictions | [M6](../Implementation_guides/M6_results.md), [M6b](../Implementation_guides/M6b_results.md) |
| [`long50k/`](long50k/) | 45 | E8: 50k-step runs (and their 10k/25k checkpoint scores) | [E8](../Implementation_guides/E8_results.md) |
| [`vexp2/`](vexp2/) | 45 | E9: the ±2-stop set (manifest in `dataset/`) | [E9](../Implementation_guides/E9_results.md) |
| [`enhfit/`](enhfit/) | 60 | A4 and A4+ (CPU fits of the 2D-enhancer targets) and E10 (those targets trained into 3DGS) | [E10](../Implementation_guides/E10_results.md), [A4+](../Implementation_guides/A4plus_results.md) |
| [`oracle/`](oracle/) | — | A3: the oracle error budget (CPU) | [A3](../Implementation_guides/A3_results.md) |
| [`reproduction/`](reproduction/) | — | The first reproduction of the official code (seed 42, three runs on buu, chair and sofa) | [`average_results.md`](reproduction/average_results.md) |
| [`final_tables/`](final_tables/tables.md) | — | T1–T4, the scorecard, the experiment index and the summary figures (M7) | — |
| [`final_figures/`](final_figures/report_figures.md) | — | V1's test-view stills and keyframe sheets, the report figure index, and the README media manifest | [V1](../Implementation_guides/V1_figures.md) |

In all: 675 training runs, 94.7 GPU-hours.

## One run's folder

| Path | Tracked in git | What |
|---|---|---|
| `cfg.json` | yes | every option the run used (its `data_dir` is a path on the original PC; [`examples/paths.py`](../examples/paths.py) maps it onto any clone) |
| `stats/val_step*.json`, `train_step*.json` | yes | the trainer's own evaluations (`val_step9999.json` is the final 10k one) |
| `rescore/val_summary.json`, `val_metrics.csv`, `pseudo_targets.csv`, `consistency.csv` | yes | the re-score against the shared reference depth: the numbers every table uses |
| `diagnostics/*.csv`, `rung2_state.json`, `timing.json` | yes | curve, exposure, loss and consistency measurements; Rung 2's learned F, s and γ |
| `ckpts/ckpt_9999.pt` | no | the trained Gaussians. The seed-0 checkpoints of the four main models are in the [`v2.0` release](../../../../releases/tag/v2.0); [`download_pretrained.py`](../examples/download_pretrained.py) puts them here |
| `renders/`, `renders_depth/`, `videos/`, `tb/`, `diagnostics/*.npz`, `*.png` | no | images, curve snapshots and TensorBoard logs, on the original PC only |

## Protected outputs

Every finished summary and results document is listed in [`examples/protected.py`](../examples/protected.py) (`python protected.py` prints the list), and the analysis scripts refuse to write there. To check or extend an analysis, give its script `--out` with a new folder, for example `results/rung2/smoke_check/` (`smoke*` folders are git-ignored).
