# Pre-freeze plan: the final model's colour (E7), a 50k-step run (E8), an H2 dose-response (E9), and novel-view videos and figures (V1)

Written on the evening of Tue 1 Dec 2026 in the project thread, for Claude Code on Bart's PC. Bart asked for the coordinator's ideas 2, 3 and 4 after M6 and A2. **Revised on Thu 3 Dec by Claude Code at step 0.** It was checked against the code and the local files (log entry "E7/E8/V1/E9 step 0"), and section 1.5 lists what changed. M6b (Rung 3b) finished on 2 Dec, so this plan no longer shares the GPU. It follows `M6_results.md` (with the A2 addendum), `M6b_results.md` and A3 (`results/oracle/summary/`).

**Status: done 2026-12-06, V1d included; the plan is closed.** Step 1 (2026-12-03): decisions taken and readings pre-registered (log, "E7/E8/E9/V1 step 1"; commit `1c95b00`). Sections 3.4, 4.4 and 5.4 hold the pre-registered readings (rule 4). The results are in `E8_results.md`, `E9_results.md`, `E7_results.md` and `V1_figures.md`; the sections below are the plan as pre-registered and are not updated with results.
- **Decided:**
  - D1: freeze on Mon 7 Dec;
  - D2: E7, the fixed 50/50 blend (Bart, 2026-12-01, evening);
  - D8: add E9 at ±2 stops, and D4's shrub tier, run last (Bart, 2026-12-03);
  - D3–D7 as recommended in section 9, and the readings of sections 2, 3.4, 4.4 and 5.4 as written (Bart, 2026-12-03).

**Labels:** every number is *measured* unless marked *inferred*. Sources are named. Every run time is *inferred* from measured per-step times or minutes (section 1.4).

**Where it goes:** this file. Bart commits it with the step-1 log entry, so the pre-registration has a git timestamp.

---

## 0. At a glance

| | V1: videos and figures | E8: the 50k-step run | E9: an H2 dose-response | E7: a fixed colour half-blend |
|---|---|---|---|---|
| **Question** | What does the 3D reconstruction look like, and how do the models differ on views no photo was taken from? | Do the 10k comparisons hold when every arm trains 5× longer? Does the identity init's advantage vanish, as A1's curve-only replay predicts? | Does Rung 2's advantage over `detach` grow when the exposure spread across views doubles (±1 → ±2 stops)? | Does a fixed 50/50 mix of per-channel and luminance application keep part of E5's colour gain without E5's cost? |
| **New training** | None | 36 runs (3 arms × 4 decision scenes × seeds 0–2), about 15.5 h; then shrub (9 runs, about 6 h) | 45 runs (`detach`, `rung2`, `rung2id` × 5 scenes × seeds 0–2) on a new ±2-stop set, about 4.3 h | 30 runs (LOM and the varying set, seeds 0–2), about 2.1 h |
| **GPU** | Minutes (V1c). V1a is CPU only | One night and a morning; shrub on the next night | One evening | One afternoon |
| **Decides** | Nothing (presentation) | C0 and C1 (checks), R1 (primary), R1b and R2 (exploratory) | The dose-response (primary), H2's replication, the mechanism | The verdict, bike's hue, a mechanism check |
| **Priority in this plan** | 1 | 2 | 3 | 4 |
| **Defaults** | None change | None change | None change; no model code | None change in code; the report's colour variant changes only on "improves" |

---

## 1. Where we stand

### 1.1 Idea 2 has already been run: it is E5

- "Run `rung2id` + luminance on LOM, varying and `over_exp`, seeds 0–2, against `rung2id`" is exactly E5: `rung2idlum`, 45 runs, all ok (2026-11-25, `E5_results.md`). Running it again would repeat E5.
- **E5's pre-registered verdict was "fixes at a cost", and by its adoption rule it was not adopted:**
  - bike gains +2.50 dB bm PSNR on LOM (+38.6×) and its hue error falls 33.6° → 9.6°;
  - but buu loses −2.24 dB on LOM (−9.4×) and −1.64 dB on the varying set, and sofa loses −1.91 dB on the varying set;
  - pooled bm PSNR does not move (+0.12 dB LOM, −0.03 dB varying), pooled SSIM is worse on both sets (−6.7×, −9.8×), and overexposure loses 1.56 dB pooled (−19.2×).
- So making `rung2idlum` the final model now would override a pre-registered rule after seeing its results, for a pooled bm PSNR gain of zero. It is not recommended (D2).
- **What E5 left open** (its section 6): "Per-channel application desaturates; luminance inherits the camera's low-light saturation. A blend between the two, or a learned chroma gain, was not tested."
  - Validation saturation ratio on LOM (prediction / GT; 1 is right): per channel buu 0.87, chair 0.47, sofa 0.86, bike 0.52; luminance 1.26, 0.76, 1.34, 0.88.
  - Luminance helps the two scenes that per-channel application leaves too pale (chair, bike) and overshoots the two that were already close (buu, sofa).
  - A fixed 50/50 blend sits between the two modes in every scene (*inferred*). In buu and sofa that is closer to 1 than either mode (roughly 1.06 and 1.10); in chair and bike it is between them (roughly 0.61 and 0.70).
- **A3 (2 Dec, after D2) adds an oracle view of the colour class** (`results/oracle/summary/`):
  - With least-squares-perfect curves, luminance mode beats per-channel application in chair (+0.74 dB) and bike (+0.49 dB), but loses 5.85 dB in buu and 3.36 dB in sofa (colour ratios and clipping).
  - Luminance mode also clips 8.3% of buu's channel values on LOM (`summary_e5`, clipped share 0.0826).
  - So the blend carries about half of that class cost in buu and sofa (*inferred*), and "mixed" is the likely verdict. E7 therefore gets a CPU preview before its batch (4.3).
- That is E7 (section 4). It is the only part of this plan that could change which colour variant the report shows.

### 1.2 Is it really 3D? Yes, and every run already has a fly-through video

- Each LOM scene is 25–48 photos of one object, taken from different camera positions: buu 22 training / 3 test views, chair 43/5, sofa 29/4, bike 36/4, shrub 30/5 (`M6_rung3_plan.md` 1.4; the parser agrees, step 0).
  - COLMAP gives each photo's camera pose.
  - The 3DGS then fits a cloud of 3D Gaussians: `rung2id` at 10k has 38k (sofa), 51k (chair), 86k (buu), 207k (bike) and 888k (shrub) of them (`stats/train_step9999.json`, mean of seeds 0–2).
- **The captures are forward-facing arcs, not orbits.** The cameras span 37° (bike) to 59° (shrub) of azimuth around the scene centre: buu 44°, chair 50°, sofa 42° (step 0).
- **Every validation number in the project is already a novel view:** the test photos' camera positions are never trained on.
- **The trainer writes a fly-through video in every run.** `Runner.render_traj` runs at every eval step; `videos/` is git-ignored, so the files are only on Bart's PC. Try `results/rung2/bike_rung2id_seed0/videos/traj_9999.mp4`.
  - It shows the enhanced render along a spline through `parser.camtoworlds[10:60]`, 10 frames per pair, at 50 fps. That is 140 frames for buu (2.8 s) up to 370 for chair (7.4 s), with the same count for every model of a scene (step 0).
  - **The path zigzags (step 0).** The parser orders the cameras training views first, then test views, and `transforms_train.json` lists them in string order (buu: 10, 11, 12, 14, …, 2, 20, …). So the path wanders through the capture and ends by jumping to the test cameras (buu: 1, 13, 19). Consecutive cameras on it are up to 1.6–5.9 scene units apart.
