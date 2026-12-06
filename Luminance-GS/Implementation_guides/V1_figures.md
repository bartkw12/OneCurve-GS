# V1: figures and videos (test views, novel views, Gaussian centres)

Written 2026-12-06 by Claude Code for Bart, and as source material for the final report's figures (M7).
- **Plan:** `E7_E8_V1_plan.md` section 2.
- **Fixed before any rendering:** the models, seed, views and path rules (D6) were logged at "E7/E8/E9/V1 step 1" (2026-12-03, commit `1c95b00`). Nothing was chosen by looking at images.
- **V1 decides nothing.** It has no readings, and no verdict depends on it.
- **Folder:** `results/final_figures/`.
  - Its output subfolders `v1a/`, `v1c/` and `videos/`, and `v1c_console.log`, are protected since 2026-12-06 (rule 6, `protected.FINISHED`, the `ask` list). New figures go to a new subfolder.
  - The PNG and JSON files are committed. The videos in `videos/` are git-ignored and exist only on this PC.
- **Labels:** every number is *measured* unless marked *inferred*.

## At a glance

| Part | What | Where | Check |
|---|---|---|---|
| **V1a** | Test-view stills next to the input and the GT: 5 main figures and 21 appendix figures | `v1a/` | PNG check passes on 168 panels (max 1.5e-6 dB against a 0.01 dB tolerance) |
| **V1c videos** | 38 fly-throughs: dark render × gain, enhanced render and depth, on P1 (through the captured views) and P2 (beyond them) | `videos/<scene>/` (local only); 38 keyframe sheets and `paths.json` in `v1c/` | Test 1: the first test view is reproduced to 0 levels. Test 2: `--score` equals the re-score exactly |
| **V1c scatter** | Gaussian centres with the training and test cameras: 5 per-scene figures and a five-scene sheet | `v1c/*_gaussians.png`, `v1c/gaussians.json` | Every camera faces the scene centre (min cos 0.96–0.98) |
| V1b | Comparison videos from the old fly-throughs | not made | Fallback only; V1c worked |
| **V1d** | Interactive viewer (the trainer's own, viser and nerfview) on bike `rung2id`, 2026-12-06 | nothing kept (scratch `results/smoke_viewer/`, git-ignored) | The viewer's eval equals the run's `val_step9999.json` exactly; looked at by Bart in the browser |

## Fixed choices (plan section 2)

- **Seed 0** for every model.
- **Main models:** official (`baseline`), `detach`, `rung2` (`cdf` init), `rung2id` (identity init).
- **Appendix models:** these plus `rung2idlum` (E5), `rung3` (M6), `rung3b` (M6b) and `rung2idmix` (E7).
- **Views:** the first test view (`val_0000`) in the main figures; every test view in the appendix.
- **P1, through the captured views:** every camera, training and test, ordered by azimuth around the scene centre (the median sparse point; up = minus the mean camera y). The arc starts after the largest azimuth gap, then `generate_interpolated_path`, about 10 s at 30 fps.
- **P2, beyond the captured views:** an arc at the cameras' median radius and height, extending the captured azimuth range by 15° on each side (240 frames), looking at `focus_point_fn`. The captures span only 37–59°, so a full orbit would mostly show space no camera saw.
- **Display constants:** one dark-display gain and one depth range per scene. Both come from `rung2id`'s P1, so every model of a scene shares them. This rule was added at step 3, because the plan said only "per scene".
- **Scatter rules** (fixed in code before the first figure):
  - `rung2id`, the model P2 uses, at its last checkpoint;
  - Gaussians with opacity above 0.5, coloured by their enhanced base colour: clip(max(C0·sh0 + 0.5, 0), 0, 1), as the rasteriser maps the DC term;
  - the plot box is the 1st–99th percentile of the opaque centres per axis, extended to hold every camera;
  - at most 60,000 points, drawn at random with seed 0;
  - two views: oblique (elevation 20°, azimuth 45°) and top (elevation 89°), in a frame with x towards the mean camera and z up.
  - **Display only, set after the first look at buu:** point size, a dark panel (light scene colours vanished on white), a fixed drawing order (test cameras were hidden behind training ones) and the zoom.

## V1a: test-view stills (`v1a/`, `final_figures.py`)

- **`main_<scene>_val0000.png`** (5 figures): input | official | `detach` | `rung2` | `rung2id` | GT.
  - Row 1: the renders as they are.
  - Row 2: brightness-matched. Each render is scaled by mean(GT) / mean(render) and clipped, which is the bm PSNR definition, so colour and detail compare at equal brightness.
  - Each panel is labelled with that view's raw and bm PSNR from the run's `rescore/val_metrics.csv`, the float values the tables use.
- **`appendix_<scene>_val<i>_<name>.png`** (21 figures, one per test view: buu 3, chair 5, sofa 4, bike 4, shrub 5): the same layout with all eight models.
- **Sources:** each run's final `renders/val_<i>_enh.png` (the 10k eval). The GT is read through the trainer's loader, so it is undistorted and cropped as in training (374 × 499). The input is the `low/` photo, undistorted, for display only.
- **`manifest.json`** lists the models and files. **`png_check.csv`** holds the check.
- **Check:** for every panel, the PSNR recomputed from the PNG against the loaded GT equals the re-score's `psnr_png` within 0.01 dB. Over 168 panels (21 test views × 8 models) the largest gap is 1.46e-6 dB.

## V1c: videos and keyframe sheets (`render_3d.py --v1c`)

**Videos** (`videos/<scene>/`, 30 fps, local only):
- per scene, each main model on P1: `<scene>_<model>_P1.mp4` with three panels (dark render × gain | enhanced | depth);
- `<scene>_compare_P1.mp4`: a 2×2 of the enhanced renders (official, `detach`, `rung2`, `rung2id`);
- `<scene>_rung2id_P2.mp4`: `rung2id` beyond the captured views, labelled as such;
- for buu and bike, also `rung2idlum`, `rung3`, `rung3b` and `rung2idmix` on P1.
- In all: 10 videos each for buu and bike, 6 each for chair, sofa and shrub (38).

**Keyframe sheets** (`v1c/`): `<scene>_<model>_P1_keyframes.png` (4 frames), `<scene>_compare_P1_keyframes.png` (3 frames) and `<scene>_rung2id_P2_keyframes.png`, one per video (38). `paths.json` holds each scene's path information and display constants.

| Scene | P1 frames | Cameras | Azimuth span | Max keyframe step (× median radius) | P2 range | Dark gain |
|---|---|---|---|---|---|---|
| buu | 288 | 25 | 44° | 0.22 | −36° to +38° | ×6.28 |
| chair | 282 | 48 | 50° | 0.19 | −43° to +37° | ×11.19 |
| sofa | 288 | 33 | 42° | 0.15 | −39° to +33° | ×8.36 |
| bike | 312 | 40 | 37° | 0.23 | −31° to +36° | ×22.22 |
| shrub | 306 | 35 | 59° | 0.28 | −41° to +48° | ×15.62 |

- **Panels:**
  - the dark-branch render, multiplied by the scene's display gain (mean enhanced over mean dark along `rung2id`'s P1);
  - the enhanced render;
  - the expected depth in the turbo colour map, over one range per scene (its 2nd–98th percentile along the path), with pixels of alpha below 0.5 in black.
