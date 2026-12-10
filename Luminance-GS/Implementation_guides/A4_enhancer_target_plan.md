# A4 plan: 2D-enhancer targets fitted through the shared curve (CPU), with an overnight training pilot (E10)

Drafted 2026-12-06 in the project thread "Plan future-work experiments before freeze", for Bart. Bart chose "A4 plus the overnight GPU pilot" on 2026-12-06 (15:14 Toronto time).

**Revised 2026-12-06 (16:40–17:15) in Claude Code on Bart's PC**, after checking the plan against the code (step 0; findings in section 9). Bart chose the revisions:
- brightness anchoring of the enhancer targets, without the GT (option a; section 1.1);
- E10 as new files only, with the main code unchanged (sections 7.1 and 7.3);
- a frozen-target control arm, `r2idfix` (sections 7.2 and 7.4);
- a drift index and the targets' cross-view inconsistency as direct consistency measures (sections 1.4 and 7.4);
- the implementation fixes and extra checks of section 9.

**Status: readings approved by Bart on 2026-12-06 (17:14) and logged** ("A4/E10 step 0 and predictions": the readings, the guesses, section 9's findings and the main code's sha256) before any A4 or E10 code or run. Sections 3 and 7.4 are now fixed; a change needs a new, dated log entry. Step 0 is done (section 9). **Correction, 2026-12-06 (Bart, after the buu smoke, before the full run):** the anchor is linear, not a power (section 1.1; section 9, findings 10 and 11; log "A4: anchor made linear"). The readings are otherwise unchanged. **Progress (2026-12-06, 18:25):** A4 is done, and the gate opens all four arms (log, "A4 results"). E10 is built and every check passes (log, "E10 built and checked"); it is waiting for Bart's launch. **Done (2026-12-07):** E10's 60 runs finished (2026-12-06 18:34–22:56), every check passes, and the readings are in `E10_results.md` and the log ("E10 results"): R0 hurts (bike −0.05 dB), R1 and R1b mixed (+1.02 and +0.97 dB pooled bm), R2 hurts, R3 no effect. **A4+ step 1 done (2026-12-07):** LOM's other three enhancers through A4's pipeline, all worse targets than Zero-DCE (`A4plus_results.md`; log, "A4+ step 1 results"). Steps 2–6 are deferred by Bart.

**Labels:** the only result numbers here are A3's and earlier runs', quoted as *measured* (`results/oracle/summary/tables.md`). The brightness means and the anchor values in section 1.1 are *measured* from the files; the gains and clipped shares there are a preview (before undistortion), and A4 computes the exact ones. Everything A4 and E10 produce will be *measured*. Every time estimate is *inferred*.

**Status of the idea:** post hoc. It comes from A3's result that the target, not the model class, holds most of the remaining error. A4 and E10 are exploratory evidence for the report's future-work section. They decide nothing and change no default, and H1 to H4 keep their verdicts.

**Separation from the main project (Bart, 2026-12-06):**
- A4 and E10 add new files and a new results root (`results/enhfit/`), and change no existing code.
- The main code stays byte-identical: `simple_trainer_ours.py`, `diagnostics.py`, `rung2.py`, `rung3.py`, `run_rung0.py`, `rescore_runs.py`, `rung2_ablation.py`, `rung2_analyze.py`, `rung2_preview.py` and `oracle_budget.py`. Their sha256 go in the predictions log entry and are checked again after the analysis.
- Existing runs (`results/rung2/<scene>_rung2id_seed{0,1,2}`, `results/rung0/<scene>_baseline_seed0`) and A3's outputs are only read.
- The only edits to shared files are bookkeeping once outputs finish: `protected.FINISHED`, CLAUDE.md (rule 6, the repo map, the goal list) and the `ask` list in `.claude/settings.json`.

---

## 0. At a glance

| | A4 (CPU) | E10 (GPU pilot, gated on A4) |
|---|---|---|
| **Question** | If the HE + γ target is replaced by a 2D enhancer's output, brought to our method's own brightness and fitted through our model (one shared F plus one exposure per view), how good are the pseudo-targets? Is the per-view variation the shared model removes harmful drift? Does per-channel freedom carry the enhancer's colour? | Do the renders follow? Does training on the fitted target beat `rung2id`, a frozen copy of `rung2id`'s own target (`r2idfix`), and the raw enhancer outputs ("2D first, then 3D")? |
| **What** | A3's exact least-squares fits (level statistics, full resolution), with the brightness-anchored enhancer outputs as the target instead of the GT; each fit scored against the training views' GT exactly as A3 scores | `rung2id` with one change: a fixed per-view pseudo-target in place of the curve's output, through a wrapper of the unchanged trainer |
| **Data** | LOM, five scenes, training views | LOM, five scenes, seeds 0–2, 10k steps |
| **Cost** | About 2 h of code (imports `oracle_budget.py`, unchanged), 15 to 25 min of CPU | About 3 h of code and checks (part of it while A4 runs), 3.4 to 4.5 h of GPU overnight (3 or 4 arms × 15 runs; `rung2id` runs took 4.5 min on average, *measured*) |
| **Decides** | Nothing; it gates E10 (section 3) | Nothing; future-work evidence |