- V1 (section 2) renders new videos on a smooth path: side-by-side comparisons, and a "dark | enhanced | depth" video that shows the geometry. It also makes test-view figures with the ground truth.

### 1.3 What A1 and A2 leave open

- **A1 (M5):** the identity-init gain is early stopping of F. In a curve-only replay, `rung2id`'s F is 0.031–0.051 from the `cdf` F at 10k and 0.000–0.002 at 50k (`results/rung2/replay_long/tables.md`).
- **A2 (M6):** Rung 3 is early-stopped too, and its contrast loss stays at 50k.
- **Neither trained the 3DGS.** Two report-level questions remain:
  1. H1b (`rung2id`, 12 of 12 against `detach`) rests on a curve the training objective has not reached. With 5× the steps, does its validation advantage over `cdf` disappear, as the replay predicts? At 10k it is +0.540 dB pooled without shrub (+6.2×, noise 0.087; `results/rung2/summary_headstart_seeds012/`).
  2. Do the H1 comparisons against `detach` depend on the budget? At 10k, `rung2` meets 11 of 12 checks (bike bm PSNR −0.155 dB, −3.8×; `Rung2_results.md`) and `rung2id` 12 of 12.
- E8 (section 3) answers both.
- **Rung 3 is not run at 50k:** A2 already showed its contrast loss persists, and M6 showed that validation follows the pseudo-targets.

### 1.4 GPU budget

Per-step times are *measured* from each run's `stats/train_step4999.json` and `train_step9999.json` (the `ellipse_time` difference over steps 5k–10k, mean of seeds 0–2; step 0 recomputed the `rung2/` and `rung0/` rows). Densification stops at 8k, so the Gaussian count is final from there on. A 50k run is estimated as its measured 10k minutes plus 40k steps at that rate (*inferred*, roughly ±20%).

| Arm (root) | buu | chair | sofa | bike | shrub | 4 decision scenes, one seed |
|---|---|---|---|---|---|---|
| `rung2id` (`rung2/`), ms per step | 23.5 | 21.4 | 21.1 | 28.9 | 44.8 | |
| → one 50k run, min | 19 | 18 | 17 | 24 | 36 | 78 |
| `rung2` (`rung2/`), ms per step | 23.6 | 21.8 | 22.4 | 29.5 | 45.1 | |
| → one 50k run, min | 19 | 18 | 18 | 24 | 36 | 80 |
| `detach` (`rung0/`; `h1b/`), ms per step | 43.9; 38.9 | 43.1; 37.4 | 42.8; 37.1 | 49.2; 44.0 | 58.7; 57.2 | |
| → one 50k run, min | 32–36 | 31–36 | 31–36 | 36–41 | 48 | 130–148 |

- **E8:**
  - tiers 1 and 2 (`rung2id` and `rung2`, then `detach`): about 15.5 h;
  - tier 3 (shrub, all three arms): about 6 h.
- **E9:** 45 runs at the varying set's measured 10k minutes (median per scene: `detach` 7.4–9.5, `rung2` 3.8–7.0, `rung2id` 3.6–6.2), about 4.3 h. The ±2 set may grow a different number of Gaussians.
- **E7:** 30 runs at `rung2idlum`'s measured 10k minutes (3.5–6.0 min, median per scene), about 2.1 h.
- **V1c:** minutes (a checkpoint load plus a few hundred frames per run; no Runner build).
- That is about 28 h of GPU from Thu night to Sat morning. Nothing else needs the GPU.

### 1.5 What step 0 changed (2026-12-03; details in the log, "E7/E8/V1/E9 step 0")

- **V1a's built-in check** compared each PNG's PSNR with `val_step9999.json`, within 0.05 dB.
  - `eval()` truncates the PNGs (`astype(uint8)`), which moves PSNR by +0.04 to +0.22 dB, so 19 of the 20 runs checked would fail.
  - The check now compares with `rescore/val_metrics.csv` column `psnr_png` (2.1).
- **The fly-through path zigzags** (1.2), and file-name order is no smoother (jumps of 2.6–6.4 scene units).
  - V1c's main path, P1, orders the cameras by azimuth (largest step 0.74–1.91 units) (2.3).
  - V1b becomes a fallback (2.2).
- **P2's full orbit** would mostly show space no camera saw (the captures span 37–59°). P2 is now an arc 15° beyond the captured range on each side (2.3).
- **V1c is a standalone script**, `render_3d.py`, not a trainer mode. Rendering needs only the checkpoint's splats, so the trainer stays untouched (2.3).
- **E8** (3.2–3.4):
  - the extra evals also save checkpoints, for R1b, a new exploratory reading;
  - C0, an exact step-1 check, is added, and C1's limits are stated;
  - R1 gains an "inconclusive" outcome;
  - the view-order shift is measured, not inferred;
  - the shrub tier is in (D4, Bart).
- **E7:** a CPU preview of its exact pseudo-targets, logged before the batch, with a gate (4.3–4.4).
- **E9** is new (section 5, Bart).
- **Schedule:** Rung 3b is done, so the rules for sharing the GPU with it are gone (section 6).
- **Confirmed, no change needed:**
  - every number in sections 1.1, 1.3 and 1.4, A1's gaps for C1, and Δ10;
  - the trainer's schedules, and the runner's step handling at 50k;
  - the copy for E8;
  - the V1 inputs on disk, imageio-ffmpeg, and the viewer switch.

---

## 2. V1: novel-view videos and figures

No training, no readings, nothing decided. **Fixed now, before any rendering, so nothing is cherry-picked (D6):**
- **Models, main figure:** official (`baseline`, `results/rung0/`), `detach` (`results/rung0/`), `rung2` (`cdf`, `results/rung2/`) and `rung2id` (`results/rung2/`).
- **Models, appendix:** `rung2idlum` (`results/rung2/`), `rung3` (`results/rung3/`), `rung3b` (`results/rung3b/`), and `rung2idmix` if E7 runs.
- **Seed 0** for every model.
- **The first test view** of each scene (`val_0000`) in the main figure; every other test view in an appendix grid.
- **The paths:** P1 and P2 as defined in 2.3, computed from the cameras only. No image is looked at.
- **Outputs:** `results/final_figures/` (new; added to rule 6 once finished).
  - PNG figures are committed.
  - Videos go to `results/final_figures/videos/`, which the existing `results/**/videos/` rule keeps out of git.
  - Nothing is written into a run folder.

### 2.1 V1a: test-view stills with the ground truth (CPU, from existing renders)

- **Sources:**
  - each run's `renders/val_{i:04d}_enh.png`: the trainer's final eval at 10k (eval overwrites the 5k and 7k files);
  - the test view's `high/` image (the GT), read through the trainer's loader (`Dataset(parser, "val")`), so undistorted and cropped to 374 × 499;
  - its `low/` photo (the input, for display only), read from `parser.image_paths` and undistorted as `diagnostics.load_train_gt` does.
- **Main figure per scene:** input | official | `detach` | `rung2` | `rung2id` | GT.
  - Row 1: the renders as they are.
  - Row 2: brightness-matched (each render scaled by mean(GT) / mean(render) and clipped, the bm PSNR definition), so colour and detail compare at equal brightness.
  - Each panel is labelled with that view's raw and bm PSNR from `rescore/val_metrics.csv` (`psnr`, `psnr_gtmean`), the float values the tables use.