- **Rendering** is exactly as the trainer's `eval()` renders. `render_3d.py` loads only the checkpoint's splats; the curve is not used, because the enhanced branch is the 3D model's own normal-light render.
- **Seen by eye** (buu, 2026-12-04): the four models are aligned frame by frame and the path is smooth. P2 stays coherent near the captured arc, and holes and floaters appear beyond it. The last P1 keyframe shows edge floaters where coverage ends.

## V1c: the Gaussian-centre scatter (`render_3d.py --scatter`)

- **Files:** `v1c/<scene>_rung2id_gaussians.png` (oblique and top views) and `v1c/gaussians_all_scenes.png` (oblique view, all five scenes). `gaussians.json` holds the rules, the counts and the script's hash.

| Scene | Gaussians | Opacity > 0.5 | Share | In the plot box | Drawn | Cameras (train / test) | Min cos (view, centre) |
|---|---|---|---|---|---|---|---|
| buu | 83,748 | 10,521 | 12.6% | 10,094 | 10,094 | 22 / 3 | 0.98 |
| chair | 48,133 | 4,976 | 10.3% | 4,736 | 4,736 | 43 / 5 | 0.98 |
| sofa | 38,393 | 6,601 | 17.2% | 6,323 | 6,323 | 29 / 4 | 0.96 |
| bike | 188,160 | 26,557 | 14.1% | 25,306 | 25,306 | 36 / 4 | 0.98 |
| shrub | 888,772 | 142,536 | 16.0% | 135,519 | 60,000 | 30 / 5 | 0.97 |

- **Check:** every camera's viewing axis points towards the scene centre (cosine above 0 for all cameras; the smallest is 0.96). This confirms the frusta are drawn in the right convention.
- **What it shows:** the reconstruction is a 3D structure in front of a forward-facing arc of cameras. Bike's frame and wheels are the clearest example.
- **Measured:** only 10–17% of `rung2id`'s Gaussians have opacity above 0.5. Shrub has 4.7× as many Gaussians as bike.

