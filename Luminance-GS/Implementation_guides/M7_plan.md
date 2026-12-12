# M7: the freeze record, the final tables and figures, and the repo wrap-up

Written 2026-12-07 (evening, Eastern) for Bart, as a plan for Claude Code on his PC. Draft for Bart's review: not in the repo, nothing changed yet. Audited against `main` at commit `4193c63` (2026-12-07 11:05), the latest push. Anything only on Bart's PC (uncommitted files, `wei_drafts/`, checkpoints, videos, data) was not visible to the audit.

**Status (2026-12-08): reviewed against the code in Claude Code and revised; Bart approved the revised plan the same day.**
- Section 7 holds the review (14 findings) and the revised steps 0–9. Where they differ from sections 3–6, section 7 wins. Sections 1–6 are the 7 Dec draft, with the corrections marked inline.
- Bart's additions: an archive branch, a gitignored `archive/` folder, a research-grade README with a hero GIF and a viewer clip, an account of how Claude Code was used, and a GitHub Release of the 20 seed-0 checkpoints.
- **Steps 0–3 done (2026-12-08; log "Experiments frozen" and "M7 steps 2–3"):**
  - branch `final_archive` and annotated tag `v2.0` at `ca1bd09` (`c91a8e1` plus this draft), with `main` never left;
  - the freeze record;
  - `environment/`;
  - the 9 reproduction JSONs restored to `results/reproduction/`;
  - the deprecated files moved to `archive/`.
