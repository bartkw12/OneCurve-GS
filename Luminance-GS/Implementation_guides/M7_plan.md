# M7: the freeze record, the final tables and figures, and the repo wrap-up

Written 2026-12-07 (evening, Eastern) for Bart, as a plan for Claude Code on his PC. Draft for Bart's review: not in the repo, nothing changed yet. Audited against `main` at commit `4193c63` (2026-12-07 11:05), the latest push. Anything only on Bart's PC (uncommitted files, `wei_drafts/`, checkpoints, videos, data) was not visible to the audit.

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
- **Writes** each table as Markdown, CSV (pastes into Word) and LaTeX (booktabs):
  - **T1, main results:** official, `detach`, `rung2`, `rung2id` on LOM, the ±1 and ±2 varying sets and `over_exp`. Raw PSNR, bm PSNR, SSIM, LPIPS (mean ± sd over seeds; per scene and pooled), curve parameters and minutes per run.
  - **T2, scorecard:** H1, H1b, H1-over, H2 (and its ±2 replication), H2b(a) and (b), H3, H4, H4b, H4c, E7, E8 R1, E9 I, old H3. Each with its effect, ×noise, verdict, the logged prediction and whether it matched. Exploratory rows labelled.
  - **T3, ablations on the `rung2id` base:** no prior, attached s_k, luminance (E5), mix (E7), Rung 3, Rung 3b (the 2×2), 50k steps (E8).
  - **T4, future work:** A3's oracle budget, A4's Q1–Q3 and E10's R0–R3.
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