## V1d: the interactive viewer (2026-12-06, plan 2.4)

- **Command** (from `examples/`; the plan's, unchanged): `python simple_trainer_ours.py --data_dir ../data/LOM_full/bike --exp_name low --ckpt ../results/rung2/bike_rung2id_seed0/ckpts/ckpt_9999.pt --result_dir ../results/smoke_viewer/bike_rung2id --no-disable-viewer`, then http://localhost:8080.
- **What it does:** `--ckpt` loads the checkpoint's splats, runs `eval` and `render_traj` into the scratch folder, then serves the viewer until stopped. It shows only the enhanced branch.
- **Why the default flags are enough:** rendering needs only the splats, and the run's rendering settings are all defaults. nerfview 0.0.2's status starts at "training", not "preparing", so it draws even though the `--ckpt` path never calls `update()` or `complete()`.
- **Check (measured):** the viewer's eval equals the run's `stats/val_step9999.json` exactly: PSNR 16.2316, SSIM 0.7892, LPIPS 0.2996, 188,160 Gaussians. So the viewer serves the model the tables score.
- **Seen by eye** (Bart's three screenshots):
  - near the captured views, the bike, its colour checker and the wall render sharply;
  - zoomed out, the reconstruction is a bounded patch with black beyond and spiky edges;
  - far off the captured arc, needle-like floaters and a smeared rear wheel appear, the same limit P2 shows.
- **Not a figure source:** the viewer's render function leaves out Gaussians under 3 px (`radius_clip=3.0`) and streams JPEG. Its Stats and Training panels mean nothing here, because nothing trains. V1a and V1c remain the report's figures.
- **Kept:** nothing. The scratch folder (eval renders, stats and the old fly-through `traj_9999.mp4`) is git-ignored.

## Checks on the source runs

- **The scripts only read run folders.**
  - `render_3d.py` refuses to write inside a run folder, and `final_figures.py` writes only under `results/final_figures/`.
  - Both refuse protected folders. Since 2026-12-06, `render_3d.py` checks each folder it writes (`v1c/`, `videos/`), not only the `--out` root.
- **Test 3 of plan 2.3** (sha256 of the source runs' `stats/`, `rescore/` and `diagnostics/` before and after) was not run as specified. It cannot be done after the fact.
- **The weaker check that remains (run 2026-12-06):** 1,732 files under `stats/`, `rescore/`, `diagnostics/` and `renders/` in the 40 source runs (5 scenes × 8 models, seed 0). None was modified after 2026-12-04 16:38, when the current V1 outputs began. The latest is 15:57 that day, from E7's re-score.

## What the figures cannot show (captions should carry these)

- **One seed and one view:** seed 0 throughout, and the first test view in the main figures. Every test view is in the appendix.
- **No GT on a novel path:** the GT comparison lives in V1a. The videos show consistency across views, not accuracy.
- **P2 shows where the model breaks:** the region beyond the captured arc, labelled as such.
- **The dark × gain panel is a display aid:** one gain per scene, taken from `rung2id`.
- **The scatter shows centres only:** not the Gaussians' extent or view-dependent colour, only opacity above 0.5, cropped to the 1–99% box. Black points fade on the dark panel.
- **Brightness matching** in V1a's second row uses the bm PSNR definition. It is a display aid, not a correction of the model.

## Suggested for the report (from the plan's fixed choices, not chosen by looking)

- **Main still:** `main_bike_val0000.png` and `main_buu_val0000.png`, E5's hue scene and its cost scene (plan 2.1). The other scenes go in the appendix.
- **"Is it really 3D?":** `gaussians_all_scenes.png`, or `bike_rung2id_gaussians.png`, next to a P1 keyframe sheet such as `bike_rung2id_P1_keyframes.png` (dark | enhanced | depth).
- **Comparison across models:** `<scene>_compare_P1_keyframes.png`, with the videos offered as supplementary material.
- The final choice is Bart's in M7.

## Reproduce

From `Luminance-GS/examples/`, with the `luminancegs` env's Python:
- `python final_figures.py` (V1a, CPU);
- `python render_3d.py --v1c buu chair sofa bike shrub` (about 6 min of GPU);
- `python render_3d.py --scatter buu chair sofa bike shrub` (CPU);
- V1d: the command in its section above (GPU, under a minute before the viewer is ready; scratch output only; stop the server when done).
- **Since `v1a/`, `v1c/` and `videos/` are protected,** each command now refuses its default output. To redo a figure, give `--out` a new folder:
  - for `final_figures.py`, a new subfolder of `results/final_figures/` (the only root it allows);
  - for `render_3d.py`, any new root under `results/` (it writes `<root>/v1c/` and `<root>/videos/`).