- **Appendix:** the same layout with every model, for every test view.
- **Built-in check (changed at step 0):** for every view used, the PSNR recomputed from the PNG against the loaded GT equals the re-score's `psnr_png` within 0.01 dB. `psnr_png` uses the same 8-bit truncation, in float64 (`diagnostics.to_png_levels`). A larger gap means the GT was loaded differently; fix that before making any figure.
  - The check is not against `val_step9999.json`: the truncation alone moves PSNR by +0.04 to +0.22 dB there.
- **Report figure:** bike and buu (E5's hue scene and its cost scene); the other scenes in the appendix.

### 2.2 V1b: comparison videos from the existing fly-throughs (CPU; fallback only)

- Only if V1c fails: read each model's `videos/traj_9999.mp4` (seed 0), stack the frames in a labelled grid, and re-encode at 25 fps with imageio's ffmpeg writer (imageio-ffmpeg 0.6.0 is installed).
- **Check:** every model of a scene has the same frame count (step 0: buu 140, chair 370, sofa 220, bike 290, shrub 240).
- **Limits, stated in the caption:**
  - the zigzag path (1.2);
  - enhanced render only, from a lossy source video;
  - no GT exists on a novel path, so the GT comparison lives in V1a.

### 2.3 V1c: "is it really 3D?": dark render, enhanced render and depth (`render_3d.py`, GPU, minutes)

- **A standalone script, not a trainer mode (changed at step 0).** Rendering needs only the checkpoint's splats; the curve is not used.
  - `render_3d.py` imports `rendering_double.rasterization_dual` (from `../gsplat`, as the trainer does) and `datasets.colmap.Parser` and `Dataset`. It cannot import the trainer, which parses the CLI at import.
  - It rebuilds the parser from the run's `cfg.json` (`data_dir`, `exp_name`, `data_factor`, `test_every`, `normalize=True`) and loads `ckpts/ckpt_<step>.pt`.
  - **It renders exactly as `Runner.rasterize_splats` and `eval()` do:**
    - `colors = cat(sh0, shN)` and `colors_low = colors · adjust_k + adjust_b`;
    - `packed=False` (the function's own default is `True`), `sh_degree=3`, near 0.01, far 1e10, classic mode, `render_mode="RGB+ED"`.
  - **Where it writes:** only under `results/final_figures/`. `--out` is refused in `protected.py` folders and anywhere inside a run folder.
  - **`--score`:** renders a run's validation views from any of its checkpoints and computes raw and bm PSNR, SSIM and LPIPS as `Diagnostics._score_val` does. E8 uses it for the 10k and 25k checkpoints (R1b and R3).
  - **Why not the trainer's existing `--ckpt` mode:** it calls `eval` and `render_traj`, which write `stats/val_step*.json`, `renders/` and `videos/` into `--result_dir`. Pointed at a finished run, it would overwrite that run's validation files. It also renders only the enhanced image.
- **Paths** (rules fixed now):
  - **P1, through the captured views:**
    - all cameras, training and test, ordered by azimuth around the scene centre (the median of the sparse points);
    - "up" is the mean camera up vector, and the arc starts at the largest azimuth gap;
    - then `generate_interpolated_path`, with frames per pair set for about 10 s at 30 fps.
    - Step 0: the largest step between consecutive cameras in this order is 0.74–1.91 scene units (0.36–0.63 of the scene scale), against 2.6–6.4 in file-name order.
  - **P2, beyond the captured views:** an arc at the cameras' median radius and height that extends the captured azimuth range by 15° on each side (240 frames), looking at `traj.focus_point_fn` of the cameras.
    - It shows where the reconstruction holds and where it breaks (holes, floaters), and is labelled as such.
    - It is not a full orbit, because the captures span only 37–59°.
- **Panels:**
  - the dark-branch render, with one labelled display gain per scene (mean of the enhanced frames / mean of the dark frames over the path);
  - the enhanced render;
  - the expected depth: turbo colour map, one range per scene (the 2nd to 98th percentile over the path, so it does not flicker), and pixels with alpha below 0.5 in black.
- **Which runs:**
  - the four main models in all five scenes on P1;
  - `rung2id` on P2 in all five scenes;
  - the appendix models on P1 for bike and buu.
- **Also, on the CPU:** a 3D scatter per scene of the Gaussian centres (opacity above 0.5, subsampled, coloured by their enhanced base colour from the SH DC term), with the training and test cameras drawn as frusta. One static figure that shows the scene is 3D.
- **Tests:**
  1. rendering each run's first test camera reproduces its `renders/val_0000_enh.png` within 1 level per pixel, after the same truncation;
  2. `--score` on the 10k checkpoint reproduces `rescore/val_summary.json`'s `psnr` and `psnr_gtmean` within 1e-3 dB;
  3. the source runs are unchanged: sha256 of every file under their `stats/`, `rescore/` and `diagnostics/`, before and after.
  - No trainer regression smoke is needed, because the trainer is not changed.
- **GPU:** a few hundred frames per run, about 1–2 GB of memory (*inferred*). A render may overlap a batch; that batch's minutes then rise by seconds, which matters little because minutes are only reported.

### 2.4 V1d: an interactive look (optional, untested in this project, about 10 min)

The trainer has a built-in viewer (viser and nerfview, port 8080) that keeps serving after `--ckpt`. Pointed at a git-ignored scratch folder, it shows a finished run in the browser:

```
python simple_trainer_ours.py --data_dir ../data/LOM_full/bike --exp_name low --ckpt ../results/rung2/bike_rung2id_seed0/ckpts/ckpt_9999.pt --result_dir ../results/smoke_viewer/bike_rung2id --no-disable-viewer
```

Then open http://localhost:8080.
- The switch is `--no-disable-viewer` (tyro 0.9.1; step 0).
- `--ckpt` first runs `eval` and `render_traj` into `--result_dir`. `results/smoke_viewer/` is git-ignored by the `results/**/smoke*/` rule. Never point `--result_dir` at a run.
- Not while a batch runs (GPU memory and timing). If it fails, skip it: V1c covers the report.

### 2.5 Code

| File | Change |
|---|---|
| `final_figures.py` (new, CPU) | V1a stills and their PSNR check; V1b (fallback); `--scenes`, `--out` (refuses folders in `protected.py`) |
| `render_3d.py` (new) | V1c: P1, P2, the three panels, mp4 files and the Gaussian scatter; `--score` for E8's intermediate checkpoints |
| `simple_trainer_ours.py`, `diagnostics.py`, `rescore_runs.py` | none |
| `protected.py`, CLAUDE.md rule 6, `.claude/settings.json` | `results/final_figures/`, once finished |

---

## 3. E8: the 50k-step run

### 3.1 Question and prediction

**Question:** "With 5× the training steps for every arm, do the 10k comparisons between `rung2id`, `rung2` and `detach` hold?"

- **What A1 predicts on the curve side** (*measured* in the replay): by 50k, `rung2id`'s F and `rung2`'s F are within 0.002 of each other. In the detached default the curves are trained by the curve loss on the photos alone, so a full training run should reproduce this. C1 checks it.
- **How fast, in a 50k run** (*measured*, A1's 50k replay, `gap_by_step.csv`, decision scenes; step 0 confirmed every value):
  - because the learning rate decays over 50k instead of 10k, the two F converge early;
  - the gap is 0.078–0.177 at step 1k, 0.007–0.017 at 8k (when densification stops), 0.004–0.007 at 10k and 0.0004–0.0017 at 50k;
  - at the end of a 10k run it is 0.031–0.051.
- **What that means for validation** (*inferred*):
  - if the final 3DGS follows its last pseudo-targets, the +0.54 dB init effect **closes**;
  - if the Gaussians grown in the first few thousand steps, while the two F still differ clearly, keep an imprint, it **shrinks** or **persists**.
  - R1 measures which. R1b looks at the same question at step 10k inside the 50k runs.
- **No direction is predicted for `detach`, or for 50k − 10k.** The longer 3DGS optimisation should help every arm, while `rung2id`'s F moves toward the `cdf` F, which scored 0.54 dB lower at 10k.

### 3.2 Design

- **Flags: `--max_steps 50000` only (D3).**
  - The learning-rate schedules that exist (the 3DGS means, and the curves) decay to 1% over the run. This is exactly what A1 and A2 replayed. The other 3DGS learning rates are constant, at 10k and at 50k (step 0).
  - The 3DGS growth is unchanged: densification stops at 8k (`refine_stop_iter`), opacity resets at 3k and 6k, SH degree 3 from 3k.
  - The curve-loss weight switches at step 3000, as in every run (`rung2.curve_weight`).
  - Not chosen: `--steps_scaler 5`, which also stretches densification to 40k. That changes how the 3DGS grows, so a difference could not be put on the budget alone.
- **What the runner adds** (step 0, `run_rung0.py`): a run that is not 10k gets `--eval_steps <max> --save_steps <max> --diag_steps 1 <max/2> <max>`. So a 50k run evaluates only at 50k unless asked. The 10k partners also evaluated at 5k and 7k.
- **Arms:** `rung2id`, `rung2` (`cdf`) and `detach`, LOM low light, seeds 0–2.
- **Scenes:** the four decision scenes (D4) in tiers 1 and 2, then **shrub in tier 3** (Bart, 2026-12-03).
  - **Pooled** means the four-scene mean in every reading. It is compared with the 10k "pooled without shrub" values.
  - The five-scene pool is reported once tier 3 is in. Shrub never decides.
- **Root:** `results/long50k/` (new). Run names as usual (`bike_rung2id_seed0`). The 10k partners stay where they are: `rung2id` and `rung2` in `results/rung2/`, `detach` in `results/rung0/`.
- **Inside each run:**
  - raw validation, curve snapshots **and a checkpoint** at 10k, 25k and 50k, from `--extra_eval_steps 10000 25000`. That is about 3 GB more in all (*inferred* from the 10k checkpoints' 20–60 MB). It cannot be added after the runs;
  - a curve snapshot at step 1 too, for C0;
  - the re-score scores the 50k checkpoint, so the re-score's extras (hue, saturation, pseudo-targets, consistency) exist at 50k;
  - `render_3d.py --score` gives raw and bm PSNR at 10k and 25k (R1b, R3).
  - The 10k eval inside a 50k run is not a 10k run: its learning rates are still at 40% of their start (0.01^0.2).
  - **The extra evals shift the later view order** (*measured* at step 0). In torch 1.13.1, `_BaseDataLoaderIter.__init__` draws its base seed from the global RNG, and `eval()` builds a DataLoader. All three arms get the same evals. The view order moves F by about 1e-4: A1's trainer gaps agree across seeds to 4 decimals. That is well inside C1's tolerance.
- **Code isolation (D5):** the batch runs from a frozen copy, `Luminance-GS/examples_e8/` (git-ignored), made at the E8 commit.
  - Step 0 checked the paths. The runner resolves the data and result paths to absolute ones, and the trainer finds `gsplat/` at `../gsplat` relative to its own folder, so the copy runs unchanged. The smoke runs from the copy.
  - E7's code and the V1 scripts can then change `examples/` while E8 runs.
  - The log records the sha256 of every `.py` in the copy. The 50k re-scores and tier 3 also run from the copy, and the hashes are checked again before tier 3.
- **Pausing:** the runner gains a stop file. If `<root>/STOP` exists, it exits before starting the next run. Resuming is the same command (the runner is resumable). It is optional now that nothing else needs the GPU.

### 3.3 Code and tests (about half a day, *inferred*)

| File | Change |
|---|---|
| `run_rung0.py` | `--extra_eval_steps` (default none, so nothing changes): added to `--eval_steps`, `--save_steps` and `--diag_steps` of runs that are not 10k. The `STOP` file check before each run |
| `rung2_ablation.py` | `--mode long50k` → `results/long50k/summary/`: C0, C1, R1, R1b, R2 and R3 printed as decisions. Arms are read at their own `max_steps` (today `STEPS = 10_000` is a hard check). `results/long50k` is added to `guard_out`'s roots. `--selftest` |
| `render_3d.py` | `--score` (2.3) |
| `.gitignore` | `Luminance-GS/examples_*/` |
| CLAUDE.md, `docs/experiment_protocol.md` | the root, the arms, the budget check, the stop file |

The trainer is not changed for E8.

**Tests, all before the batch (rule 3):**
1. **Smoke** into `results/long50k/smoke_e8/` (git-ignored), from the copy: `rung2id` and `detach`, buu, seed 0, `--max_steps 600 --extra_eval_steps 200 400`. Check:
   - evals, curve snapshots and checkpoints at 200, 400 and 600, and a curve snapshot at step 1;
   - `rescore_runs.py` scores the 600-step checkpoint (`ckpt_599.pt`);
   - `render_3d.py --score` on `ckpt_599.pt` reproduces the re-score within 1e-3 dB;
   - a `STOP` file created during the first run stops the runner before the second; a re-launch runs the second;
   - the GPU memory of a run, and of a run with a render alongside.
2. **Selftest:** `--mode long50k --selftest` reads the 10k runs in place of the 50k ones. Every 50k − 10k effect is exactly 0, and C0's and C1's code paths run.
3. **Timing:** the first real run's minutes against section 1.4. If it is above 1.3× the estimate, tell Bart the new end time.
4. **C0 on the first run** (3.4), within minutes of the launch.

No run is read before `--mode long50k` passes its selftest (as in M6).

### 3.4 Pre-registered readings (logged before the first 50k run, once Bart confirms)

General rules, as in M5 and M6:
- pair by seed, seeds 0–2;
- noise = sqrt(mean of the two arms' seed variances); an effect is real above 2× noise;
- report raw and bm PSNR side by side.

**C0, the identity check (every run; read first).**
- Each 50k run's curve snapshot at step 1 equals its 10k partner's (`diagnostics/curves_step00001.npz`). The two share the seed, the first view and the initial learning rate.
  - `rung2id` and `rung2`: max |Δ| = 0, on F over the 255-bin grid and on every view's composed curve. The curve side is deterministic, as E5's and M6's regressions found.
  - `detach`: max |Δ| ≤ 1e-4 on `curve_adj`, because the official networks' cuDNN backward need not be bit-exact.
- It catches wrong flags, data or seeds. It also catches code drift since Rung 0, whose `detach` runs are this arm's 10k partners.
- The 10k partners keep their step-1 snapshots (step 0 checked four; the analysis checks all).
- If it fails, stop and report.

**C1, the schedule check (seed 0).**
- The 50k runs' gap is the max over the 255-bin grid of |F_rung2id − F_rung2|, at steps 10k, 25k and 50k (from the curve snapshots).
- It must be within 0.005 of A1's replay gap at the same steps (`results/rung2/replay_long/gap_by_step.csv`): 0.004–0.007 at 10k, 0.0004–0.0019 at 25k and 0.0004–0.0017 at 50k in the decision scenes. Step 0 confirmed these values, and that A1's gap is the same quantity as the trainer's `curve_global`.
  - Why 0.005: A1's own check found the replay within 1e-4 of the trainer at 10k (bike 0.0511 against 0.0510), and the view order moves F by about 1e-4. So 0.005 leaves room for the extra evals (3.2) and still catches a run that does not model the replay. A1's looser 0.01 would exceed the 10k gap itself.
  - **What it can catch:** only the 10k point discriminates. A run on a 10k schedule would sit at 0.031–0.051 there, at least 5× the tolerance away. At 25k and 50k the tolerance exceeds the gaps themselves, so those points are reported, not tested.
- If it fails, stop and report: the 50k runs are not modelling what A1 replayed, and R1 waits until the cause is found.
- Reported only: the gap for seeds 1 and 2 (A1 predicts under 0.01).

**R1, the init effect at 50k (primary).** Δ50 = `rung2id` − `rung2` at 50k, pooled bm PSNR. The reference is Δ10 = +0.540 dB (+6.2×, noise 0.087), *measured* (`results/rung2/summary_headstart_seeds012/`, pooled without shrub).
- **closes:** |Δ50| ≤ 2× noise and |Δ50| < 0.27 dB (½ Δ10);
- **inconclusive:** |Δ50| ≤ 2× noise but |Δ50| ≥ 0.27 dB (the noise is too large to call it closed);
- **shrinks:** Δ50 above 2× noise and below 0.27 dB;
- **persists:** Δ50 above 2× noise and at least 0.27 dB;
- **reverses:** Δ50 below −2× noise.
- **Predicted, from A1: closes.**
- Reported: per scene (at 10k the init effect was real in buu +0.63, sofa +1.26 and bike +0.26 dB, and absent in chair, +0.01 dB), raw PSNR, SSIM and LPIPS.

**R1b, the init effect at step 10k inside the 50k runs (exploratory, reported).**
- Δ(10k in 50k) is `rung2id` − `rung2` at the 50k runs' 10k checkpoint, pooled bm PSNR (`render_3d.py --score`), shown next to Δ10.
- Both are at step 10k with the same densification. Only the learning-rate schedule differs, and with it F's convergence (A1: gap 0.004–0.007 against 0.031–0.051).
- **Predicted:** Δ(10k in 50k) < Δ10 (*inferred*: if validation follows the last pseudo-targets, the effect tracks F's gap). No verdict.

**R2, the H1 rule at 50k (exploratory budget check).**
- The M2 plan 6.5 rule (12 checks: bm PSNR, SSIM and LPIPS in buu, chair, sofa and bike), for `rung2` − `detach` and for `rung2id` − `detach`, both at 50k.
- Reported as "x of 12" next to the 10k counts: `rung2` 11 of 12, `rung2id` 12 of 12.
- No direction is predicted.
- It changes neither H1 (`cdf`, not supported) nor H1b (supported). It says whether they depend on the budget.

**R3, the budget effect (reported only).** For each arm, 50k − 10k, paired by seed across roots:
- every metric, hue error, saturation ratio, pseudo-target bm PSNR, Gaussians and minutes;
- the learning curve from the in-run evals and checkpoints at 10k, 25k and 50k (raw metrics from the evals; bm PSNR from `--score`);
- F at levels 1–64 at both lengths;
- shrub's 50k − 10k, once tier 3 is in.

### 3.5 What E8 can and cannot show (state it in the results)

**Can show:** whether the 10k comparisons hold with 5× the optimisation and the 3DGS growth fixed, and whether A1's curve-only prediction carries over to validation.

**Cannot show:**
- **One longer budget.** Densification stays fixed at 8k; longer growth (`--steps_scaler`) is not tested.
- **The official code at 50k** is not run (about 70 min per run, *inferred*). It stays in the tables at 10k, labelled.
- **Rung 3, `rung2idlum` and the varying set** are not run at 50k.
- **Shrub** runs last, never decides, and is reported in the five-scene pool.
- **Seeds** re-test mainly the 3DGS randomness, as before.
- **Protocol:** the paper trains LOM for 10k steps. The 50k results are a robustness check, not a new protocol.

### 3.6 Commands

From `examples_e8/`, in this order (Bart launches with `/run-batch`, PC awake):

```
python run_rung0.py --root ../results/long50k --variants rung2id rung2 --scenes buu chair sofa bike --seeds 0 1 2 --max_steps 50000 --extra_eval_steps 10000 25000
python rescore_runs.py --root ../results/long50k --ref_root ../results/rung0
python run_rung0.py --root ../results/long50k --variants detach --scenes buu chair sofa bike --seeds 0 1 2 --max_steps 50000 --extra_eval_steps 10000 25000
python rescore_runs.py --root ../results/long50k --ref_root ../results/rung0
python run_rung0.py --root ../results/long50k --variants rung2id rung2 detach --scenes shrub --seeds 0 1 2 --max_steps 50000 --extra_eval_steps 10000 25000      (tier 3, the next night)
python rescore_runs.py --root ../results/long50k --ref_root ../results/rung0
```

- **Times** (*inferred*): tier 1 about 8 h, tier 2 about 7.5 h, tier 3 about 6 h.
- The runner is seed-major, so a stopped tier still has whole seed blocks.
- The re-score between tiers 1 and 2 lets C1 and R1 be read while tier 2 runs.

From `examples/`: `python render_3d.py --score ...` for the 10k and 25k checkpoints (the exact arguments are set with the script), then `python rung2_ablation.py --mode long50k`.

---

## 4. E7: a fixed half-blend of the two colour modes

### 4.1 Why, and what it is not

- **Motivation (post hoc, stated as such):** E5's results (section 1.1).
- **α = ½ is fixed now, before any run, and not tuned.** It is the one value that favours neither mode, and no other value is tried.
- **Label:** exploratory. Its verdict cannot change H1, H1b, E5 or H4, and no default in the code changes.
- **Expected:** A3, logged after D2, suggests the blend keeps about half of the luminance class's cost in buu and sofa (1.1). The preview (4.3) shows the pseudo-target side of that before the batch.

### 4.2 Design: `--rung2_color mix` (the default `rgb` is unchanged)

```
out_rgb = F( min(1, 2^{s_k} x_c) )                                     as rung2id
out_lum = clamp( x_c · F( min(1, 2^{s_k} Y) ) / max(Y, 1e-6), 0, 1 )   as rung2idlum (E5), Y = (R + G + B) / 3
out_c   = ½ out_rgb + ½ out_lum
```

- `MIX = 0.5` is a constant in `rung2.py`, not a flag.
- **F, s and γ are untouched.** In the detached default they are trained only by the curve loss on the photos. So they must be bit-identical to `rung2id`'s and `rung2idlum`'s at the same seed, with the same built-in check as E5 (max |Δ| ≤ 1e-5). The pseudo-target is then exactly the mean of the two arms' pseudo-targets.
- A grey pixel gets the `rgb` value (the two modes agree there). The output stays in [0, 1].
- **Variant** `rung2idmix` = `rung2id`'s flags + `--rung2_color mix`, added to `NOT_IN_RUNG0`. On the varying set it is the shared column. Rung 3's refusal of a colour mode other than `rgb` already covers it.
- **Two code details (step 0):**
  - `rung2_forward`'s `projected`, used only by the diagnostics' `bin_hist`, stays per channel for `mix`, as for `rgb`;
  - `clipped_share` for `mix` is the share of channel values where either half clips.
- **Sets:** LOM (`results/rung2/`) and the varying set (`results/vexp/`), seeds 0–2.
- **Overexposure is left out (D7):** E5 lost 1.56 dB there, so the blend would be expected to lose about half (*inferred*). Overexposure stays a limitation.

### 4.3 Code, preview and tests (about 3–4 h, *inferred*)

E7's code changes `examples/` while E8 runs from its copy (3.2). It must be finished, tested and smoke-run before E9's batch, which also runs from `examples/` (6.1).

| File | Change |
|---|---|
| `rung2.py` | `"mix"` in `COLORS`, `MIX = 0.5`, the branch in `_map`, `clipped_share` for `mix` |
| `simple_trainer_ours.py` | `"mix"` added to `Config.rung2_color`'s choices |
| `run_rung0.py` | variant `rung2idmix`; `NOT_IN_RUNG0` |
| `test_rung2.py` | `mix` equals ½(rgb + luminance) to 1e-7; grey pixels give the `rgb` output; range [0, 1]; gradients as for the other modes; `rgb` and `luminance` unchanged bit for bit |
| `e7_preview.py` (new, CPU) | the preview below → `results/rung2/preview_e7/` (refuses `protected.py` folders) |
| `rung2_ablation.py` | `EXPECTED_ALL["rung2idmix"]`; `--mode mix` (`rung2idmix` − `rung2id` on both sets, with `rung2idlum` and `detach` as context, the F/s check, and the preview's sha256 checked) → `results/rung2/summary_e7/` |
| `docs/curve_estimation.md`, CLAUDE.md | the mode, the variant, the repo map |

**The preview (before the batch; added at step 0):**
- **Why it is exact:** F, s and γ do not depend on the colour mode (E5's built-in check: max |Δ| 0). So `rung2idmix`'s final pseudo-targets are ½ the `rgb` and ½ the luminance pseudo-targets of `rung2id`'s own final curves (`diagnostics/curve_state.pt`, seeds 0–2, LOM and the varying set).
- **What it computes:** for each training view, the `rgb`, luminance and `mix` pseudo-targets, scored against the training views' GT as the re-score does: bm PSNR, saturation ratio and hue error (`diagnostics.load_train_gt`, `psnr_gt_mean`, `color_metrics`, or A3's scorer).
  - It reads the training views' GT only, as every re-score and A3 do, and no validation view.
- **Built-in check:** the `rgb` and luminance arms reproduce `rung2id`'s and `rung2idlum`'s `rescore/pseudo_targets.csv` (`pseudo_psnr_gtmean`) to 0.0000 dB.
- **Predictions logged before the batch, with the output's sha256:** for each decision scene and set, the sign of `mix` − `rgb` in pseudo-target bm PSNR, and whether `mix`'s pseudo-target saturation ratio lies between the two modes'. The basis: validation followed the pseudo-targets in sign in 8 of 10 M6b cells.
- **Gate:** if the preview puts `mix` below `rgb` in pseudo-target bm PSNR in every decision scene on both sets, E7 is predicted to hurt everywhere. Then ask Bart before the batch.
- The preview folder is protected once its predictions are logged.

**Tests, all before the batch (rule 3):**
1. Unit tests (above); all existing `test_rung2.py` and `test_rung3.py` tests still pass.
2. **Regression:** a 300-step `rung2id` smoke on the varying set (buu, seed 0) matches the latest `rung2id` smoke on the curve side, max |Δ| 0.
3. **Smokes:** `rung2idmix` on LOM and on the varying set (buu, seed 0, `smoke_e7/`), re-scored; F and s identical to the `rung2id` smoke.
4. `--mode mix --selftest`: every effect exactly 0.
5. The preview's built-in check passes, and its predictions are logged.

### 4.4 Pre-registered readings (logged before any E7 code or run)

**Comparison:** `rung2idmix` − `rung2id`, paired by seed, on LOM and on the varying set. General rules as in 3.4. Pooled is the five-scene mean, checked against pooled without shrub; shrub never decides.

**Verdict (the form of H4):**
- **Help:** on either set, pooled bm PSNR higher or pooled LPIPS lower, beyond 2× noise.
- **Harm signals:**
  1. any decision scene's bm PSNR below −2× noise, on either set. Bike's LOM bar is about 0.005 dB (`rung2id` seed sd 0.002 dB), as in M6 4.1;
  2. pooled bm PSNR lower, or pooled SSIM or LPIPS worse, beyond 2× noise, on either set. The SSIM and LPIPS half is E5's adoption condition.
- **"improves"** if help and no harm; **"mixed"** if both; **"hurts"** if harm without help; **"no effect"** otherwise.

**What follows:**
- **"improves":** the report shows `rung2idmix` as "Rung 2 with blended colour" next to `rung2id`, in the final tables and in V1, labelled exploratory.
- **Otherwise:** E7 is reported as an ablation next to E5.
- **Either way:** H1 stays judged on `cdf` and H1b on `rung2id`.

**Bike's hue** (as E5 and M6 4.2; LOM decides, where `rung2id`'s sd is 0.47°):
- **fixes:** the hue error falls beyond 2× noise, does not rise beyond 2× on the varying set, and bike's bm PSNR does not fall beyond 2× on either set;
- **fixes at a cost:** it falls, but bike's bm PSNR falls beyond 2× on a set;
- **no fix:** anything else.

**Mechanism check (prediction logged now):** on LOM, `rung2idmix`'s validation saturation ratio lies strictly between `rung2id`'s and `rung2idlum`'s seed means in each decision scene. "As predicted" if it does in all four; "partly" in two or three; "not as predicted" otherwise.

**The preview's predictions (4.3)** are reported against the validation result: agree or disagree, per scene and set. They decide nothing.

**Reported without a decision:**
- every metric on both sets;
- hue error, angle error, saturation ratio and pseudo-target bm PSNR per scene;
- the clipped share;
- the H1 rule `rung2idmix` − `detach` on LOM (exploratory).

**Expectation (*inferred*, not a reading):** bike and chair gain less than under luminance, and buu and sofa lose less. With bike's tiny LOM noise, buu's −2.24 dB under E5, and A3's class result (1.1), "mixed" is the most likely verdict.

### 4.5 Commands

From `examples/`:

```
python e7_preview.py
python run_rung0.py --root ../results/rung2 --variants rung2idmix --seeds 0 1 2
python run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants rung2idmix --seeds 0 1 2
python rescore_runs.py --root ../results/rung2 --ref_root ../results/rung0
python rescore_runs.py --root ../results/vexp --ref_root ../results/rung0
python rung2_ablation.py --mode mix
python rung2_ablation.py --mode h1 --a rung2idmix --a_roots ../results/rung2 --b detach --b_roots ../results/rung0 --official_roots ../results/rung0 --out ../results/rung2/summary_e7_h1
```

About 2.1 h of training (*inferred*). The re-scores skip runs already scored.

---

## 5. E9: an H2 dose-response at ±2 stops (added by Bart, 2026-12-03)

### 5.1 Question and prediction

**Question:** "When the exposure spread across the training views doubles, from ±1 to ±2 stops, does Rung 2's advantage over `detach` grow?"

- **Why:** H2 is the project's strongest positive result. On the ±1-stop set (M3, `Rung2_results.md`):
  - the shared-dark-branch column, `rung2` − `detach`, was +2.09 dB (+4.0×); the curve-model main effect was +2.11 dB (+5.3×);
  - the identity variant's effect (H2b(b), M5) was +2.72 dB (+6.8×);
  - `rung2` stayed flat from LOM to ±1 (23.23 → 23.11 pooled), while `detach` fell from 23.25 to 21.03 (unpaired cell means).
- **Predicted: grows** (*inferred*).
  - M1 found that `detach`'s per-view curves follow brightness instead of compensating it, so a wider spread leaves its pseudo-targets less consistent.
  - Rung 2's s_k start at the measured exposures, and its pseudo-target leak was 0.012 at ±1 (`detach` 0.512).
- E9 adds a third point to LOM (0) and ±1, so the report can show the advantage against the exposure spread.

### 5.2 Design

- **Data:** `data/LOM_vexp2/`, built by `build_vexp.py` with `--u_max 2.0` and everything else as in M1's set (seed 701, stratified, JPEG quality 100).
  - With the same seed and stratified sampling, every view's u_k is exactly twice its ±1 value. `draw_gains` scales the grid and keeps the permutation.
  - The manifest goes to `results/vexp2/dataset/`. `--manifest_dir` must be given, because its default is M1's `results/vexp/dataset/`, which must not change.
  - From the ±1 manifest (step 0; *inferred* for ±2): only 3 bike views have any pixel above 255 after the gain, and the darkest views fall to about 2–5 grey levels mean (bike and shrub lowest).
- **Arms:** `detach`, `rung2` (`cdf`) and `rung2id`: the existing variants with their default (shared) dark branch, seeds 0–2, all five scenes. No model code changes.
- **Root:** `results/vexp2/` (new). The ±1 partners are in `results/vexp/`; the LOM partners are in `results/rung2/` and `results/rung0/`.
- **Pooled** is the five-scene mean, as in H2, checked against pooled without shrub.

### 5.3 Code and tests (about 3 h, *inferred*)

| File | Change |
|---|---|
| `build_vexp.py` | none (it has `--u_max`, `--dst`, `--manifest_dir` and `--dry_run`) |
| `rung2_ablation.py` | `--mode dose` → `results/vexp2/summary/`: a set label `vexp2` with its data root (so `check_run` accepts it); gains from `results/vexp2/dataset/gains.json`; the readings of 5.4; `results/vexp2` in `guard_out`'s roots; `--selftest` |
| CLAUDE.md, `docs/experiment_protocol.md` | the set, the root |

**Tests, all before the batch:**
1. **Build:**
   - a builder dry run first;
   - `--verify` passes;
   - u_k(±2) = 2 u_k(±1) for every view (both manifests);
   - `results/vexp/dataset/` is unchanged (sha256 before and after).
2. **Smoke:** a 300-step `rung2id` run on `LOM_vexp2` buu, seed 0, into `results/vexp2/smoke_e9/` (git-ignored), re-scored.
3. **Dry run:** the runner lists 45 runs with the planned flags.
4. **Selftest:** `--mode dose --selftest` reads the ±1 runs as ±2, so I = 0 exactly.

### 5.4 Pre-registered readings (logged before the build)

General rules as in 3.4: pair by seed, seeds 0–2; real above 2× noise; raw and bm PSNR side by side.

**Primary, the dose-response.** I = (`rung2` − `detach`) at ±2 − (`rung2` − `detach`) at ±1, pooled bm PSNR, per seed. Noise = sqrt(½ Σ of the four arms' seed variances), as for H4c's interaction.
- **grows:** I > 2× noise;
- **shrinks:** I < −2× noise;
- **no change:** otherwise.
- **Predicted: grows.**
- **Power, stated in advance:** `detach`'s seed sd was 0.72 dB at ±1, so "grows" needs I of roughly 1–1.5 dB (*inferred*).

**H2 replicated at ±2 (shared column).** `rung2` − `detach` pooled bm PSNR above 2× noise, and pooled LPIPS not worse beyond 2× noise. Reported as "replicates" or "does not".

**Mechanism (reported, with the same measures as H2):**
- s_k against the true gains (slope, and RMSE in stops);
- the pseudo-target and render leak;
- the dark fit.
- These come from `rung2_analyze.leak_stats` and `vexp_analyze.recovery_stats` on the ±2 gains.

**Reported without a decision:**
- the same contrasts for `rung2id` (as H2b), per scene and pooled;
- every metric;
- the three-point curve LOM / ±1 / ±2 for `rung2`, `rung2id` and `detach` (a figure);
- minutes and Gaussians.

### 5.5 What E9 can and cannot show

**Can show:** whether the advantage grows with the spread of synthetic exposure gains, on the same scenes and GT, and whether s_k still tracks the gains at ±2.

**Cannot show:**
- **Real exposure variation:** the gains are applied to 8-bit photos (then saved as JPEG at quality 100), as in M1.
- **Spread alone:** at ±2 the darkest views are close to black (about 2–5 levels mean), so the ±2 point mixes spread with quantisation.
- **Other draws of gains:** one draw only (the ±1 draw, doubled).
- **No official-code arm and no exposure-aware dark branch** at ±2: the shared column only.
- **Seeds** re-test mainly the 3DGS randomness.

### 5.6 Commands

From `examples/`, after E7's code and tests (Bart launches with `/run-batch`, PC awake):

```
python build_vexp.py --u_max 2.0 --dst ../data/LOM_vexp2 --manifest_dir ../results/vexp2/dataset --dry_run
python build_vexp.py --u_max 2.0 --dst ../data/LOM_vexp2 --manifest_dir ../results/vexp2/dataset --verify
python run_rung0.py --data_root ../data/LOM_vexp2 --root ../results/vexp2 --variants detach rung2 rung2id --seeds 0 1 2
python rescore_runs.py --root ../results/vexp2 --ref_root ../results/rung0
python rung2_ablation.py --mode dose
```

About 4.3 h of training (*inferred*).

---

## 6. Schedule (the GPU is free since M6b finished on 2 Dec)

### 6.1 Rules

1. **One batch at a time on the GPU.** A 300-step smoke or a V1c render may overlap a batch; that batch's minutes are then inflated (they are only reported).
2. **No file the trainer imports changes under a running batch.** E8 runs from `examples_e8/`. E7 and E9 run from `examples/`, so E7's code is finished, tested and smoke-run before E9 launches.
3. **Readings before runs:** each batch's readings are logged, and committed by Bart, before it starts.
4. **Ask Bart before each launch** with its estimate, and keep the PC awake with M5's stay-awake helper (rule 2; Rung 0 lost 11 h to sleep).

### 6.2 Calendar (Toronto time; *inferred*)

| When | This plan |
|---|---|
| Thu 3 Dec | Step 0 (done). Step 1: D3–D7, the readings logged, Bart's commit. Step 2: E8 code, the copy, the smoke. **Night: E8 tiers 1 and 2, back to back (about 15.5 h).** |
| Fri 4 Dec | Step 3 during E8: `--mode long50k`, V1a, `render_3d.py`, E7's code and preview, E9's build. Step 4 after E8: C0, C1, R1 and R1b logged; **E7 batch (about 2 h)**; V1c renders; E9's smoke. **Night: E9 (about 4.3 h), then E8 tier 3 (about 6 h).** |
| Sat 5 Dec | R2 and R3; the E7 and E9 analyses; `E8_results.md`, `E9_results.md`, `E7_results.md`; the V1 figures and videos. |
| Sun 6 Dec | Outputs protected (rule 6); CLAUDE.md; the Wei update; buffer. |
| **Mon 7 Dec** | **Freeze (D1).** |
| 8–18 Dec | Report |

If the step-1 commit slips, every GPU slot moves by the same amount; Sat night is spare.

### 6.3 If time runs short, drop in this order

1. V1d;
2. V1c's P2 path;
3. E8 tier 3 (shrub);
4. E7. The fallback is option (b) of D2: `rung2idlum` shown next to `rung2id` in the final tables and in V1, with E5's verdict;
5. never dropped: E8 tiers 1 and 2, E9, V1a and V1c's P1.

Seeds are never dropped: three seeds are the minimum for a noise estimate.

---

## 7. Risks

1. **E8 overruns.** The estimates use the 5k–10k rate. After 8k the Gaussian count is fixed, but the rate can differ by about ±20%. The first run's minutes are checked (test 3), and the stop file makes any pause free.
2. **The copy and `examples/` drift apart.** E7's changes go only to `examples/`. E8 (all three tiers and their re-scores) uses the copy, and the analysis only reads result files. The copy's hashes are in the log and are checked again before tier 3.
3. **C0 or C1 fails.** R1 then waits until the cause is found: for example, the extra evals moving the view order more than expected, or code drift in the official path.
4. **Disk:** one 50k checkpoint plus two intermediate ones per run, about 5 GB for E8 (*inferred*). 3.5 TB is free (step 0).
5. **GPU memory** if a smoke or a render overlaps an E8 run: the card has 12 GB, with about 2 GB in use at idle (step 0). The smoke measures one run with a render alongside.
6. **Forking paths in E7:** one α, fixed now; nothing else is tried; labelled exploratory, motivated by E5.
7. **Cherry-picked figures:** seed 0, the first test view and both path rules are fixed now, and every test view goes in the appendix.
8. **Overwriting finished runs or manifests:** V1 reads run folders and never writes to them (`render_3d.py` refuses, and test 2.3 hashes them). E7, E8 and E9 write new run folders only. E9's build must not touch `results/vexp/dataset/` (tested by hash).
9. **Two code changes at once:** E8's code is frozen in its copy before E7's code starts, and E7's has its own regression test.
10. **E9's darkest views:** quantisation may dominate the ±2 point (5.5). This is stated before the run.
11. **The analysis scripts are on the critical path:** the batches can run while `--mode long50k`, `--mode mix` and `--mode dose` are written, but no run is read before its selftest passes.

---

## 8. For Wei (the next update)

- Four extras before the freeze on Mon 7 Dec:
  - **E8**, a 50k-step budget check, with a prediction fixed before the run: A1's curve replay says the identity init's +0.54 dB advantage should close at 50k;
  - **E9**, an H2 dose-response: does Rung 2's advantage over `detach` grow when the exposure spread doubles? Predicted: it grows;
  - **E7**, a fixed 50/50 colour blend, exploratory, testing the open question E5 left;
  - **V1**, novel-view videos and figures, including a depth fly-through.
- No default changes, and the H1, H1b, H1-over, H2, H4, H4b and H4c verdicts stand.

---

## 9. Decisions for Bart

| # | Decision | Recommended or decided | Alternatives | Why |
|---|---|---|---|---|
| D1 | Freeze date | **Decided: Mon 7 Dec** | Sat 5 Dec, dropping E7 and E8 tier 2 | Bart offered it. It buys GPU nights, and the report still gets 11 days |
| D2 | What idea 2 becomes, since E5 already ran it | **Decided by Bart 2026-12-01: E7, the fixed half-blend**, last GPU priority among the experiments | (b) no new runs: show `rung2idlum` next to `rung2id` with E5's verdict; (c) adopt `rung2idlum` as the final model | (c) overrides E5's pre-registered rule for a pooled gain of zero. E7 tests E5's own open question with one fixed value. (b) is E7's fallback anyway |
| D3 | How to train 5× longer | **`--max_steps 50000`** | `--steps_scaler 5` | Matches A1's and A2's replays exactly, and keeps the 3DGS growth fixed, so a change can be put on the budget |
| D4 | E8's scope | **3 arms × 4 decision scenes; shrub as tier 3 decided by Bart 2026-12-03** | only `rung2id` and `rung2` (24 runs, about 8 h; R1 and R3 only) | `detach` is needed to say whether H1 depends on the budget. Shrub never decides, but it makes the pooled numbers match the other tables |
| D5 | Keeping E8's code fixed | **Run E8 from a copy, `examples_e8/`** (step 0: the paths work) | No edits to trainer files while E8 runs | Lets E7's code be written during E8's 15.5 h |
| D6 | V1's fixed choices | **Seed 0, the first test view, the models and the two path rules of section 2** | The median seed per scene | Fixed before looking; every test view goes in the appendix |
| D7 | E7 on overexposure | **Leave it out** | 15 exploratory runs (about 1.1 h) | E5 lost 1.56 dB there; overexposure stays a limitation |
| D8 | An H2 dose-response | **Decided by Bart 2026-12-03: E9 at ±2 stops, three arms** | ±0.5 stops; no E9 | Strengthens H2, the strongest positive result, with no model code |

---

## 10. Steps

### Step 0: check this plan against the code and the local files (done 2026-12-03)

Claude Code read every code path the plan names and ran read-only scripts on existing results; no file was written and no GPU job ran. Findings are in section 1.5 and in the log ("E7/E8/V1/E9 step 0").
- Still to measure, at step 2: the GPU memory of one E8 run plus a render, and the copy's first run (the smoke).

### Step 1: decisions and readings, before any code or run (done 2026-12-03; Bart's commit pending)

- Bart decides D3–D7.
- One `/log-experiment` decision entry with:
  - E8's readings (3.4);
  - E7's readings (4.4, with the preview's form);
  - E9's readings (5.4);
  - V1's fixed choices (section 2).
- `CLAUDE.md`:
  - the extras in the goal section and the rung table;
  - the new roots `results/long50k/`, `results/vexp2/` and `results/final_figures/`;
  - the new set `data/LOM_vexp2/`.
- Bart commits this plan with the entry.

### Step 2: E8 code, smoke and copy (Thu); tiers 1 and 2 at night

Section 3.3. Bart launches with `/run-batch`, PC awake.

### Step 3: during E8 (Fri morning; CPU, in `examples/`)

- `--mode long50k` and its selftest;
- V1a;
- `render_3d.py` and its tests;
- E7's code, unit tests and preview;
- E9's builder dry run and build.

### Step 4: after E8 (Fri)

- Re-score; C0, C1, R1 and R1b, logged.
- E7's regression and smokes; the preview's predictions logged; the E7 batch (about 2 h).
- V1c renders.
- E9's smoke and dry run.

### Step 5: Fri night: E9, then E8 tier 3

- One launcher runs E9 from `examples/`, then tier 3 from `examples_e8/` (the copy's hashes checked first). Each needs Bart's OK.
- `--mode dose` and its selftest are written while they run.

### Step 6: results (Sat–Sun)

- `E8_results.md`, `E9_results.md` and `E7_results.md`, each with a "What the final report says" section; a short note for V1 listing the figures and videos.
- Protect the finished outputs (rule 6, the `ask` list, `protected.FINISHED`):
  - `results/long50k/summary/` and `results/vexp2/summary/`;
  - `results/rung2/preview_e7/` (when its predictions are logged), `summary_e7/` and `summary_e7_h1/`;
  - `results/final_figures/`.
- Update `CLAUDE.md`'s rung table and repo map; propose the commits; the Wei update.
