<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/onecurve-gs_dark_animated.svg">
  <img alt="OneCurve-GS: one shared tone curve + per-view exposure for low-light 3DGS" src="docs/assets/brand/onecurve-gs_light_animated.svg" width="720">
</picture>

**Low-light 3D Gaussian Splatting with one shared tone curve and one exposure per view:<br>3,400–4,600× fewer curve parameters than Luminance-GS, tested in 675 runs against readings logged before each run.**

[![Built on Luminance-GS (CVPR 2025)](https://img.shields.io/badge/built%20on-Luminance--GS%20(CVPR%202025)-2f4f8f)](https://github.com/cuiziteng/Luminance-GS)
[![Python 3.9](https://img.shields.io/badge/python-3.9-3776AB?logo=python&logoColor=white)](environment/system.md)
[![PyTorch 1.13.1](https://img.shields.io/badge/PyTorch-1.13.1-EE4C2C?logo=pytorch&logoColor=white)](environment/system.md)
[![CUDA 11.7](https://img.shields.io/badge/CUDA-11.7-76B900?logo=nvidia&logoColor=white)](environment/system.md)
[![gsplat 1.0.0](https://img.shields.io/badge/gsplat-1.0.0-555555)](https://github.com/nerfstudio-project/gsplat)
[![Experiments frozen: v2.0](https://img.shields.io/badge/experiments%20frozen-v2.0-e8731f)](../../tree/v2.0)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

</div>

<p align="center">
  <img src="docs/assets/hero_bike_side.webp" width="100%" alt="The bike scene on a camera path through the captured views: left, the scene's dark branch at its true brightness; right, OneCurve-GS's enhanced render.">
</p>
<p align="center"><sub>
The LOM <i>bike</i> scene on a camera path through the captured views (model <code>rung2id</code>, seed 0).
<b>Left:</b> the scene's dark branch, rendered at its true brightness (×1, no gain). It is trained to match the low-light photos, so it shows roughly what the camera saw.
<b>Right:</b> OneCurve-GS's enhanced render of the same 3D Gaussians. <a href="docs/assets/hero_bike_side.mp4">MP4</a>
</sub></p>

## TL;DR

- **The question.** [Luminance-GS](https://github.com/cuiziteng/Luminance-GS) (Cui, Chu and Harada, CVPR 2025) builds a normally lit 3DGS scene from low-light photos without any normal-light photo. It brightens every photo with its own tone curve, made by two networks (255,343–255,448 curve parameters per scene), and the Gaussians learn to match the result. Does that machinery reduce to **one shared monotone curve plus one exposure per view**?

  $$L_k(x) = F\big(\min(1,\ 2^{s_k}x)\big)$$

  with $F$ monotone by construction (32 knots, $F(0)=0$) and one number $s_k$ per view: 55–76 parameters per scene.
- **On LOM:** level with the detached official curves on pooled brightness-matched PSNR (23.23 against 23.25 dB). The pre-registered H1 rule still fails on one scene (bike, −0.15 dB, −3.8× seed noise). The identity-initialised variant `rung2id` meets all 12 checks on fresh seeds (H1b).
- **When exposure varies across the photos,** the reduced model wins: +2.11 dB at ±1 stop (5.3× noise) and +4.07 dB at ±2 stops (10.1×). As predicted before the run, the advantage grows with the spread.
- **Negative result:** local zone curves (Rung 3) lose 3.5 dB. A pre-registered 2×2 traces the loss to their zone targets, not to locality. An oracle budget puts the remaining error in the unsupervised target, not in the curve model.
- **How it was tested:** 675 training runs (94.7 GPU-hours). 42 readings, each with its decision rule logged before its run; 15 of the 22 logged predictions came true. The tables below are generated from the per-run files and cross-checked by script.

## Contents

[Findings](#findings) · [Method](#method) · [Results](#results) · [Explore it interactively](#explore-it-interactively) · [Quick start](#quick-start) · [Reproduce every experiment](#reproduce-every-experiment) · [Repository map](#repository-map) · [Research practice](#research-practice) · [How this project used AI](#how-this-project-used-ai) · [Limitations](#limitations) · [Citation](#citation) · [Acknowledgements and licence](#acknowledgements-and-licence)

## Findings

Every confirmatory reading, with the effect that decided it.
- **Effects:** paired by seed (0–2), in the metric's units, with the effect divided by the seed noise in brackets. An effect is real beyond 2×.
- **bm PSNR:** PSNR after scaling the render to the ground truth's mean brightness.
- **The full scorecard:** all 42 readings (confirmatory, pre-registered exploratory and post hoc) with their predictions, in [`T2`](Luminance-GS/results/final_tables/tables.md#t2-scorecard-every-reading-by-class).

<!-- final_tables:BEGIN scorecard -->
| Reading | Claim | Metric | Effect (× noise) | Verdict | Predicted |
|---|---|---|---|---|---|
| H1 | On LOM, Rung 2 matches detach within the detectable effect | bm PSNR, bike (the check that fails) | −0.15 (−3.8×) | **not supported** | — |
| H2 | On the varying set, Rung 2 beats detach | bm PSNR, pooled | +2.11 (+5.3×) | **supported** | — |
| H1b | The identity-init variant meets the H1 rule on fresh seeds 3–5 | bm PSNR, pooled | +0.37 (+3.7×) | **supported** | — |
| H1-over | The H1 rule holds on LOM's overexposure set | bm PSNR, pooled | −1.26 (−17.6×) | **not supported** | — |
| H2b(a) | The identity init helps on the varying set | bm PSNR, pooled | +0.61 (+5.1×) | **confirmed** | — |
| H2b(b) | The H2 rule holds for the identity-init variant | bm PSNR, pooled | +2.72 (+6.8×) | **supported** | — |
| H2 ±2 | H2's rule replicates at ±2 stops | bm PSNR, pooled | +4.07 (+10.1×) | **replicates** | — |
| E9 I | Rung 2's advantage over detach grows with the exposure spread | bm PSNR, pooled (four-arm noise) | +1.98 (+3.0×) | **grows** | grows (✓) |
| H3 | Sending the image loss into the exposures s_k changes quality | bm PSNR, pooled | +0.08 (+1.5×) | **no effect** | — |
| E5 | Applying F to luminance fixes bike's hue without a cost | hue error (°), bike, ±1 | −17.67 (−4.4×) | **fixes at a cost** | — |
| E5 adopt | E5's adoption rule: rung2idlum replaces rung2id as M6's base | SSIM, pooled | −0.0131 (−6.7×) | **not adopted** | — |
| H4 | Rung 3 (two zone curves, mixed per pixel) changes quality | bm PSNR, pooled | −3.45 (−45.1×) | **hurts** | — |
| H4b | With anchored targets, letting the two curves separate changes quality | bm PSNR, pooled | +0.35 (+3.8×) | **mixed** | — |
| H4c | M6's loss comes from its zone targets' brightness allocation | bm PSNR, pooled (four-arm noise) | +3.81 (+31.7×) | **explained** | explained (✓) |
| E8 R1 | rung2id's 10k gain over rung2 closes with a 50k budget | bm PSNR, pooled (four decision scenes) | −0.064 (−0.7×) | **closes** | closes (✓) |
| old H3 | A fixed RGB colour basis removes the hue flips and explains most of the detach gain | share of the bm detach gain, pooled | freezing the basis explains 10–42% (needs ≥ 75%); detaching the curve 90% | **not supported** | — |
<!-- final_tables:END scorecard -->

<details>
<summary><b>Every reading as effect ÷ noise</b> (forest plot)</summary>
<p align="center"><img src="Luminance-GS/results/final_tables/figures/F_score.png" width="85%" alt="Forest plot of every reading's effect in units of seed noise"></p>
</details>

## Method

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/method_dark.svg">
  <img alt="One training step for view k: Luminance-GS's per-view curve from two networks, against OneCurve-GS's shared curve F after a per-view exposure" src="docs/assets/method_light.svg" width="100%">
</picture>
</p>

- **The 3D side is untouched.** Both methods train the same 3D Gaussians with the authors' dual rasteriser. Each Gaussian has a bright colour and a dark colour; the dark render must match the photo ($\mathcal{L}_{low}$), and the bright render must match a **pseudo-target**, a brightened copy of the photo ($\mathcal{L}_{enh}$).
- **Only the curve that makes the pseudo-target differs.**
  - **Luminance-GS:** a global 255-value curve plus a per-view offset from a network that sees the photo and the camera pose. A second network sets a per-view shape prior, and a learned colour basis is applied around the curve.
  - **OneCurve-GS:** first undoes each view's exposure ($\times 2^{s_k}$), then applies one curve $F$ shared by every view. $F$ is monotone by construction, maps black to black, and is fitted to the photos' histogram-equalisation targets under one global gamma prior.
  - The pseudo-target is detached: the image loss cannot pull the curve towards the render.
- **Variants** in the tables:
  - `official`: the authors' code;
  - `detach`: the official curves with the pseudo-target detached, the strong baseline;
  - `rung2`: OneCurve-GS with F initialised at the histogram-equalisation curve;
  - `rung2id`: the same with F initialised at the identity, the best variant;
  - plus the ablations below.
- **Details:**
  - the design: [`M2_rung2_plan.md`](Luminance-GS/Implementation_guides/M2_rung2_plan.md);
  - the paper against the code: [`docs/repo_vs_paper.md`](docs/repo_vs_paper.md);
  - the curve and its losses: [`docs/curve_estimation.md`](docs/curve_estimation.md).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/curves_bike_dark.svg">
  <img alt="Bike, ±1-stop set: Luminance-GS's 36 per-view curves against OneCurve-GS's one curve F shifted by each view's exposure, coloured by the applied gain" src="docs/assets/curves_bike_light.svg" width="100%">
</picture>
</p>
<p align="center"><sub>
Bike on the varying-exposure set (each training photo darkened or brightened by a known gain u<sub>k</sub> of up to ±1 stop), seed 0: every view's curve at step 10k, coloured by its gain.
Luminance-GS's per-view curves rise with the gain, so about half of each view's exposure change passes into its pseudo-target.
OneCurve-GS's are one curve F (black) slid by s<sub>k</sub>, which lifts the darkened views more and removes the change (pooled over the five scenes, the leak is 0.01, against 0.51 for <code>detach</code>).
</sub></p>

## Results

Pooled over the five LOM scenes, mean ± sd over seeds 0–2.
- **Data:** LOM's low-light set, and LOM with known per-view exposure changes of ±1 and ±2 stops applied to the training photos. The test views and their ground truth are unchanged.
- **±2:** has no official runs.
- **More tables:** overexposure, per scene, without shrub, raw PSNR and SSIM are all in [`T1`](Luminance-GS/results/final_tables/tables.md).

<!-- final_tables:BEGIN headline -->
| Data | Model | bm PSNR ↑ | LPIPS ↓ | Curve params |
|---|---|---|---|---|
| LOM | official | 22.00 ± 0.32 | 0.2944 ± 0.0039 | 255,343–255,448 |
| LOM | detach | 23.25 ± 0.07 | 0.2704 ± 0.0116 | 255,343–255,448 |
| LOM | rung2 | 23.23 ± 0.07 | 0.2727 ± 0.0024 | 55–76 |
| LOM | rung2id | 23.67 ± 0.07 | 0.2634 ± 0.0017 | 55–76 |
| ±1 | official | 19.31 ± 0.33 | 0.3517 ± 0.0073 | 255,343–255,448 |
| ±1 | detach | 21.03 ± 0.72 | 0.3064 ± 0.0167 | 255,343–255,448 |
| ±1 | rung2 | 23.11 ± 0.11 | 0.2756 ± 0.0066 | 55–76 |
| ±1 | rung2id | 23.71 ± 0.14 | 0.2623 ± 0.0024 | 55–76 |
| ±2 | official | not run | not run | — |
| ±2 | detach | 18.52 ± 0.35 | 0.3755 ± 0.0234 | 255,343–255,448 |
| ±2 | rung2 | 22.59 ± 0.45 | 0.2868 ± 0.0101 | 55–76 |
| ±2 | rung2id | 23.28 ± 0.20 | 0.2642 ± 0.0070 | 55–76 |
<!-- final_tables:END headline -->

<p align="center">
<img src="Luminance-GS/results/final_tables/figures/F_params.png" width="49%" alt="Pooled bm PSNR against curve parameters, LOM and ±1">
<img src="Luminance-GS/results/vexp2/summary/figures/dose_response_pooled.png" width="49%" alt="Pooled bm PSNR against the exposure spread, and the advantage over detach">
</p>
<p align="center"><sub>
<b>Left:</b> quality against curve parameters. The Rung 2 models hold from LOM to ±1 with 55–76 parameters; official and <code>detach</code> drop.
<b>Right:</b> the dose response (E9). The advantage over <code>detach</code> grows with the exposure spread, I = +1.98 dB (3.0× noise), as predicted.
</sub></p>

<details>
<summary><b>The four main models side by side</b> (bike, novel path)</summary>
<p align="center"><img src="docs/assets/compare_bike.webp" width="80%" alt="Official, detach, rung2 and rung2id rendering bike on the same camera path"></p>
<p align="center"><sub>Official's front wheel turns red, a colour flip that the detached and Rung 2 models avoid. Seed 0; <a href="docs/assets/compare_bike.mp4">MP4</a>.</sub></p>
</details>

**Each result in depth:**

| Question | Answer | Report |
|---|---|---|
| What does the official curve learn? | Monotone curves whose cross-view variation is one brightness-following number | [Rung 0](Luminance-GS/Implementation_guides/Rung0_results.md) |
| Where does the "detach" gain come from? | From detaching the curve (90% of it), not from the colour basis | [Rung 0.5](Luminance-GS/Implementation_guides/Rung0.5_results.md) |
| How badly does varying exposure hurt the official code? | −2.69 dB pooled at ±1; its curves do not compensate | [M1](Luminance-GS/Implementation_guides/M1_vexp_results.md) |
| H1 and H2 | H1 not supported (bike), H2 supported | [Rung 2](Luminance-GS/Implementation_guides/Rung2_results.md) |
| H1b, H2b, H3, overexposure, the identity init | Supported, confirmed, no effect, a limitation, early stopping | [M5](Luminance-GS/Implementation_guides/M5_results.md) |
| Colour: luminance mode and a ½ blend | Fix bike's hue, each at a cost | [E5](Luminance-GS/Implementation_guides/E5_results.md), [E7](Luminance-GS/Implementation_guides/E7_results.md) |
| Local curves (Rung 3) and why they lose | They hurt; the zone targets explain it | [M6](Luminance-GS/Implementation_guides/M6_results.md), [M6b](Luminance-GS/Implementation_guides/M6b_results.md) |
| 50k steps; the ±2 dose response | The init gap closes; the advantage grows | [E8](Luminance-GS/Implementation_guides/E8_results.md), [E9](Luminance-GS/Implementation_guides/E9_results.md) |
| Where is the remaining error? Would a 2D enhancer make a better target? | In the target; +1.02 dB with Zero-DCE (exploratory) | [A3](Luminance-GS/Implementation_guides/A3_results.md), [E10](Luminance-GS/Implementation_guides/E10_results.md), [A4+](Luminance-GS/Implementation_guides/A4plus_results.md) |

## Explore it interactively

<p align="center"><img src="docs/assets/viewer_bike.webp" width="85%" alt="Screen capture of the interactive web viewer orbiting the bike scene"></p>
<p align="center"><sub>
The trainer's own web viewer (viser and nerfview) on bike <code>rung2id</code>: a screen capture played at 2×, with the control panel cropped out.
The viewer drops Gaussians under 3 px and streams JPEG (quality 40 while the camera moves), so it is a demo, not a figure.
The captured views span only 37° of arc; beyond them the reconstruction breaks up. <a href="docs/assets/viewer_bike.mp4">MP4</a>
</sub></p>

```bash
cd Luminance-GS/examples
python simple_trainer_ours.py --data_dir ../data/LOM_full/bike --exp_name low \
    --ckpt ../results/rung2/bike_rung2id_seed0/ckpts/ckpt_9999.pt \
    --result_dir ../results/smoke_viewer/bike_rung2id --no-disable-viewer
# then open http://localhost:8080 (left-drag orbits, right-drag pans, scroll zooms); Ctrl+C stops it
```

This needs the LOM data and the checkpoint: see [Quick start](#quick-start) for both.

## Quick start

> [!NOTE]
> Every experiment ran on one Windows 10 PC with an RTX 3080 Ti (12 GB), Python 3.9, PyTorch 1.13.1 with CUDA 11.7, and gsplat 1.0.0. The exact environment is in [`environment/`](environment/system.md): a conda export, a pip freeze, and the machine's toolchain and quirks. Linux should work with the same versions, but was not tested.

**1. Environment**

```bash
git clone <this repository>
cd <repository>
conda create -n onecurve python=3.9 -y
conda activate onecurve
conda install pytorch=1.13.1 torchvision=0.14.1 pytorch-cuda=11.7 -c pytorch -c nvidia -y
pip install git+https://github.com/nerfstudio-project/gsplat@v1.0.0   # compiles CUDA code: needs a CUDA 11.7 toolkit (and MSVC on Windows)
cd Luminance-GS/examples
pip install -r requirements.txt                                       # keeps numpy below 2.0
```

**2. Data**
- Download the LOM dataset from [Aleth-NeRF](https://github.com/cuiziteng/Aleth-NeRF) (the upstream code's [README](Luminance-GS/README.md) links it [here](https://drive.google.com/file/d/1orgKEGApjwCm6G8xaupwHKxMbT2s9IAG/view)), and unpack it so that each scene sits at `Luminance-GS/data/LOM_full/<scene>/`. The scenes are buu, chair, sofa, bike and shrub. Each holds `low/`, `high/`, `over_exp/` and the COLMAP model.
- The data is not part of this repository.
- The varying-exposure sets are built from LOM with known gains, and verified:

```bash
python build_vexp.py --verify                                   # ±1 stop -> data/LOM_vexp/
python build_vexp.py --u_max 2.0 --dst ../data/LOM_vexp2 --manifest_dir ../results/vexp2/dataset --ratio_tol 0.15 --verify   # ±2 stops
```

**3. Train** (from `Luminance-GS/examples/`; 10k steps, about 4–5 minutes for `rung2id` and 12–13 for official on an RTX 3080 Ti):

```bash
# OneCurve-GS, identity init (rung2id)
python simple_trainer_ours.py --data_dir ../data/LOM_full/bike --exp_name low --seed 0 \
    --result_dir ../results/my_runs/bike_rung2id_seed0 --curve_model rung2 --rung2_F_init identity
# the baselines: official = no extra flag; detach = --detach_pseudo_target; rung2 (cdf init) = --curve_model rung2
# overexposure: --exp_name over_exp; varying exposure: --data_dir ../data/LOM_vexp/<scene>
```

**4. Batches and scoring.** A resumable batch runner keeps a `runs.csv`, and a re-scorer evaluates every run against one shared reference depth:

```bash
python run_rung0.py --root ../results/my_runs --variants rung2id detach --scenes bike --seeds 0 1 2
python rescore_runs.py --root ../results/my_runs --ref_root ../results/rung0
```

The re-score needs the scene's reference run, `results/rung0/<scene>_baseline_seed0`, with its checkpoint (`download_pretrained.py --models official`; see 5).

**5. Pre-trained models.**
- **What:** the 20 seed-0 checkpoints of the four main models (official, `detach`, `rung2` and `rung2id`, five scenes each; 1.31 GB in all), attached to the [`v2.0` release](../../releases/tag/v2.0).
- **How:** [`download_pretrained.py`](Luminance-GS/examples/download_pretrained.py) uses only the standard library. It fetches the files, checks each one's size and sha256, and puts it in its run folder, next to the `cfg.json` and scores already in the repository.

```bash
python download_pretrained.py --list                          # what is available, and what is in place
python download_pretrained.py --scenes bike --models rung2id  # 47 MiB: enough for the viewer above
python download_pretrained.py --all                           # all 20
python render_3d.py --score ../results/rung2/bike_rung2id_seed0 --out ../results/pretrained_check
# re-renders the test views: PASS = within 0.001 dB of the run's recorded score
```

- **Then:** the viewer above and [`render_3d.py`](Luminance-GS/examples/render_3d.py) (renders, scores and fly-throughs) work without training.
- **Checked:** all 20 files, placed this way in a fresh clone, re-score to exactly their recorded values.
- **More:** the release notes ([`docs/release_notes_v2.0.md`](docs/release_notes_v2.0.md)) list each checkpoint's seed-0 scores, what a file holds, and how to place the files by hand.

## Reproduce every experiment

Every experiment's runs, GPU-hours and results document come from each root's `runs.csv`. Every row is assigned to exactly one experiment (generated by [`final_tables.py`](Luminance-GS/examples/final_tables.py)).

<!-- final_tables:BEGIN index -->
| ID | Question | Runs | GPU-h | Results |
|---|---|---|---|---|
| Rung 0 | Diagnostics of the official curve | 30 | 5.0 (+1 slept) | Rung0_results.md |
| Rung 0.5 | Colour basis × curve detach, a 2×2 | 30 | 6.1 | Rung0.5_results.md |
| M1 | Varying-exposure set: official and detach (the H2 bar) | 30 | 5.3 | M1_vexp_results.md |
| M2 | Exposure-aware dark branch (detachexp) | 15 | 2.1 | Rung2_results.md |
| M3 | Rung 2: H1 on LOM, H2 on the varying set | 45 | 3.5 | Rung2_results.md |
| M3 5.3 | Head start: F initialised at the identity (rung2id), LOM | 15 | 1.1 | Rung2_results.md |
| M5 | H1b, H2b, H3, no prior, overexposure (E1–E4, E6) | 165 | 15.6 (+1 slept) | M5_results.md |
| E5 | Colour-preserving luminance variant (rung2idlum) | 45 | 3.3 | E5_results.md |
| M6 | Rung 3: two zone curves (H4) | 45 | 3.8 | M6_results.md |
| M6b | Rung 3b: anchored zone targets and a tied control (H4b, H4c) | 75 | 6.2 | M6b_results.md |
| E7 | Fixed colour half-blend (rung2idmix) | 30 | 2.2 | E7_results.md |
| E8 | 50k-step budget | 45 | 19.1 | E8_results.md |
| E9 | H2 dose-response at ±2 stops | 45 | 4.1 | E9_results.md |
| E10 | 2D-enhancer targets trained into 3DGS (future work) | 60 | 4.2 | E10_results.md |
| A1 | Long curve replay (identity against cdf init) | CPU | — | M5_results.md |
| A2 | Rung 3 long replay (10k against 50k) | CPU | — | M6_results.md |
| A3 | Oracle error budget | CPU | — | results/oracle/summary/tables.md |
| A4 | 2D-enhancer targets through the shared curve | CPU | — | results/enhfit/summary/tables.md |
| A4+ | LOM's other enhancers through A4 (step 1) | CPU | — | results/enhfit/summary_more/tables.md |
| **all** | | **675** | **94.7** as logged | |
<!-- final_tables:END index -->

**How to re-run:**
- **Batch commands:** the exact command of every batch is in [`run_rung0.py`](Luminance-GS/examples/run_rung0.py)'s docstring, and each one's decision rules are in its plan in [`Implementation_guides/`](Luminance-GS/Implementation_guides/README.md).
- **Use a new `--root`.** The repository's own roots already list every run as done, so the resumable runner would skip them.
- **Analysis:** [`rung2_ablation.py`](Luminance-GS/examples/rung2_ablation.py) has one mode per experiment, and [`rung2_analyze.py`](Luminance-GS/examples/rung2_analyze.py) covers M3. They refuse to overwrite a finished summary, so give `--out` a new folder.
- **Final tables:** `python final_tables.py --out ../results/final_tables_check` rebuilds them all from the runs and checks them against every summary. A fresh clone reproduces them byte for byte.

> [!IMPORTANT]
> The results were produced by the code at tag [`v2.0`](../../tree/v2.0), frozen on 2026-12-07. Since then, `main` has added only:
> - documentation, and the final tables and figures;
> - two stdlib utilities that train nothing: [`download_pretrained.py`](Luminance-GS/examples/download_pretrained.py) and [`backup_untracked.py`](Luminance-GS/examples/backup_untracked.py), the author's backup;
> - [`paths.py`](Luminance-GS/examples/paths.py), which lets the analysis read the runs' recorded Windows paths in any clone. It leaves behaviour on the original PC unchanged (checked on all 4,189 recorded paths).

## Repository map

```text
README.md, LICENSE, NOTICE, CITATION.cff
docs/                     research log (RESEARCH_LOG.md), protocol, paper-vs-code audit, AI workflow, report outline, media
environment/              the exact conda/pip environment and machine
report/references.bib     the report's references
Luminance-GS/             the official Luminance-GS code base (gsplat 1.0.0 + the authors' dual rasteriser), extended:
  examples/
    simple_trainer_ours.py    the trainer: every new option is a flag whose default reproduces the official code
    rung2.py, rung3.py        OneCurve-GS's curve (F, exposures, prior) and the zone-curve variant
    diagnostics.py            curve, pseudo-target, consistency and colour measurements; re-scoring
    run_rung0.py, rescore_runs.py, build_vexp.py         batches, re-scoring, the varying-exposure sets
    rung2_analyze.py, rung2_ablation.py, final_tables.py analysis, with built-in checks and self-tests
    render_3d.py, final_figures.py, readme_media.py      renders, figures, README media
    download_pretrained.py    the v2.0 release's checkpoints, checked and put in their run folders
    protected.py, paths.py    finished outputs that no script may overwrite; recorded paths in any clone
  Implementation_guides/  every plan (pre-registered readings) and results document; start at its README
  results/                every run's config, scores and diagnostics, and every summary (see its README)
  gsplat/                 gsplat 1.0.0 and rendering_double.py (unchanged)
```

## Research practice

- **Pre-registration.** Every confirmatory reading's decision rule, and every logged prediction, was written into the research log, and committed, before its code or runs existed. Verdicts are reported as the rules give them, including H1's "not supported".
- **Noise-aware comparisons.**
  - The official code hard-codes one seed, so a `--seed` flag was added.
  - Every comparison uses seeds 0–2, paired by seed, with effects in units of seed noise.
  - Raw and brightness-matched PSNR are reported side by side.
  - Shrub is shown but never decides.
- **The baseline stays reproducible.** Every new behaviour sits behind a flag whose default reproduces the official code. The default path was regression-checked whenever the code changed, and every batch was smoke-tested first (about 300 steps).
- **Checked numbers.**
  - The analysis scripts stop when a run has the wrong data, flags, seed or step count.
  - Their `--selftest` modes must give zero effects.
  - [`final_tables.py`](Luminance-GS/examples/final_tables.py) recomputes 2,404 reported effects from the per-run files and matches every summary exactly.
- **Finished outputs are protected.** [`protected.py`](Luminance-GS/examples/protected.py) lists every finished summary, and the scripts refuse to write there. New analyses go to new folders.
- **An append-only log.** [`docs/RESEARCH_LOG.md`](docs/RESEARCH_LOG.md) has 100+ dated entries. Mistakes are fixed by new correcting entries, never by edits.

## How this project used AI

**Who did what:**
- **The AI tools:**
  - Claude Code (Anthropic) audited the upstream code against the paper and found 14 differences ([`docs/repo_vs_paper.md`](docs/repo_vs_paper.md)).
  - It implemented each change behind a flag, wrote the analysis scripts and their checks, and drafted plans, log entries and documents from the run outputs.
  - Claude (the chat app) helped draft milestone plans and made the logo. An early idea, a compact monotone curve, came from a conversation with ChatGPT.
- **The author** set the direction and the hypotheses, approved every plan and pre-registration, launched every batch, made every commit, and interpreted the results.

**Guardrails:**
- the rules in [`CLAUDE.md`](CLAUDE.md): never commit, ask before long jobs, keep the baseline reproducible, log everything, protect finished results;
- pre-registration before code;
- scripts that refuse protected folders;
- self-tests and cross-checks.

**What went wrong and was caught** (pre-registration errors and correcting entries) is in [`docs/ai_assisted_workflow.md`](docs/ai_assisted_workflow.md), with the full account.

## Limitations

- **Scenes:** LOM's scenes are small and forward-facing (37–59° of captured arc), and there are five of them.
- **Seeds:** three seeds make 2× noise a coarse bar. Bike's bar is very tight: its seed noise in H1 is 0.04 dB.
- **Exposure variation:** synthetic. Known gains were applied to 8-bit photos and re-saved as JPEG, from one draw.
- **Overexposure is not solved.** Rung 2 fails the H1 rule there (3 of 12 checks), and `detach` itself trails the official code.
- **Bike's hue:** the default per-channel model keeps bike's hue error (33.6°). The colour variants fix it only at a cost.
- **Nondeterminism:** GPU nondeterminism moves single runs by up to about 1 dB.
- **Training budget:** every confirmatory run uses the paper's 10k steps. At 50k, the two initialisations converge.

## Citation

GitHub's "Cite this repository" button uses [`CITATION.cff`](CITATION.cff). Please also cite the work this builds on:

```bibtex
@misc{kowal2026onecurvegs,
  title  = {OneCurve-GS: One Shared Tone Curve and a Per-View Exposure for Low-Light 3D Gaussian Splatting},
  author = {Kowal, Bart},
  year   = {2026},
  note   = {ECE 701 research project, McMaster University}
}
@inproceedings{cui_luminance_gs,
  title     = {Luminance-GS: Adapting 3D Gaussian Splatting to Challenging Lighting Conditions with View-Adaptive Curve Adjustment},
  author    = {Cui, Ziteng and Chu, Xuangeng and Harada, Tatsuya},
  booktitle = {CVPR},
  year      = {2025}
}
@inproceedings{cui_aleth_nerf,
  title     = {Aleth-NeRF: Illumination Adaptive NeRF with Concealing Field Assumption},
  author    = {Cui, Ziteng and Gu, Lin and Sun, Xiao and Ma, Xianzheng and Qiao, Yu and Harada, Tatsuya},
  booktitle = {Proceedings of the AAAI Conference on Artificial Intelligence},
  year      = {2024}
}
```

## Acknowledgements and licence

- **Supervision:** Prof. Chen, with Wei as PhD mentor, at McMaster University (ECE 701).
- **Upstream:** this work builds directly on the official [Luminance-GS](https://github.com/cuiziteng/Luminance-GS) code by Ziteng Cui, Xuangeng Chu and Tatsuya Harada, whose original README is kept in [`docs/upstream_README.md`](docs/upstream_README.md). It also builds on [gsplat](https://github.com/nerfstudio-project/gsplat), and uses the LOM dataset from [Aleth-NeRF](https://github.com/cuiziteng/Aleth-NeRF).
- **Licence:** Apache License 2.0, as upstream ([`LICENSE`](LICENSE)). [`NOTICE`](NOTICE) lists the upstream files that this project modified.
- **The dataset** is not redistributed here.