**Why:** A3 found the HE + γ target costs 2.29 dB pooled bm PSNR (O-R2 − `rung2id`), against 0.07 for per-view curves and 0.30 for two-zone locality. LOM's own 2D outputs already beat our pseudo-targets as they are: MBLLEN 25.30 and Zero-DCE 25.18, against `rung2id`'s 24.31 (pooled bm). Untested: whether that lead survives the shared curve, and whether it reaches the renders.

**Freeze:** experiments freeze Mon 7 Dec. If the E10 batch cannot launch Sunday night, or its analysis cannot finish Monday, the freeze moves to Tue 8 Dec (Bart's call at that point; logged).

---

## 1. A4: targets, anchoring, classes and extra scores

**Targets T.** LOM ships these for every training view (`Low_light_enhance/`, 375 × 500 like `low/`), aligned with A3's `load_aligned`:

| Target | Training | Role |
|---|---|---|
| `enh_zerodce` | unsupervised (zero-reference) | **primary; the only one E10 uses** |
| `enh_SCI` | unsupervised | reported |
| `enh_MBLLEN` | other paired data (outside supervision) | reported, labelled |
| GT (`high/`) | oracle | check: must reproduce A3 (never anchored) |

### 1.1 Brightness anchoring (option a, Bart, 2026-12-06)

**Why.** The enhancers' outputs are not at our method's brightness, and Zero-DCE's are too dark. Means over the training views (*measured*; the enhancer means are from the files before undistortion; `rung2id` from its `rescore/pseudo_targets.csv`, seeds 0–2):

| scene | GT | `rung2id` pseudo-target | Zero-DCE | SCI | MBLLEN |
|---|---|---|---|---|---|
| buu | 0.490 | 0.566 | 0.382 | 0.882 | 0.554 |
| chair | 0.521 | 0.596 | 0.298 | 0.541 | 0.518 |
| sofa | 0.543 | 0.587 | 0.358 | 0.841 | 0.575 |
| bike | 0.488 | 0.610 | 0.200 | 0.288 | 0.340 |
| shrub | 0.363 | 0.580 | 0.173 | 0.303 | 0.409 |

Training on a dark target would confound E10 in two ways:
- **The harm signals.** The re-score computes SSIM and LPIPS on the raw renders (`diagnostics.Diagnostics._score_val`), and harm signal (2) in 7.4 uses them. Darker renders alone could fire it.
- **The training loss.** L_spa asks the enhanced render for the input's local contrast × 0.5/mean(input) (`con_degree` in `simple_trainer_ours.Runner.train`), the contrast of an image with mean about 0.5. `rung2id`'s target (about 0.59) roughly agrees with it; Zero-DCE's (0.17–0.38) does not.

**Rule (no GT; made linear on 2026-12-06 after the buu smoke, Bart; log "A4: anchor made linear").**
- m (per scene) = the mean of `rung2id`'s final pseudo-targets over all training pixels and channels, averaged over seeds 0–2. A4 computes it from the runs' `rung2_state.json` through O-R2's code, as A3 does for "actual", and checks it against the CSVs' `mean_pseudo` (section 2).
- a (per scene and enhancer) is the gain at which the mean of min(1, a·T) over all training pixels and channels equals m. T is in [0, 1], and one gain serves R, G and B. It is found by bisection on [0.01, 100] to a relative error of 1e-7 in m, from the 8-bit level histogram, so it is exact with clipping included.
- The anchored target is T_a = min(1, a·T). Since m comes from `rung2id`'s own curves, the method stays unsupervised.
- **Why linear.** bm PSNR ignores a global scale, so the anchor changes it only through clipped values. The first rule, a power T^γ, flattened the contrast: in the buu smoke it took raw Zero-DCE from 26.97 to 20.93 dB bm and O-R2 from 27.96 to 20.93 dB (section 9, finding 10).

**Preview** (raw files, before undistortion, gain before clipping; A4 computes the exact values):

| scene | m (seeds 0 / 1 / 2 agree to 0.001) | gain a: Zero-DCE / SCI / MBLLEN | clipped share: Zero-DCE / SCI / MBLLEN |
|---|---|---|---|
| buu | 0.566 | 1.48 / 0.64 / 1.02 | 0.000 / 0.000 / 0.000 |
| chair | 0.596 | 2.00 / 1.10 / 1.15 | 0.002 / 0.000 / 0.003 |
| sofa | 0.587 | 1.64 / 0.70 / 1.02 | 0.000 / 0.000 / 0.000 |
| bike | 0.610 | 3.06 / 2.12 / 1.80 | 0.042 / 0.061 / 0.037 |
| shrub | 0.580 | 3.34 / 1.92 / 1.42 | 0.169 / 0.198 / 0.030 |

**Primary = anchored.** Q1–Q5 and the gate use T_a, and E10 trains on T_a. Unanchored T is reported with raw and O-R2 only. That is enough to show the anchoring's effect on Q1, and it roughly halves the CPU time.

**Cost:**
- Clipping, which removes highlight detail: about 4% of channel values in bike and 17% in shrub for Zero-DCE, and almost none in buu, chair and sofa.
- SCI is too bright in buu and sofa, so its gain there is below 1 and nothing clips.
- A4 reports the gain and the clipped share per scene, and anchored − unanchored for raw and O-R2.

### 1.2 Classes fitted to each T_a

Rung 2's knots, K = 32, as in A3:

| Class | Pseudo-target | Parameters | What it tells |
|---|---|---|---|
| **O-R2** | F(min(1, 2^{s_k} x)) on R, G and B | K + N | idea 1: the enhancer through our model |
| **O-view** | F_k(x) per view | N·K | the enhancer's per-view global part, with its drift |
| **O-WB** (new) | F(min(1, 2^{s_k + w_c} x_c)), with Σ_c w_c = 0 | K + N + 2 | idea 2, light: one curve plus a per-scene white balance (a per-channel exposure offset) |
| **O-RGB** | F_c(min(1, 2^{s_k} x_c)) per channel | 3K + N | idea 2: per-channel curves |

- **Fitting:** as A3 (Adam 3000 steps, then 150 L-BFGS rounds, keep the best). O-R2 starts from the identity and s_init. O-WB (with w = 0) and O-RGB start from O-R2's solution, so each fits T_a at least as well as O-R2. O-view starts from the identity and from O-R2's composed curves, keeping the better.
- **O-WB in code** (section 9, finding 4). `oracle_budget.fit_class` always builds the base `Oracle`, and `optimise` gives Adam only `theta` and `s`. So O-WB is a subclass, `OracleWB(Oracle)`, defined in `enhancer_fit.py`:
  - w is packed into `s`, which has length N + 3. The first N entries are the exposures (gauge: mean 0); the last 3 are the channel offsets (gauge: sum 0).
  - It overrides `gain`, `level_curves` (giving [3, N, 256]), `mse` (with the per-channel statistics `nc` and `gc`, as O-RGB uses) and `pseudo`.
  - A small local fit loop builds it and calls the imported `optimise` unchanged, so Adam and L-BFGS both fit w (at `s`'s learning rate).
  - Its parameter count is reported as K + N + 2.
- **Nesting holds for the fit to T_a, not for the score against the GT.** That is the point: a better fit to the enhancer can score worse against the truth.

### 1.3 Also scored, no fit

- **Raw T_a** (and raw T): each enhancer output as it is. A3 has raw T, so it is recomputed as a check.
- **`rung2id`** (the "actual" method, seeds 0–2), as in A3.
- **`rung2id` + gray-world:** per-scene channel gains on `rung2id`'s pseudo-targets (clipped to [0, 1]), so that each channel's mean over all training pixels equals the grey mean. This is the assumption behind the unused `L_color` (`losses.py`): a no-network colour baseline for idea 2.

### 1.4 Drift index (new, reported)

D(T) = fit MSE of O-R2(T) / fit MSE of O-view(T): how much per-view variation the target has beyond one curve plus exposure. It comes free from fits A4 already makes. It is reported next to D(GT), which from A3's fits is 1.05 (buu), 1.01 (chair), 1.01 (sofa), 1.00 (bike) and 1.01 (shrub). If D(T_a) is well above D(GT), the enhancer adds per-view variation the truth does not have; Q2b says whether that variation hurts.

### 1.5 E10's targets (written by A4)

For anchored Zero-DCE, plus the control:

| Kind | Content | File | Git |
|---|---|---|---|
| `fit` | O-R2(T_a) | `<scene>/fit.npy`: a [N, 3, 256] float32 table, the pseudo-target value per view, channel and 8-bit input level | committed (at most about 130 KB per scene, chair) |
| `fitrgb` | O-RGB(T_a) | `<scene>/fitrgb.npy`, same format | committed |
| `r2idfix_seed{0,1,2}` | `rung2id`'s final pseudo-targets of that seed (its `rung2_state.json` through O-R2) | `<scene>/r2idfix_seed<s>.npy`, same format | committed |
| `raw` | the aligned Zero-DCE images (undistorted and cropped as the trainer crops `low/`), uint8, one key per view, plus `lut`, the 256-entry float32 anchor (min(1, a·l/255)); E10 computes T_a = lut[raw] | `<scene>/raw.npz` | git-ignored by the existing `*.npz` rule (compressed); A4 rebuilds it from `data/` |

- **Why tables:** an O-R2 or O-RGB pseudo-target is exactly a lookup of the input's 8-bit level per view and channel (`Oracle.pseudo`), and the trainer's input is exact 8-bit levels (`data["image"] / 255`). So the table is exact and tiny.
- **Never full float32 images as `.npy`.** `.npy` is not git-ignored, and those would be about 1.1 GB (section 9, finding 5).
- **Manifest** `results/enhfit/targets/manifest.json`. Per scene:
  - the view names in trainset order and the image shape;
  - m, the gain a and the clipped share;
  - the sha256 of each table, of `raw.npz` and of each source JPG;
  - each kind's class and fit MSE.
  - It also records the sha256 of `enhancer_fit.py` and `oracle_budget.py`.
- **Protected once written,** since E10's runs depend on them.

---

## 2. A4: built-in checks

- **The import path:** the GT-target fits reproduce A3's O-R2, O-view and O-RGB scores within 0.01 dB in every scene (A3's `numbers.json`).
- **Raw enhancer scores** (unanchored) reproduce A3's within 0.01 dB in every scene.
- **`rung2id`** reproduces A3's "actual" within 0.01 dB. Its pixel mean equals the CSVs' `mean_pseudo` within 1e-4, so m's two sources agree.
- **Shapes:** every enhancer image, after alignment, has the input's shape. `load_aligned` doesn't check this; A3's `load_gt` checks it for the GT only.
- **Anchor:** mean(T_a) equals m within 1e-4 in every scene and enhancer.
- **Fit to T_a:** O-WB and O-RGB have MSE (to T_a) at most O-R2's, in every scene and target.
- **Convergence** as A3 (relative change < 1e-6 over the last 10% of L-BFGS), O-WB included. A fit that misses it gets up to 3 more L-BFGS passes from where it stopped (finding 11). A failure blocks only the readings that use that fit; the gate needs every check.
- **The written targets,** re-read from disk and applied through the same lookup E10 uses (level = round(255 x)), score within 0.01 dB of the in-memory pseudo-targets. The r2idfix tables also reproduce their run's `rescore/pseudo_targets.csv` within 0.01 dB.
- **`oracle_budget.py` is unchanged** (sha256 recorded before and after).
- **Output guard** (A4's own; `oracle_budget.guard` only allows `results/oracle/`). It writes only to `results/enhfit/summary*`, `results/enhfit/smoke*` and `results/enhfit/targets/`. It writes `targets/` only once (refused if the folder exists; protected afterwards), and it refuses anything in `protected.FINISHED`.
- A failed check makes the readings it touches "not testable", and E10 waits until it is fixed.

---

## 3. A4: readings (proposed; Bart sets them)

**Score:** bm PSNR of the pseudo-targets against the training-view GT, mean over views per scene; raw PSNR reported alongside. Readings use the **anchored** targets T_a. **Pooled:** the five-scene mean, checked against pooled without shrub (say so if they differ). Decision scenes buu, chair, sofa, bike; shrub never decides. **Threshold:** d = 0.5 dB, as in A3. The fits are deterministic, so there is no noise test.

| # | Question | Reading (on Zero-DCE; SCI and MBLLEN reported the same way) | Claude's guess (low confidence) |
|---|---|---|---|
| **Q1** | Idea 1: does the enhancer, anchored and fitted through our model, beat our HE target? | O-R2(T_a) − actual, pooled: ≥ +d "beats", ≤ −d "worse", else "level" | beats |
| **Q2a** | Net effect of the projection (locality, per-channel colour and per-view drift removed together; not a consistency test) | O-R2(T_a) − raw T_a, pooled, same three words | level |
| **Q2b** | Drift: is the per-view freedom that the shared model removes harmful? | O-R2(T_a) − O-view(T_a), pooled, same three words ("beats" = removing it helps) | level |
| **Q3** | Idea 2: does per-channel freedom carry the enhancer's colour? | O-RGB(T_a) − O-R2(T_a) ≥ +d in chair: "carries"; otherwise "does not" | carries |
| **Q4** | How much of that is white balance? | (O-WB − O-R2)/(O-RGB − O-R2) in chair and buu; "n/a" where the denominator is below 0.1 dB | reported only |
| **Q5** | Does gray-world alone fix colour? | (`rung2id` + gray-world) − actual, per scene | reported only |

**Also reported:** D(T_a) against D(GT) (1.4); the gain and the clipped share per scene; unanchored raw T and O-R2(T), and their gaps to the anchored ones.

**Why these guesses** (*inferred*):
- **Q1:** raw Zero-DCE leads `rung2id` by 0.87 dB pooled (unanchored), and O-R2 fitted to the GT reaches 26.59.
  - That 26.59 bounds O-R2(T_a) only in raw MSE pooled over all pixels, not in the per-view mean of bm PSNR. bm rescales each view by its GT mean: raw Zero-DCE in chair (25.63) already exceeds O-R2(GT)'s 25.35. So it is a guide, not a ceiling.
  - *(Written before the anchor was made linear: "bm PSNR is invariant to a global scale but not to the anchor's power, so the anchor may cost part of the lead, most likely in bike and shrub." With the linear anchor, only clipped values cost: bike, and shrub, which does not decide.)*
- **Q2:** A3 found very little per-view freedom in the truth (O-view − O-R2 = +0.07 pooled). Whether Zero-DCE's per-view differences are drift or information is the open question. Zero-DCE estimates a curve per pixel, so the raw output also has locality the fit removes. That is why Q2a is not the consistency test, and Q2b and D are.
- **Q3:** chair is where colour matters (O-RGB − O-R2 = +5.13 against the GT), and Zero-DCE's own curves are per channel with a gray-world loss.

**The gate for E10 (fixed now, before A4 runs):**
- `enhraw`, `enhfit` and `r2idfix` run only if **Q1 reads "beats"** (anchored Zero-DCE) and every A4 check passes.
- `enhfitrgb` is added only if **Q3 also reads "carries"**.
- Otherwise no E10 run is made, and A4 alone goes to future work.

---

## 4. A4: limits (state them in the results)

- **Pseudo-targets on training views, not renders** (E10 covers renders if it runs). Renders have moved with their targets in sign before (identity start; M6 and E5 in every scene; M6b in 8 of 10 cells).
- **LOM only.** The enhancer outputs exist only for LOM's photos, so the varying-exposure set, where the consistency claim matters most, is not tested by A4 or E10.
- **The fit minimises MSE to T_a,** and the score is against the GT.
- **Brightness** (corrected in step 0: the first draft said "too bright"):
  - Zero-DCE's output is too dark: means 0.17–0.38, against the GT's 0.36–0.54 and `rung2id`'s about 0.59 (section 1.1).
  - SCI is too bright in buu and sofa (0.88, 0.84) but dark in bike and shrub (0.29, 0.30).
  - The linear anchor brings each enhancer to `rung2id`'s brightness without the GT and keeps the tone shape, except where it clips (bike, shrub). bm PSNR is primary, as always.
- **MBLLEN brings outside paired supervision,** so only Zero-DCE and SCI keep the method unsupervised.

---

## 5. A4: code and output

- **`examples/enhancer_fit.py`** (new; CPU; never imported by the trainer):
  - It imports, unchanged: from `oracle_budget`, `load_aligned`, `levels`, `level_stats`, `Oracle`, `optimise`, `interp_rows`, `theta64` and `score`; from `rung2_preview`, `load_set` and `load_gt`; from `rung2`, `make_knots`.
  - It adds `OracleWB`, its fit loop, the anchor, the drift index, gray-world, the target writer and its own output guard (section 2), which goes through `protected.py`.
- **Output:** `results/enhfit/summary/` (a new root): `tables.md`, `numbers.json`, `per_view.csv`, one figure. E10's targets go to `results/enhfit/targets/`.
- **Smoke:** `python enhancer_fit.py --scenes buu --out ../results/enhfit/smoke_a4` (git-ignored; a smoke writes its targets inside the smoke folder, never into `targets/`).
- **Threads:** `--threads 4` by default, as A3.
- **Protected** once finished (rule 6, `protected.FINISHED`, the `ask` list).

---

## 6. Steps and timing (Toronto time; revised Sun 16:45; *inferred*)

| When | Step | Who |
|---|---|---|
| Sun about 17:15 | Bart approves sections 3 and 7.4. Log entry "A4/E10 step 0 and predictions" (readings, guesses, section 9, main-code sha256) before any code | Bart, Claude |
| 17:15–18:45 | A4: code, buu smoke, checks | Claude Code |
| 18:45–19:10 | A4: the full run (CPU, 15 to 25 min). E10's wrapper and runner are written meanwhile (code only; nothing runs) | Claude Code |
| about 19:15 | A4 readings, then the **gate** (section 3). If closed: log, protect, stop; A4 goes to future work | |
| 19:15–21:30 | E10: finish the code, sha256 check, passthrough smoke, a 300-step smoke per arm with its re-score, dry run | Claude Code |
| about 21:45 | **Bart launches the batch** with `/run-batch` (manual only). PC must not sleep | Bart |
| overnight | 45 or 60 runs with re-scores, 3.4 to 4.5 h (done about 01:15–02:15) | |
| Mon morning | `e10_analyze.py` (written before launch if time allows), readings, log, `E10_results.md` (with A4's numbers), protect, a Wei update line | Claude Code, Bart |

**If time runs short, drop in this order:** `enhfitrgb`; then `r2idfix`; then shrub (tier 3, after the decision scenes); then E10 altogether (A4 stands alone).

---

## 7. E10: the training pilot (runs only if the gate in section 3 opens)

### 7.1 Design: a wrapper of the unchanged trainer, not a trainer flag

- **`examples/e10_train.py`** (new) imports `simple_trainer_ours` unchanged. It reads its own `--pseudo_target_dir <targets root>` and `--e10_kind {fit, fitrgb, raw, r2idfix_seed0/1/2}` (argparse `parse_known_args`; the scene comes from `--data_dir`) and passes the rest to `tyro` as the trainer does.
- **It refuses to start unless:**
  - the flags match `rung2id`: `--curve_model rung2`, `--rung2_F_init identity`, `--rung3_zones 1`, `--rung2_attach none`, `--rung2_color rgb`, `--dark_branch shared`, no patch size, batch size 1, `--exp_name low`;
  - the data is under `data/LOM_full`;
  - the result folder is inside `results/enhfit/`, and the target folder inside `results/enhfit/targets/` (or a smoke folder).
- **`E10Runner(Runner)`.** After `super().__init__`, it:
  - reads the manifest and checks the scene, the view names against the trainset's order (`parser.image_names[trainset.indices[i]]`), the shapes and the sha256;
  - loads the targets onto the GPU (chair's raw images are about 100 MB in float32);
  - records `pseudo_target_dir` and the manifest's sha256 on `cfg`, so the run's `cfg.json` carries them.
- **The `rung2_forward` override** calls the parent's, so the curve and its loss are unchanged, then replaces only `pixels_enh`:
  - for a table kind, it gathers that view's table at level = round(255 · pixels);
  - for `raw`, it uses that view's T_a;
  - a one-time check confirms the pixels are exact 8-bit levels (max |255 x − round(255 x)| < 1e-4).
- **Then** `T.Runner = E10Runner` and `T.main(cfg)`. `main` builds the runner by name, so training, the in-run diagnostics and the re-score all use the override; all three go through `curve_forward` → `rung2_forward`.
- **Everything sits under `if __name__ == "__main__":`,** because on Windows the DataLoader workers re-import the script.
- **`--e10_passthrough`** (smoke only): loads and checks the targets but keeps the curve's own `pixels_enh` (check 2 in 7.3).
- **Why there:** `curve_forward` is shared with the diagnostics and the re-score, so their pseudo-target scores then describe the fixed targets. That gives a free check (7.3).
- **Everything else stays as `rung2id`:** the curve still trains with L_hist (now unused), and L_low, L_spa, L_enh and their weights are unchanged. So the target is the only difference. This works because F is detached in our default: nothing rendered reaches the pseudo-target anyway.
- **Rule 3:** rule 3 puts new behaviour behind a `Config` flag. Here the trainer is not changed at all, which keeps the baseline reproducible more strictly (Bart, 2026-12-06). A `Config` flag would also have needed `diagnostics.MODEL_DEFAULTS`, `rescore_runs.MODEL_FLAGS` and a guard against `--pseudo_target_dir None` (section 9, finding 6).

### 7.2 Arms and runs

| Variant | Pseudo-target (fixed from step 0) | Runs if |
|---|---|---|
| `enhraw` | raw Zero-DCE output, anchored ("2D first, then 3D") | Q1 "beats" |
| `enhfit` | anchored Zero-DCE fitted through O-R2 (one shared curve + exposure) | Q1 "beats" |
| `r2idfix` | `rung2id`'s own final (10k) pseudo-target of the same seed (control: our target, frozen and trained like the others) | Q1 "beats" |
| `enhfitrgb` | anchored Zero-DCE fitted through O-RGB (three curves + exposure) | Q1 "beats" and Q3 "carries" |
| `rung2id` | the existing runs in `results/rung2/`, seeds 0–2 (read only) | reference |

LOM: buu, chair, sofa and bike first, then shrub; seeds 0–2; 10k steps; root `results/enhfit/`. About 68 min per arm (`rung2id`'s runs: 3.7 to 6.6 min, mean 4.5, *measured*).

### 7.3 Code and checks

- **`examples/e10_runs.py`** (new): the batch.
  - It is resumable as `run_rung0.py` is (STOP file, `runs.csv`, `logs/`).
  - Its root is fixed to `results/enhfit/` (or `smoke_e10`).
  - It has its own variant → target-folder map, because the folder depends on the scene (and, for `r2idfix`, the seed). It passes `--diagnostics` as `run_rung0.py` does.
  - After each run, it re-scores the run through `e10_train.py --rescore_run <run> --ref_depth_run ../results/rung0/<scene>_baseline_seed0 --pseudo_target_dir <from the run's cfg.json>`, plus the model flags from `cfg.json` (`rescore_runs.MODEL_FLAGS`, imported).
  - It refuses a run whose `cfg.json` lacks the target folder or has it null, so the text "None" never reaches a command. A re-score takes seconds (2–5 s inside, *measured*, plus start-up).
- **`examples/e10_analyze.py`** (new): reuses `rung2_ablation`'s helpers (imports only), writes only to `results/enhfit/summary_e10/` (its own guard), and has `--selftest`.
- **Bookkeeping:** `protected.py`, CLAUDE.md and the `ask` list get the new folders once they are finished.

**Checks:**
1. **Main code unchanged:** the sha256 list in the separation note above, before code starts and after the analysis.
2. **Passthrough smoke:** a 300-step buu `rung2id` smoke through `e10_train.py --e10_passthrough`, against the plain trainer's 300-step smoke (same seed). This shows the wrapper itself changes nothing.
   - The curve side must be equal bit for bit: `rung2_state.json`, the curve-loss columns of `loss_log.csv`, and the pseudo-target columns of `diagnostics/pseudo_targets.csv`.
   - The 3DGS side must differ no more than two plain runs differ from each other.
   - *(Corrected 2026-12-06: the first text asked for bit-for-bit stats and checkpoints. That is impossible here: two plain runs with the same seed already diverge from step 1 through GPU nondeterminism (log, first entries; M6b), and earlier regressions in this project compared the curve side bit for bit.)*
3. **Smoke per arm:** 300 steps on buu (git-ignored `smoke_e10`), each re-scored. The new tensor ops (a gather and a power) must run on CUDA; `torch.exp2` is not used.
4. **Target check:** each run's re-scored pseudo-target raw and bm PSNR equal A4's for that target and view within 0.01 dB.
5. **Re-score provenance:** each `rescore/cfg.json` carries its run's `pseudo_target_dir`. A re-score by `rescore_runs.py` lacks it and is refused, since it would score the unused curve.
6. **Fixed targets:** for `enhraw`, `enhfit` and `enhfitrgb`, `rel_l1_pseudo` in `consistency.csv` is identical across seeds within 1e-6, because the targets and the reference depth are both fixed.
7. **Config:** each run's `cfg.json` equals the expected `rung2id` config (`rung2_ablation.EXPECTED_ALL["rung2id"]`), plus the two E10 keys.

### 7.4 Readings (proposed; Bart sets them)

**General rules** as `rung2_ablation.py`: paired by seed; noise = sqrt of the mean of the two arms' seed variances; real beyond 2× noise; pooled = the five-scene mean, checked against pooled without shrub; shrub never decides; raw and bm PSNR side by side; validation (test views) as the re-score computes it.

**Verdict form** (E7's, on LOM only). With the anchor, all arms train on targets at about `rung2id`'s brightness, so raw SSIM and LPIPS compare like with like.
- **Help:** pooled bm PSNR higher or pooled LPIPS lower, beyond 2× noise.
- **Harm signals:** (1) any decision scene's bm PSNR below −2× noise; (2) pooled bm PSNR lower, or pooled SSIM or LPIPS worse, beyond 2× noise.
- **"improves"** if help and no harm; **"mixed"** if both; **"hurts"** if harm without help; **"no effect"** otherwise.

| # | Comparison | What it tests | Claude's guess (low confidence) |
|---|---|---|---|
| **R0** | `r2idfix` − `rung2id` | frozen against evolving, with our own target (A1's early-stopping story) | no effect |
| **R1** | `enhfit` − `rung2id` | idea 1 in renders, as the method would be used | improves |
| **R1b** | `enhfit` − `r2idfix` | idea 1 with frozen-against-evolving removed: both targets fixed, same training, about the same brightness | improves |
| **R2** | `enhfit` − `enhraw` | the shared-curve projection in renders (drift, locality and per-channel colour removed together); consistency itself is measured below | improves |
| **R3** | `enhfitrgb` − `enhfit` (if run) | idea 2 in renders | mixed (chair gains, others pay, as in E5) |

**Reported without a decision:**
- every metric per scene, and bike's hue error;
- **the targets' cross-view inconsistency:** `rel_l1_pseudo` from the re-score's `consistency.csv`, per arm, next to the GT's and `rung2id`'s (buu: 0.082 and 0.055 for `rung2id` and the GT, *measured*). It warps each target into its neighbours with the fixed `rung0` baseline depth, so it depends only on the targets. It is the direct test of the consistency claim;
- the pseudo-target to render link per arm (each arm's pseudo-target bm PSNR against its validation bm PSNR);
- each arm's mean render brightness against m;
- the H1 rule `enhfit` − `detach` (exploratory).

### 7.5 Limits (state them in the results)

- **LOM only**, so the consistency claim is tested where exposure varies little across views. The varying-exposure set needs Zero-DCE run on its gained photos (its weights are public), which is future work.
- **Fixed against evolving targets:** R1 compares targets and also frozen against evolving curves (`rung2id`'s curve is early-stopped at 10k, A1). R1b and R0 separate the two.
- **The anchor** rescales Zero-DCE to our brightness and clips its highlights in bike (about 4%) and shrub (about 17%). R1 and R1b test Zero-DCE's tone shape and colour at our brightness, not Zero-DCE as published.
- **`enhraw` is not the literature's "2D enhancement, then 3DGS" baseline:** our other losses (the dark branch, L_spa, the curve loss) stay on.
- **Three seeds, one enhancer,** and post hoc: a pilot, not a verdict on the method.

---

## 8. For Wei (the next update)

One paragraph: A4's table (anchored and fitted Zero-DCE, SCI and MBLLEN targets against `rung2id`, one and three curves, with the drift index) and, if run, E10's R0 to R3 with the targets' inconsistency, framed as the future-work direction "a learned target fitted through the shared curve".

---

## 9. Step 0: the plan checked against the code (Claude Code, 2026-12-06)

Read-only. The first draft's text is replaced above; this section records what changed and why. Line numbers are as of commit `1d16a0a`.

| # | Finding | In the code | Folded into |
|---|---|---|---|
| 1 | Zero-DCE's output is too dark, not too bright (means 0.17–0.38 against the GT's 0.36–0.54). A dark target confounds E10: raw SSIM and LPIPS in the harm signals, and L_spa's implied brightness of about 0.5 | `diagnostics._score_val` (raw `ssim`, `lpips`); `simple_trainer_ours.py:807` (`con_degree`) | 1.1 (anchoring), 4, 7.4 |
| 2 | Q1's "ceiling" is not strict: O-R2(GT) bounds O-R2(T) in pooled raw MSE, not in the per-view mean of bm PSNR (raw Zero-DCE in chair already exceeds it) | `diagnostics.psnr_gt_mean` (one scalar per view) | 3 (why) |
| 3 | Q2a does not test consistency: Zero-DCE is a per-pixel curve, so the projection removes locality and colour too | (method) | 3 (Q2a, Q2b), 1.4, 7.4 |
| 4 | O-WB cannot go through `fit_class` and `optimise` as they are: `fit_class` builds the base `Oracle`, Adam gets only `theta` and `s`, and the base `mse` uses grey statistics | `oracle_budget.py:317`, `:268`, `:245-247` | 1.2 |
| 5 | Float32 targets as `.npy` would be committed (`.npy` is not git-ignored, `.npz` is) and would total about 1.1 GB | `.gitignore:23` | 1.5 |
| 6 | `rescore_runs.py` rebuilds a run only from `MODEL_FLAGS`, so with a trainer flag it would score the unused curve. Adding the flag there passes `--pseudo_target_dir None` for default runs, and needs `diagnostics.MODEL_DEFAULTS` too (asserted at import) | `rescore_runs.py:35`, `:86-88`; `simple_trainer_ours.py:240` | 7.1 (wrapper), 7.3 (`e10_runs.py`, checks 4, 5) |
| 7 | `run_rung0.py`'s variants are fixed flag lists, but the target folder depends on the scene (and seed) | `run_rung0.py:61`, `:169-173` | 7.3 (`e10_runs.py`) |
| 8 | `load_aligned` does not check the shape, and `oracle_budget.guard` only allows `results/oracle/` | `oracle_budget.py:106-121`, `:97-102` | 2, 5 |
| 9 | Q4's denominator can be near 0 on an enhancer target | (reading) | 3 |
| 10 | *(After approval, from the buu smoke, 2026-12-06.)* The power anchor T^γ (γ = 0.57 in buu) flattened Zero-DCE's contrast: raw 26.97 → 20.93 dB bm, O-R2 27.96 → 20.93 dB (`rung2id` 27.57). A linear gain to the same mean keeps 26.97 with nothing clipped. Bart chose the linear anchor before the full run | `enhancer_fit.py` smoke (`results/enhfit/smoke_a4/`, git-ignored) | 1.1, 1.5, 3, 4, 7.5; log "A4: anchor made linear" |
| 11 | *(Same smoke.)* One reported fit (MBLLEN, anchored O-R2) missed the convergence check (6.6e-6 against 1e-6), and the first code marked every reading "not testable". Now a check blocks only the readings it touches, the gate still needs every check, and an unconverged fit gets up to 3 more L-BFGS passes (fits that converge, such as A3's, are untouched) | `enhancer_fit.py` `scene_ok`, `polish` | 2 |

**Checked and correct:**
- Every A3 number quoted matches `results/oracle/summary/tables.md`.
- The level-statistics fits are exact for any target with these four classes.
- `load_set` uses the trainer's own `Dataset`, so view k is the trainset index the training loop and `Diagnostics._view` use.
- The enhancer images are 375 × 500 like `low/` and exist for every training view.
- The swap in `rung2_forward` reaches the training loss, the in-run diagnostics and the re-score. With `--rung2_attach none` the curve loss touches only curve parameters.
- `psnr_gt_mean` scales by one scalar, so white balance is not absorbed and Q3–Q5 mean what they say.
- The re-score's internal time is 2–5 s per run, and `rung2id` training is 3.7–6.6 min per run (both *measured*).