- **Correction to the review:** two CUDA toolkits are present (the env's 11.7, and a system 11.3). Which one built gsplat was not recorded.
- **2026-12-09 (Bart; log "Project named OneCurve-GS"):**
  - The project is named **OneCurve-GS**. The README title block is the animated logo (`docs/assets/brand/`), followed by the hero before/after GIF.
  - The pipeline figures (finding 9) arrived as standalone explainers frozen at M3, now in `docs/explainers/`. They are not README figures.
  - Step 7a adds new README figures:
    - a method diagram;
    - a data-driven "many curves → one curve" figure, drawn from the runs' saved `curves_step10000.npz`.
  - LOM's terms were checked (log): none are stated beyond a citation request.
- **Step 4 done (2026-12-09; log "M7 step 4"):** `examples/final_tables.py` → `results/final_tables/`.
  - Tables and figures: T1, T2 (42 readings), T3a–c, T4a–d, the index, README blocks, F_score, F_hue and F_params.
  - Checks: coverage (360 runs), 2,404 cross-summary comparisons with max |Δ| 0, the source map, the selftest, and a byte-identical rerun.
  - **Two changes from the plan:**
    - F_params shows only the four core models, LOM next to ±1 (a first version with every `rung2id`-base variant was unreadable);
    - the folder is protected after Bart's review, not at once. Bart reviewed it, and it has been protected since 2026-12-09.
- **Step 5 done (2026-12-09; log "M7 step 5"):** `examples/report_figures.py`.
  - The proposed set is F01–F21, 21 figures with 3 PDFs. Each copy's sha256 equals its source's.
  - The index is `results/final_figures/report_figures.md`, with each figure's source, what it shows, its caption limits and its results doc, plus the A-list (25 appendix figures).
  - **Change from the plan:** the copies go to the git-ignored `results/final_figures/report/`. That is 12 MB, plus 29 MB for the appendix, of files already tracked at their sources. Only the index is tracked.
  - Bart's pipeline explainers are listed, not copied: the report's method figure comes from step 7a's diagram.
- **Step 9 done (2026-12-09; log "M7 step 9"):**
  - `wei_drafts/wei_update_2026-12-09.md` (local; Bart sends it);
  - `docs/report_outline.md`;
  - `report/references.bib` (25 entries, to be checked in Zotero).
- **Step 6 done (2026-12-09; log "M7 step 6"):** `examples/readme_media.py`.
  - **Hero:** two layouts in `docs/assets/`, `hero_bike_side` (960 px, 2.45 MB) and `hero_bike_wipe` (499 px, 1.55 MB). The README picks one.
  - **Also:** `compare_bike` (720 px, 5.68 MB) and `viewer_bike` (4.43 MB), each also as MP4.
  - **Changes from the plan:**
    - animated WebP instead of GIF: at this content, GIF was 2–7× too large;
    - both hero layouts are kept;
    - the dark side is the model's dark render at ×1, labelled "as captured", with no gain.
- **Step 7b done (2026-12-09; log "M7 step 7b"):** `examples/paths.py`, plus one-line uses in 9 scripts (finding 12).
  - **Changes from the plan:**
    - recorded paths are always mapped onto the running clone, not only when missing. A clone on this PC would otherwise read back into the original repo;
    - `rung2_headstart`, `e10_analyze` and `rung2_ablation` (its pinned preview hashes against CRLF/LF checkouts) were also covered.
  - **Verified:**
    - on this PC: 0 of 4,189 recorded paths map differently; the final tables rebuild byte-identical; the H3, M6b and E7 summaries rebuild equal; `render_3d --check_png` passes;
    - in a fresh clone: without the fix, check 1 fails, which reproduces finding 12; with it, the tables and summaries rebuild equal, the M6b mode passes with an LF-only preview, and a 300-step `rung2id` smoke trains.
- **Step 7a done (2026-12-09; log "M7 step 7a"):** the README and its docs.
  - **The README:** in the plan's section 3 structure, with the animated logo, the side-by-side hero and the generated blocks.
  - **New figures:** `method_*.svg` and `curves_bike_*.svg`.
  - **Files:** `LICENSE`, `NOTICE` and the two header comments; `CITATION.cff`; `docs/upstream_README.md`, `ai_assisted_workflow.md`; `Implementation_guides/README.md`, `A3_results.md`, `A4plus_results.md`; `results/README.md`; the inner README's pointer; the `experiment_protocol.md` table; the A4 status line.
  - **Left for Bart:** the names in `NOTICE`, `CITATION.cff` and the README; the repository rename, About text and topics, and the social preview; a look at the page on GitHub after the push.
- **Step 8 prepared (2026-12-10; log "M7 step 8"):**
  - **Release:** `examples/download_pretrained.py` (stdlib; the 20 sizes and sha256s pinned), `docs/release_notes_v2.0.md`, and the 21 upload files staged in the git-ignored `release_assets/v2.0/`.
    - Checked in a fresh clone from the staged files: all 20 placed, and `render_3d.py --score` reproduces every recorded seed-0 score exactly. Every failure path is caught.
  - **Backup:** `examples/backup_untracked.py`. The manifest (`archive/backup_manifest.csv`) holds 34,191 files and 65.11 GB.
    - Copy, verify and a bundle restore were tested on one data folder.
  - **Changes from the plan:**
    - The backup takes every file git does not track, not a hand-made list. That adds the per-run diagnostics, renders and logs, about 8.7 GB.
    - It keeps only each run's last checkpoint, and adds a git bundle of every branch and tag.
  - **Open:**
    - Bart publishes the Release and runs `--check_release --all`.
    - The copy and verify (*estimated* 35–45 min) wait for a destination and his go-ahead.
- **Step 8 done (2026-12-11; log "M7 step 8 done"):**
  - Bart published the Release, and the repository is renamed `OneCurve-GS`.
  - A light check replaced `--check_release --all`: GitHub's sha256 for all 21 files, plus one checkpoint downloaded under the new name. Both match.
  - Everything stays under Apache-2.0, with a "please cite" line in the notes.
  - **The backup is skipped (Bart).** GitHub holds what the report needs.

## 1. What M7 is

- **Definition** (proposal deck, slide 24, and `M5_plan.md` section 8): "**Experiments freeze**: final tables and figures; report writing follows." Nothing new is run after the freeze.
- **Date:** the freeze moved to Mon 7 Dec (log, "M6b step 0", 2026-12-01). The last experiment, E10, finished on 7 Dec ("E10 results; A4/E10 done": "Next: none before the freeze (today)").
- **The report** is due as a PDF on Fri 18 Dec. Format is flexible but should be as detailed as possible.
- **So M7 is four things:** record the freeze, build the final tables, choose and finish the figures, and leave the repo reproducible. It ends when report writing can start from M7's outputs alone.

## 2. Where things stand (*measured* from the repo)

- Every planned milestone and extra is done and reported: Rung 0 and 0.5, M1–M3, M5, E5, M6, A2, M6b, A3, E7, E8, E9, V1 (a, c, d), A4 and E10. Every plan's status line says done, apart from `M6_rung3_plan.md` (still "design settled").
- **Runs:** 675 rows in the 10 batch roots' `runs.csv`, all `ok`, 94.7 GPU-hours in all. Plus 9 early reproduction runs at the `results/` root. One E8 run (`buu_detach_seed0`, 50k) diverged to NaN and is already handled as R2-PH.
- **Outputs:** about 30 summary folders, each with `tables.md` and `numbers.json`, all protected (rule 6, `protected.FINISHED`). Per-run numbers are in `<run>/rescore/val_summary.json`.
- **Report wording already written:** "What the final report says" sections in `M5_results.md`, `E5_results.md`, `M6_results.md`, `M6b_results.md`, `E7_results.md`, `E8_results.md`, `E9_results.md` and `E10_results.md` (future work). The older reports (`Rung0_results.md`, `Rung0.5_results.md`, `M1_vexp_results.md`, `Rung2_results.md`) have "Short answers" instead. A3 has no results doc: its numbers are in `results/oracle/summary/tables.md` and the log.
- **Figures already made:** V1's stills, keyframe sheets, videos and Gaussian scatter (`results/final_figures/`, with suggested picks in `V1_figures.md`), and 58 analysis figures in the summary folders (curves, s_k recovery, leak, the 2×2s, the dose response, the oracle budget).

## 3. What still needs doing (the audit)

| # | Item | Why | Effort |
|---|---|---|---|
| 1 | **Freeze record:** check `git status` on the PC, push anything left; a log entry "Experiments frozen" (commit, run count, GPU-hours, verdict list, "nothing new after this"); a git tag such as `freeze-2026-12-07` | No freeze entry or tag exists. The tag lets the report cite one commit | 30 min |
| 2 | **Final tables** (`final_tables.py`, new, read-only → `results/final_tables/`) | The numbers are spread over about 30 summaries with different layouts. The report needs a few consolidated tables, with no number retyped by hand | 3–4 h |
| 3 | **Hypothesis scorecard** (a table and one figure): every pre-registered reading, its effect in units of seed noise, the verdict and the logged prediction | The clearest one-page summary of the project; it does not exist yet | in item 2 |
| 4 | **Report figure set** (`results/final_figures/report/`, copies plus a manifest with source paths and caption limits) | Picks from V1 and the summaries, plus the two pipeline diagrams that so far exist only in the project's interview folder | 2 h |
| 5 | **Top-level `README.md`** | It is still the upstream authors' README, ending with "Finishing up Rung 3 at the moment". A marker or examiner opening the repo sees nothing of this project | 2 h |
| 6 | **Environment capture** (`conda env export`, `pip freeze`, torch, CUDA, driver, GPU) | `requirements.txt` does not pin torch or gsplat, and there is no env file | 15 min |
| 7 | **Doc status fixes:** `CLAUDE.md` (Rung 2 row still "Core, in progress"; H1's "Overexposure in H1: pending Wei", settled by M5's decision to report it as a limitation; add M7); `M6_rung3_plan.md` status line; `docs/experiment_protocol.md` (stops at 25 Nov: no M6, M6b, E7–E10 roots or variant names) | So the repo's own docs agree with the log at the freeze | 1 h |
| 8 | **Back up what git does not hold:** checkpoints (`*.pt`), videos, `data/LOM_vexp*`, `examples_e8/`, `wei_drafts/` | Re-rendering a figure later needs the seed-0 checkpoints of V1's 8 models at least | 20 min |
| 9 | **Wei update** for A4 and E10 plus the freeze | The last draft (`wei_update_2026-12-06.md`) covered M6b to V1 | 30 min |
| 10 | **Report outline** mapping each section to its source docs, tables and figures | Lets writing start on day one with every number traceable | 1–2 h |

**Optional, low value:**
- A short `A3_results.md`, so every experiment has a results doc (30 min). The report can cite `results/oracle/summary/tables.md` instead.
- The 9 early reproduction runs and 4 smoke folders at the `results/` root (`buu_low`, `chair_low_run2`, `buu_smoke2`, ...). The runs back `reproduction/average_results.md`. Recommended: leave them where they are and describe them in the README. Moving them is cosmetic.
- `docs/Luminance_GS_Research_Project_Explained.md` stops at M2 ("M2 (in progress)"). Recommended: a one-line note at the top that it is frozen at M2, rather than an update; the report replaces it.

## 4. Steps, in order

Rules for all steps: no training and no new experiment; nothing written into a protected folder; new outputs only in new folders; a log entry per step (`/log-experiment`); Bart commits (rule 1).

### Step 1: freeze record (Tue 8 Dec, first thing)
1. `git status` on the PC. Commit and push anything left from E10.
2. Log entry "Experiments frozen": the commit, 675 runs and 94.7 GPU-hours (from `runs.csv`, recomputed on the PC), the verdict list (from `CLAUDE.md`'s goal list), and that M7 adds tables, figures and docs only.
3. Bart tags the commit (`git tag freeze-2026-12-07`, then `git push origin freeze-2026-12-07`).

### Step 2: environment capture
`conda env export -n luminancegs > environment/luminancegs.yml`, `pip freeze > environment/pip_freeze.txt`, and `nvidia-smi`, torch, CUDA and gsplat versions into `environment/system.md`. Before committing, check the export for personal paths (the Windows user name in a `prefix:` line) and drop that line.

### Step 3: final tables (`examples/final_tables.py`, new, CPU)
- **Reads** per-run `rescore/val_summary.json` and `stats/val_step9999.json`, each root's `runs.csv`, and the summaries' `numbers.json`. It imports `protected.py` and refuses to write anywhere but `results/final_tables/`.
  - *Corrected 2026-12-08 (finding 4):* `stats/val_step9999.json` is the 10k in-run eval, and E8's runs end at 49,999. Metrics come from `rescore/val_summary.json` (the final checkpoint, `ckpt_49999` for E8), and `num_GS` from the last `stats/val_step*.json`.
- **Writes** each table as Markdown, CSV (pastes into Word) and LaTeX (booktabs):
  - **T1, main results:** official, `detach`, `rung2`, `rung2id` on LOM, the ±1 and ±2 varying sets and `over_exp`. Raw PSNR, bm PSNR, SSIM, LPIPS (mean ± sd over seeds; per scene and pooled), curve parameters and minutes per run.
  - **T2, scorecard:** H1, H1b, H1-over, H2 (and its ±2 replication), H2b(a) and (b), H3, H4, H4b, H4c, E7, E8 R1, E9 I, old H3. Each with its effect, ×noise, verdict, the logged prediction and whether it matched. Exploratory rows labelled.
  - **T3, ablations on the `rung2id` base:** no prior, attached s_k, luminance (E5), mix (E7), Rung 3, Rung 3b (the 2×2), 50k steps (E8).
  - **T4, future work:** A3's oracle budget, A4's Q1–Q3 and E10's R0–R3.
  - *Corrected 2026-12-08:*
    - **T1** uses seeds 0–2 for every model (`rung2id`'s seeds 3–5 appear only in T2's H1b row), and its official ±2 cells read "not run": E9 ran no `baseline` (findings 5 and 6).
    - **T2** also holds E5's adoption rule, A3's P1–P5, A4's Q1–Q3, E10's R0–R3 and A4+'s S1, in three classes: confirmatory, pre-registered exploratory, post hoc (finding 7). Since `decisions` in `numbers.json` are free text, T2 reads each effect through an explicit source map and checks each verdict by string match (finding 8).
    - **T3** is split by base, since `rung2noprior` (E4) and `rung2att` (E2/H3) ran with `rung2_F_init: cdf` (finding 3):
      - T3a, on `rung2`: no prior, attached s_k;
      - T3b, on `rung2id`: luminance (E5), mix (E7), Rung 3, and M6b's 2×2;
      - T3c, budget: 50k steps (E8, with R2-PH).
    - **T4** adds A4+ step 1 (IAT, LLVE, RetinexNet; `results/enhfit/summary_more/`) and bike's hue (finding 1).
- **Built-in checks** (the script stops if one fails):
  - every cell equals the value in the summary that first reported it (a tolerance of 1e-9 in the stored numbers);
  - where the same cell appears in several summaries (for example `rung2id` on LOM in `summary_headstart_seeds012`, `summary_e5`, `summary_e7` and `summary_e10`), all copies agree;
  - every verdict string matches the one in `CLAUDE.md` and the results docs.
- **Figure F-score:** one forest plot of T2 (effect / noise, with the ±2 band), with `dataviz` conventions, into `results/final_tables/figures/`.

### Step 4: report figure set (`results/final_figures/report/`)
- Copies, not new renders, plus `figures.md` listing for each figure its source path, what it shows and the caption limits from `V1_figures.md`.
- **Proposed set** (Bart chooses; V1's picks were fixed by the plan, not by looking):
  1. Pipeline before and after (`pipeline_before_official.png`, `pipeline_after_rung2.png`, from the project's `interview/pipeline_figures/`).
  2. Rung 0 motivation: `rung0/summary/figures/q1_curve_shapes.png` and the per-view-curve or PC1-vs-brightness figure from the proposal.
  3. The learned model: `rung2/summary_rung2id/figures/fig6_curves.png` and `vexp2/summary/figures/s_recovery_seed0.png`.
  4. H2: `vexp2/summary/figures/dose_response_pooled.png` (E9's suggested main figure).
  5. Rung 3: `rung3b/summary/figures/two_by_two_bm_psnr.png` and `lit_shadow_ratio_m6b.png`.
  6. Qualitative: `v1a/main_bike_val0000.png` and `main_buu_val0000.png`; `v1c/gaussians_all_scenes.png` with `bike_rung2id_P1_keyframes.png`.
  7. Future work: `oracle/summary/figures/oracle_budget_bm_psnr.png` and `enhfit/summary/figures/enhfit_bm_psnr.png`.
  8. The scorecard forest plot from step 3.
- Appendix: the remaining V1a stills and the per-scene dose response.

### Step 5: README, docs and backup
- **Top-level `README.md`, rewritten:** what this fork is and the research question; the headline results (from T2); setup (the env files of step 2); data (the LOM download, `build_vexp.py` for the ±1 and ±2 sets); one line per experiment with its command and output folder; protected folders; the upstream README and citations kept below or linked.
- **Doc fixes:** item 7 of section 3. Mark M7 done in `CLAUDE.md`'s table when step 6 is done.
- **Backup:** copy checkpoints, videos, the varying-exposure data, `examples_e8/` and `wei_drafts/` to an external drive or cloud folder. List what was copied in the log.

### Step 6: Wei update and report outline
- Draft the Wei update (A4, E10, the freeze, the report plan) in `wei_drafts/`. Bart sends it.
- `docs/report_outline.md`: sections (abstract, introduction, background, method, experiments per hypothesis, negative results, limitations, future work), each with its source doc, table and figure.

## 5. Decisions for Bart

1. **Table format:** Markdown, CSV and LaTeX all at once (recommended), or only the one you will write in. Are you writing the report in LaTeX (Overleaf) or Word?
2. **T1's columns:** the four core models (recommended), or also `rung2idmix` and `enhfit` as labelled exploratory rows.
3. **Early folders at the `results/` root:** leave and describe (recommended) or move under `results/reproduction/`.
4. **Explainer doc:** a one-line "frozen at M2" note (recommended) or a full update.

## 6. Schedule (Eastern time)

| When | What |
|---|---|
| Tue 8 Dec, morning | Steps 1 and 2 |
| Tue 8 Dec, afternoon | Step 3 (final tables and the scorecard) |
| Wed 9 Dec | Steps 4, 5 and 6. M7 done by Wed evening |
| Thu 10 – Wed 16 Dec | Report writing |
| Thu 17 Dec | Proofread, export the PDF |
| Fri 18 Dec | Submit |

This leaves about seven days for writing. If M7 runs late, drop in this order: the optional items, the outline (write straight from the results docs), the README rewrite down to a short project section at the top.

## 7. Review against the code, and the revised steps (2026-12-08)

The review was read-only, in Claude Code on Bart's PC. Bart approved the revised steps the same day. Every number below is *measured*.

### 7.1 Decisions (Bart, 2026-12-08)

- **Report:** drafted in Word, finished in LaTeX. Each table therefore comes as HTML (open it in a browser and paste into Word; pandoc is not installed) and as LaTeX (booktabs), plus Markdown and CSV. This answers section 5, decision 1.
- **README hero:**
  - At the top, a new rendered before/after GIF: bike `rung2id`, the dark render at its true brightness next to the enhanced render, on V1's camera path.
  - Lower down, Bart's OBS recording of the interactive web viewer.
- **`archive/`** (gitignored, local): deprecated files only, namely the explainer doc and the 13 early folders at the `results/` root. `Implementation_guides/` and every summary stay on `main`. This replaces section 5's decisions 3 and 4.
- **Visibility:** the repo goes public. A GitHub Release carries the 20 seed-0 checkpoints of the four main models.
- **Pipeline figures:** Bart supplies the two diagrams; they are not on this PC.
- **T1's columns:** the four core models; `rung2idmix` and `enhfit` go in T3 and T4. This answers section 5, decision 2.

### 7.2 What holds

- 675 rows in the 10 roots' `runs.csv`, all `ok`, 94.66 GPU-hours.
- The 9 seed-42 reproduction runs and 4 smoke folders at the `results/` root. Their `stats/val_step9999.json` match `average_results.md` to 4 decimals.
- 58 analysis figures, and all 12 figure paths in step 4.
- `requirements.txt` pins neither torch nor gsplat.
- CLAUDE.md still says "Core, in progress" and "pending Wei", and `docs/experiment_protocol.md` stops at 25 Nov.

### 7.3 Findings

| # | Finding | Fix |
|---|---|---|
| 1 | The audit commit `4193c63` is 7 commits behind `c91a8e1`. A4+ step 1 (7 Dec, CPU, `results/enhfit/summary_more/`) is missing everywhere | Add A4+ to the freeze entry, T2, T4 and the outline |
| 2 | `M6_rung3_plan.md`'s status line was already fixed in `c91a8e1` | Drop it from item 7 |
| 3 | T3's base is wrong for 2 rows: `rung2noprior` (E4) and `rung2att` (E2/H3) ran with `rung2_F_init: cdf` (their `cfg.json`) | Split T3 by base (`rung2` and `rung2id`) |
| 4 | `stats/val_step9999.json` is the 10k in-run eval. E8's runs end at 49,999, and their re-score used `ckpt_49999` | Metrics from `rescore/val_summary.json`; `num_GS` from the last `stats/val_step*.json` |
| 5 | ±2 (E9) has no `baseline` runs | T1's official ±2 cells read "not run" |
| 6 | `rung2id` on LOM exists for seeds 0–5 (`rung2/` 0–2, `h1b/` 3–5) | T1 uses seeds 0–2; seeds 3–5 only in T2's H1b row |
| 7 | The scorecard leaves out pre-registered readings: E5's adoption rule, A3's P1–P5, A4's Q1–Q3, E10's R0–R3, A4+'s S1 | Add them, in three classes: confirmatory, pre-registered exploratory, post hoc |
| 8 | In `numbers.json`, `decisions` holds free Markdown strings; only `effects` is structured (`diff`, `noise`, `x_noise`, `real`, `n`) | An explicit source map for T2; verdicts checked by string match |
| 9 | The pipeline PNGs are not on this PC (searched the research folder, Documents, Downloads, Desktop, OneDrive) | Bart adds them to `docs/assets/` |
| 10 | `results/reproduction/average_results.md` says the per-run JSONs are "in this folder", but only 4 files are there | Copy the 9 JSONs in under the names it gives; log the discrepancy (rule 8) |
| 11 | `wei_update_2026-12-07.md` already covers A4 and E10 | The next update covers A4+, the freeze and the report plan |
| 12 | Every run's `cfg.json` stores absolute paths (`data_dir`, and `ref_depth_run` in the re-score). `vexp_analyze.as_path` compares them with the clone's own paths, so on another machine every run fails the analysis scripts' config checks, and `render_3d.py`/`final_figures.py` cannot find the data | Step 7b: fall back to this clone's `Luminance-GS/data|results` when a recorded path is missing. On this PC the behaviour is unchanged |
| 13 | 41 folders hold `tables.md` and `numbers.json` (33 summaries, 8 previews or replays), not "about 30" | Cosmetic |
| 14 | The figure set has no H1 figure, no H2 2×2 or leak figure, no Rung 0.5 factorial, and no bike-hue figure | Added in step 5 |

### 7.4 Revised steps

Section 4's rules hold for every step: no training and no new experiment; nothing written into a protected folder; a log entry per step; Bart commits and pushes.

0. **Archive branch and tag (done 2026-12-08):**
   - Created `final_archive` and `v2.0` at `ca1bd09`, without a checkout. They mirror the `archive` branch and `v1.0` tag at `970b1b1` (the pre-research reproduction).
   - Bart pushes both. Optional: lock the branch on GitHub.
1. **Freeze record:**
   - A log entry "Experiments frozen", with the verdict list, A4+ step 1 as the last item, and A4+ steps 2–6 deferred.
   - `.gitignore` gains `archive/` and `.vscode/`.
   - This section added.
2. **Environment capture → `environment/`:**
   - `luminancegs_windows.yml` (`conda env export --no-builds`, `prefix:` line removed);
   - `pip_freeze_windows.txt` (the local gsplat path replaced by the v1.0.0 tag);
   - `system.md` (OS, GPU, driver, Python, torch with its CUDA and cuDNN, nvcc, gsplat, nerfview, viser, numpy, ffmpeg).
3. **Archive folder and reproduction fix:**
   - Copy the 9 reproduction JSONs into `results/reproduction/`.
   - Move the explainer doc and the 13 early folders (and the ignored `smoke_viewer/`) to `archive/`, with a local `archive/README.md`.
   - Update the pointers in CLAUDE.md and `docs/curve_estimation.md`. Old log entries and plans keep theirs (rule 4); they resolve in `final_archive`.
4. **Final tables** (`examples/final_tables.py`): as in section 4, step 3, with the corrections marked there.
   - **Outputs:** Markdown, CSV, HTML and LaTeX per table, plus README blocks.
   - **Checks:** coverage (15 of 15 runs per T1 cell); cross-summary agreement (≤ 1e-9); the T2 source map and verdict strings; a `--selftest` that must fail; and `--check_readme`.
   - **Figures:** F-score (forest plot), F-hue (bike's hue per variant) and F-params (parameters against bm PSNR).
   - Protected when done.
5. **Report figure set** (`examples/report_figures.py`, copies plus `figures.md` with sha256 and caption limits): section 4, step 4's list, plus:
   - `rung2/summary/figures/fig1_H1_lom.png` and `summary_rung2id/figures/fig1_H1_lom.png`;
   - `rung2/summary/figures/fig2_2x2_interaction.png` and `fig3_leak.png`;
   - `rung0/summary_rung05/figures/factorial_effects.png`;
   - `bike_compare_P1_keyframes.png`;
   - step 4's three figures.
6. **Hero media:**
   - **Rendered GIF** (`examples/readme_media.py`; imports `render_3d.py` unchanged, with sha256 checked before and after; about 2 min of GPU): bike `rung2id` seed 0 on P1, dark ×1 next to the enhanced render → `docs/assets/hero_bike.gif` (about 8 MB at most).
   - **Comparison GIF:** `docs/assets/compare_bike.gif`, from V1's `bike_compare_P1.mp4`.
   - **Viewer clip:** Bart records it with OBS (V1d's command), and it becomes `docs/assets/viewer_bike.gif`.
7. **README and docs:**
   - **7a:** the README, in the Papers with Code template's structure: hero, TL;DR, findings, method, results, the interactive viewer, quick start, reproduce every experiment, repo map, research practice, how AI was used, limitations, citation, licence. Alongside it:
     - `docs/upstream_README.md`, `CITATION.cff` and a root `LICENSE` (a copy of Apache-2.0, for Bart to confirm);
     - `docs/ai_assisted_workflow.md`, `Implementation_guides/README.md` (an index) and `results/README.md`;
     - `A3_results.md` and `A4plus_results.md`;
     - CLAUDE.md, `experiment_protocol.md` and A4 plan status fixes.
   - **7b:** the portability fix of finding 12, through a new `examples/paths.py`, verified by a fresh-clone test.
8. **Release and backup:**
   - Release `v2.0`, which Bart publishes after checking LOM's terms: the 20 seed-0 `ckpt_9999.pt` (1.31 GB, at most 232 MB each; they hold only `step` and the splats), with `SHA256SUMS.txt` and `examples/download_pretrained.py`.
   - External backup: data 0.3 GB; MP4s 2.4 GB; the final checkpoint per run 53.8 GB (105.8 GB for all); `examples_e8/`, `wei_drafts/` and `archive/`. Each copy has a sha256 manifest.
9. **Wei update and report outline:**
   - A Wei update (A4+, the freeze, the report plan, the repo link).
   - `docs/report_outline.md` (section → claims → source doc, table, figure), including an AI-use statement that matches the README and ECE 701's policy.
   - Optional: `report/references.bib`.

### 7.5 Revised schedule (Eastern time)

| When | What |
|---|---|
| Tue 8 Dec, evening | Steps 0–3 |
| Wed 9 Dec | Steps 4 and 5 |
| Thu 10 Dec | Step 9 in the morning, then writing starts; steps 6 and 7b alongside |
| Fri 11 Dec | Steps 7a and 8 alongside the writing |
| Sat 12 – Wed 16 Dec | Writing in Word; Bart publishes the `v2.0` Release |
| Thu 17 Dec | LaTeX (tables `\input` from the `.tex` files, figures as PDF), proofread, export the PDF |
| Fri 18 Dec | Submit; tag `v3.0` on the final commit, with a Release carrying the PDF |

If late, drop in this order: `compare_bike.gif`, the A3/A4+ results docs, `references.bib`, the long AI doc (the README section stays), the fresh-clone test (7b's fix stays).
