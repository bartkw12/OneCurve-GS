# Research log

An append-only record of what was done in this project, why, and what came out of it. It is the source for the final ECE 701 report, so each entry should still make sense months later without the chat history or the run folders.

**Rules**

- Add new entries at the bottom. Never rewrite or delete an old entry. If one turns out to be wrong, add a new entry that corrects it and names the date of the old one.
- Write one entry per experiment, batch, code change that affects runs, or decision.
- Numbers come from files, and the entry names the file. Mark interpretations as *inferred*. Unknown values are written "pending", never guessed.
- Record enough to reproduce: branch, commit (and whether there were uncommitted changes), command, seeds, steps, and any environment change.
- The `/log-experiment` skill writes entries in this format.

## Entry template

```markdown
### YYYY-MM-DD: <short title>

- **Rung / type:** Rung N · experiment | code | decision | setup
- **Why:** the question or motivation, in one or two sentences.
- **What was done:** the change, runs or analysis.
- **Reproduce:** branch `...`, commit `abc1234` (clean or with uncommitted changes), command(s), scenes, seeds, steps.
- **Results:** key numbers as mean ± std over seeds, each with its source path. Figures by path.
- **Takeaway:** what it means. Mark interpretations *inferred*.
- **Next:** the follow-up or decision this leads to.
```

---

## Entries

Entries up to 2026-10-23 were backfilled from git history, the run folders and the project discussions when this log was created.

### 2026-09-16: Cloned the official Luminance-GS code

- **Rung / type:** setup
- **Why:** the project extends Luminance-GS, so the authors' implementation is the baseline.
- **What was done:** cloned `https://github.com/cuiziteng/Luminance-GS` and set up the environment on Bart's Windows PC.
- **Reproduce:** conda env `luminancegs`, gsplat 1.0.0 (`pip install git+https://github.com/nerfstudio-project/gsplat@v1.0.0`), numpy < 2, one NVIDIA GPU. PyTorch and CUDA versions: pending (record them with `python -c "import torch; print(torch.__version__, torch.version.cuda)"`).
- **Results:** none.
- **Next:** reproduce the paper's LOM low-light numbers.

### 2026-10-17: Reproduced the LOM low-light baseline (buu, chair, sofa)

- **Rung / type:** baseline · experiment
- **Why:** check that the official code runs on this machine and measure run-to-run variation before changing anything.
- **What was done:** 3 runs per scene with the unmodified config, 10k steps, final evaluation at step 9999.
- **Reproduce:** branch `main`, commits `970b1b1` and `5652299`. `python simple_trainer_ours.py --data_dir ../data/LOM_full/<scene> --exp_name low --result_dir ../results/<scene>_low[_runN]`. The seed was hard-coded to 42 in every run.
- **Results** (mean ± sample std, n = 3; source `Luminance-GS/results/reproduction/average_results.md`):

  | Scene | PSNR | SSIM | LPIPS |
  |---|---|---|---|
  | buu | 21.30 ± 0.38 | 0.9116 ± 0.0010 | 0.1809 ± 0.0016 |
  | chair | 17.48 ± 0.05 | 0.8377 ± 0.0014 | 0.3317 ± 0.0047 |
  | sofa | 23.41 ± 0.54 | 0.9061 ± 0.0022 | 0.2569 ± 0.0104 |

  The paper reference for buu (as noted in the README) is 18.09 / 0.877 / 0.193.
- **Takeaway:** the code reproduces and runs on one GPU in about 10 to 14 minutes. With an identical seed, runs still differ by up to about 1 dB, so GPU nondeterminism alone is a large noise source (measured).
- **Next:** choose a research direction.

### 2026-10-17: Chose research direction 1 (a new low-light to normal-light transform)

- **Rung / type:** decision
- **Why:** Wei proposed two directions: (1) a new way to turn low-light renders into normal-light ones, such as an alternative curve estimation, and (2) wider real-world evaluation, especially camera-pose errors in low light. Both do not fit in one semester.
- **What was done:** picked direction 1, because it matches Bart's interest in AI and computer vision, and because NOVA-GS and Naka-GS (2026) already work on poses from dark images. ChatGPT's idea (a compact monotonic curve) was judged a good first experiment but too thin for the whole project. Proposed a ladder: Rung 1 compact monotone curve, Rung 2 one shared curve plus one exposure per view, Rung 3 local monotone curves (stretch). Reading the code also showed the curve is never forced to increase and the seed was hard-coded to 42.
- **Reproduce:** gameplan doc "Luminance-GS Extension: Research Direction and Gameplan" (claude.ai artifact).
- **Results:** none.
- **Next:** measure what the official curve actually learns before building anything (Rung 0).

### 2026-10-20 to 2026-10-21: Rung 0, diagnostics of the official curve

- **Rung / type:** Rung 0 · code and experiment
- **Why:** find out whether the learned curves are non-monotone, how much they differ across views, and what the priors and the pseudo-target gradient actually do, so the method targets a real weakness.
- **What was done:** added the flags `--seed`, `--detach_pseudo_target`, `--diagnostics` and `--diag_steps`, the shared helper `Runner.curve_forward`, `examples/diagnostics.py`, `examples/run_rung0.py` and `examples/rung0_analyze.py`. A run with no new flags reproduces the original code (the helper is bit-identical; training order unchanged with diagnostics on). Then ran 30 runs: 5 LOM scenes × {baseline, detach} × seeds 0, 1, 2, 10k steps.
- **Reproduce:** branch `rung0-diagnostics`, commits `c56ea4f` to `f078d6c`. `python run_rung0.py`, then `python rung0_analyze.py`. Plan: `Luminance-GS/Implementation_guides/Rung0_diagnostics_plan.md`.
- **Results** (full report `Luminance-GS/Implementation_guides/Rung0_results.md`, tables and figures in `Luminance-GS/results/rung0/summary/`):
  - The curves are already monotone, except shrub baseline (about 10 decreasing steps per view, at most 5/255).
  - Cross-view variation is one-dimensional: PC1 explains 99.2 to 99.8%, and its score correlates with each view's mean brightness at |r| = 0.97 to 1.00. The bias network's output is large but almost identical across views.
  - A monotone piecewise-linear curve with K = 32 knots over the used input range fits to 0.70/255. Pixels use only 14 to 25% of the 255 bins.
  - Only gamma in the shape prior moves (to 0.07 to 0.20); alpha and beta stay at their initial values. The gamma prior's 1e-3 input clamp maps black to 0.30 to 0.64.
  - The histogram-prior terms are about 5× all image terms combined at the end of training.
  - Detach minus baseline, brightness-matched PSNR: buu +0.35, chair +2.16, sofa +2.16, bike +1.86, shrub −0.31 dB (5 to 19× seed noise on chair, sofa and bike). Bike LPIPS −0.118. Detached runs are about 40% faster.
  - Seed std of raw validation PSNR (baseline): buu 0.21, chair 0.37, sofa 0.58, bike 0.45, shrub 1.13 dB.
  - Baseline pseudo-targets are 0.69 to 1.30× as inconsistent across views as the real ground-truth photos.
- **Takeaway:** monotonicity alone would change almost nothing. One exposure number per view captures what the per-view network does (*inferred*). The PC slept for about 11 hours during `sofa_detach_seed1`; its results are unaffected but its wall time is excluded.
- **Next:** revise the plan (next entry).

### 2026-10-21: Revised the plan after Rung 0

- **Rung / type:** decision
- **Why:** Rung 0 changed which rungs are worth doing.
- **What was done:**
  - Dropped Rung 1 as a standalone result. Its compact, anchored curve (K = 32, knots dense near black, F(0) = 0) becomes the parameterisation of Rung 2's shared curve.
  - Made Rung 2 the core, and added a varying-exposure version of LOM (a random gain 2^u per training view, u in [−1, 1], ground truth unchanged), because on evenly lit LOM Rung 2 can at best tie.
  - Made Rung 3 optional, since the pseudo-targets are already about as consistent as real photos.
  - Found that the detach result is confounded. The per-view colour basis (`axis1_para`, `axis2_para`) gets gradient only through the pseudo-target, so `--detach_pseudo_target` also froze it at RGB in all 15 detach runs. The bike baseline turns one yellow wheel red; the detached run does not.
  - Noted two measurement fixes: the gamma prior's 1e-3 clamp lifts the black level (*inferred* cause of the grey look on bike and shrub), and the consistency metric should use one shared depth per scene.
- **Reproduce:** "Rung 0 results and revised plan" section of the gameplan doc.
- **Results:** none new.
- **Next:** Rung 0.5, a 2×2 experiment that separates the two effects of detaching.

### 2026-10-23: Wrote the Rung 0.5 plan and the project explainer

- **Rung / type:** setup
- **Why:** give Claude Code a self-contained Rung 0.5 plan, and give Bart one document explaining the paper, the code and the direction for meetings with Wei and Prof. Chen.
- **What was done:** `Rung0.5_diagnostics_plan.md` (merged into `rung0-diagnostics` as PR #2) and `Luminance_GS_Research_Project_Explained.md`. The explainer lists two more code-vs-paper differences: the colour roles are reversed, and the histogram weight drops to 0.5 after step 3000, not 0.1.
- **Reproduce:** `Luminance-GS/Implementation_guides/Rung0.5_diagnostics_plan.md`, `docs/Luminance_GS_Research_Project_Explained.md`.
- **Results:** none.
- **Next:** run Rung 0.5.

### 2026-10-23: Reorganised the repository layout

- **Rung / type:** setup
- **Why:** keep the repository root clean.
- **What was done:** moved the rung plans and `Rung0_results.md` into `Luminance-GS/Implementation_guides/`, and the reproduction artefacts (`average_results.md`, the console log, the smoke-test screenshots) into `Luminance-GS/results/reproduction/`. Fixed the links broken by the move.
- **Reproduce:** branch `rung05-diagnostics`, first two commits after branching from `rung0-diagnostics` (hashes pending: the branch was not yet pushed when this entry was written).
- **Results:** none.
- **Next:** none.

### 2026-10-23: Rung 0.5, untangling the detach result (in progress)

- **Rung / type:** Rung 0.5 · code and experiment
- **Why:** decide whether Rung 2 keeps a per-view colour basis and whether its curve trains attached or detached, and test H3. The 2×2 crosses colour basis (learned or frozen at RGB) with curve (trained by the enhancement loss or not); the existing `baseline` and `detach` runs fill two of the four cells.
- **What was done:**
  - Flags `--freeze_color_basis` (new cell `frozenbasis`), `--detach_curve_in_target` (new cell `detachcurve`) and `--grad_check`.
  - A re-scoring mode (`--rescore_run`, `--ref_depth_run`) that scores finished runs from their checkpoints with one shared reference depth per scene (`<scene>_baseline_seed0`), brightness-invariant colour metrics (`ang_err_deg`, `hue_err_sat_deg`, `sat_ratio`) and a zero-basis counterfactual.
  - `run_rung0.py` variants `frozenbasis` and `detachcurve`, `rescore_runs.py` and `rung05_analyze.py`.
  - Started the 30-run batch: 5 scenes × {frozenbasis, detachcurve} × seeds 0, 1, 2, 10k steps.
- **Reproduce:** branch `rung05-diagnostics` (hashes pending). `python run_rung0.py --variants frozenbasis detachcurve`, then `python rescore_runs.py`, then `python rung05_analyze.py`. Plan: `Luminance-GS/Implementation_guides/Rung0.5_diagnostics_plan.md`.
- **Results:** Phase 0 (confound check) and grad-check results: pending, from the Claude Code session report. Re-scoring check (measured): re-scoring `buu_baseline_seed0` with its own depth reproduced its validation PSNR, 21.0166 dB in both `stats/val_step9999.json` and `results/rung0/smoke05_rescore_self/val_summary.json` (local, git-ignored). Batch progress (measured from `results/rung0/runs.csv`): started 14:41 EDT, 15 of 30 runs finished by 17:27 EDT; mean minutes per run so far are 11.6 for `frozenbasis` (n = 8) and 10.3 for `detachcurve` (n = 7). Validation metrics, factorial effects and colour metrics: pending.
- **Takeaway:** pending.
- **Next:** finish the batch and re-scoring, write `Luminance-GS/Implementation_guides/Rung0.5_results.md`, and add a results entry here.

### 2026-10-23: Set up Claude Code for the project

- **Rung / type:** setup
- **Why:** every Claude Code session should start with the goal, rules and rung status; the log should be kept reliably for the report; and Bart wants to make all commits himself.
- **What was done:** added `CLAUDE.md` (goal, rung status, repo map, how to run, rules, docs index), this log, the reference docs `docs/curve_estimation.md`, `docs/repo_vs_paper.md` and `docs/experiment_protocol.md`, the explainer under `docs/`, the skills `/log-experiment` and `/run-batch`, a Stop hook that reminds Claude to log changes, `ask` rules so `git commit` and `git push` always need Bart's approval, and `.gitignore` rules for bulky outputs of future runs.
- **Reproduce:** PR "Add Claude Code project setup" on GitHub.
- **Results:** none.
- **Next:** log the Rung 0.5 results with `/log-experiment` when the batch finishes.

### 2026-10-24: Fixed the Claude Code setup

- **Rung / type:** setup
- **Why:** a review of the 2026-10-23 setup (PR #4) found that it was not active and was partly out of date.
- **What was done:**
  - Found that VS Code had been opened on the parent folder, not the repository. Claude Code reads `.claude/settings.json` only from the folder it starts in, so the Stop hook and the git `ask` rules were never loaded, and `CLAUDE.md` loaded only on demand. From now on, open the repository folder itself.
  - `CLAUDE.md`: Rung 0.5 marked done, H3 marked not supported, the Rung 2 reference baseline (`detach`) recorded, and the shell and Python notes corrected (sessions use PowerShell; plain `python` has no torch).
  - Added a git-ignored `CLAUDE.local.md` with the env interpreter path.
  - `.claude/settings.json`:
    - `ask` rules for `git pull`, `restore`, `clean`, `stash` and `branch -D`;
    - `ask` rules for Claude's edits to the finished Rung 0 and 0.5 summaries and reports;
    - the Stop hook switched to exec form, so it no longer depends on which shell runs it.
  - Skills: commands that work in PowerShell; the helper script is now located through `${CLAUDE_SKILL_DIR}`.
  - `docs/experiment_protocol.md`: final Rung 0.5 run times and the chosen reference cell.
  - Deleted the duplicate `Luminance_GS_Research_Project_Explained.md` at the repository root (broken links; the copy in `docs/` is the canonical one).
- **Reproduce:** branch `rung0-diagnostics`, on top of commit `1081d0c`.
- **Results:** none.
- **Next:** reopen VS Code on the repository folder, check that the hook and the rules load, and log the Rung 0.5 results with `/log-experiment`.

### 2026-10-24: Rung 0.5 results: the detach gain comes from the curve, not the colour basis

- **Rung / type:** Rung 0.5 · experiment
- **Why:** finish the 2×2 started in the 2026-10-23 entry "Rung 0.5, untangling the detach result (in progress)". The aim is to separate the two things `--detach_pseudo_target` does (the enhancement loss stops training the curve, and the colour basis stays frozen at RGB), test H3, and pick the reference baseline for Rung 2.
- **What was done:** finished the 30-run batch (`results/rung0/runs.csv` now has 15 runs in each of the four cells). Re-scored all 60 runs from their checkpoints with one shared reference depth per scene, the colour metrics and the zero-basis counterfactual. Wrote `Luminance-GS/Implementation_guides/Rung0.5_results.md`. Checks left pending in the 2026-10-23 entry: the confound is real (every basis parameter is exactly 0 in all 15 detach runs), and the gradient check matched the plan in all four cells.
- **Reproduce:** branch `rung05-diagnostics`, commits `4d1263b` to `ce69255` (runs and summaries in `559815a`), merged into `rung0-diagnostics`. Logged at `1081d0c` with `examples/` clean. From `examples/`: `python run_rung0.py --variants frozenbasis detachcurve` (5 scenes, seeds 0 1 2, 10k steps), then `python rescore_runs.py`, then `python rung05_analyze.py`. `frozenbasis` = `--freeze_color_basis`, `detachcurve` = `--detach_curve_in_target`; `detach` = `--detach_pseudo_target` (the Rung 0 runs).
- **Results** (validation, mean over seeds 0 to 2; each cell is raw PSNR / brightness-matched PSNR / SSIM / LPIPS; source `Luminance-GS/results/rung0/summary_rung05/tables.md`, table 1):

  | Scene | baseline (official) | frozenbasis | detachcurve | detach |
  |---|---|---|---|---|
  | buu | 20.81 / 26.00 / .909 / .186 | 22.36 / 27.11 / .917 / .166 | 20.63 / 26.08 / .903 / .200 | 21.56 / 26.37 / .904 / .203 |
  | chair | 17.76 / 20.94 / .839 / .338 | 18.65 / 21.49 / .845 / .322 | 18.34 / 22.78 / .849 / .313 | 18.82 / 23.09 / .853 / .311 |
  | sofa | 23.22 / 25.23 / .899 / .276 | 23.92 / 25.91 / .907 / .252 | 23.85 / 28.04 / .910 / .243 | 23.47 / 27.41 / .904 / .260 |
  | bike | 18.42 / 19.45 / .752 / .409 | 18.56 / 19.02 / .743 / .409 | 16.02 / 21.31 / .766 / .292 | 16.02 / 21.31 / .764 / .291 |
  | shrub | 12.13 / 18.37 / .616 / .263 | 13.52 / 19.05 / .639 / .247 | 10.71 / 17.42 / .568 / .317 | 11.76 / 18.06 / .597 / .288 |
  | pooled | 18.47 / 22.00 / .803 / .294 | 19.40 / 22.52 / .810 / .279 | 17.91 / 23.13 / .799 / .273 | 18.33 / 23.25 / .804 / .270 |

  - Factorial effects, pooled, paired by seed (table 2a). Brightness-matched PSNR: curve +0.93 dB (5.1× noise), basis +0.32 dB (1.8×, not real), interaction −0.40 dB (2.2×), total detach gain +1.26 dB (6.8×). Raw PSNR: curve −0.82 dB (3.1×), basis +0.68 dB (2.6×).
  - Share of the brightness-matched detach gain explained by detaching the curve first (table 2b): chair 85%, sofa 129%, bike 100%, pooled 90%. Freezing the basis explains 10% (applied last) to 42% (applied first) pooled, and none on bike.
  - Exceptions: on buu, detaching the curve worsens LPIPS by 0.026 (4.5×). Shrub shows no real effect of either factor (seed noise 0.75 dB).
  - Bike hue flip (view 29, seed 0): the wheel is still red with `frozenbasis` and yellow in both detached cells. Pseudo-target hue error by cell: 20.7°, 16.0°, 10.8°, 10.7° (table 3). On validation renders the hue metric ranks the cells the other way, because the detached renders are desaturated (bike saturation ratio 0.50 vs 0.77); the metric is unreliable there.
  - The learned basis rotates only 0.02° to 0.49° on average (table 5), yet resetting it to RGB improves the baseline pseudo-targets in every scene, by +0.16 to +0.93 dB brightness-matched PSNR.
  - Pseudo-target inconsistency with a shared depth, relative L1 over the ground-truth level (table 4): higher with a detached curve in 4 of 5 scenes (baseline → detach: sofa 1.16 → 1.67, bike 1.11 → 1.72); shrub is the exception.
  - Minutes per run (table 6): baseline 12.6, frozenbasis 13.1, detachcurve 11.3, detach 7.9. The re-score reproduces every run's validation PSNR to below 0.001 dB.
- **Takeaway:** H3 is not supported. Freezing the colour basis neither explains most of the detach gain nor removes the bike hue flip. Detaching the curve explains 85 to 100% of the gain wherever the gain is real (measured). *Inferred:* the hue flip comes from the curve chasing the render. Once the curve is detached, a fixed RGB basis costs nothing real (detach − detachcurve ranges from −0.63 dB on sofa, 1.6× noise, to +0.65 dB on shrub). Detaching has costs: worse LPIPS on buu, paler renders, lower raw PSNR, and less view-consistent pseudo-targets.
- **Next:** Rung 2 trains a detached curve with a fixed RGB basis. Its reference baseline is the `detach` cell, with `baseline` kept in every table as "official" and the full 2×2 reported as an ablation. Track saturation and pseudo-target consistency in Rung 2. Write the Rung 2 plan and build the varying-exposure LOM set.

### 2026-10-24: Rung 2 direction after Rung 0.5; H3 replaced

- **Rung / type:** Rung 2 · decision
- **Why:** turn the Rung 0.5 results into a Rung 2 design. Claude desktop drafted `Luminance-GS/Implementation_guides/Rung0.5_interpretation.md`; Claude Code checked it against the summary tables and the code, corrected it in place (its section 5 lists the changes), and Bart adopted it.
- **What was done:**
  - Rung 2 defaults: detached F (K = 32, F(0) = 0), fixed RGB basis, free s_k with mean 0; the bias net, shape net and colour basis are removed. Reference: `detach`; `baseline` stays as "official".
  - Ablations in order: attached s_k (F detached), on LOM and the varying-exposure set; colour-preserving luminance variant; K and knot spacing; fully attached F.
  - **New H3:** attaching only s_k to L_enh recovers the buu LPIPS lost by detaching, without bringing back the hue flips. The old H3 (colour basis) is reported as answered.
  - Framing: in detached mode the curve learns only from `HistogramPriorLoss`, whose inputs are the curve, the dark photo and the prior. No rendered information reaches the pseudo-targets, so the default is close to "2D enhancement, then 3DGS" with one shared curve.
  - Rung 3 demoted: spare time goes to the Rung 2 ablations first.
  - Updated `CLAUDE.md`, `docs/curve_estimation.md`, `docs/experiment_protocol.md` (planned CIELAB chroma metric, exposure-recovery check against the s_k initialisation, `detach` reference numbers, shrub rule), `docs/repo_vs_paper.md` and the explainer (sections 1, 8, 9 and 10; Q2 rewritten).
- **Reproduce:** branch `main`, commit `5ac7b5b` plus the uncommitted doc changes above; `examples/` clean. No runs.
- **Results** (corrections, all measured; sources `Luminance-GS/results/rung0/summary_rung05/tables.md` and `Luminance-GS/results/rung0/summary/tables.md`):
  - Corrects the 2026-10-24 Rung 0.5 entry ("paler renders") and `Rung0.5_results.md` line 141. Detaching does not make renders paler. Pooled `sat_ratio` is 0.617 for baseline and 0.709 for detach. The curve effect raises it on buu (+0.105, 12×), chair (+0.146, 22×) and sofa (+0.277, 13×). Bike's −0.136 is 1.6× noise (table 2a). Every cell is still below the ground truth (detach: chair 0.50, bike 0.50).
  - Corrects `Rung0.5_results.md` line 147: the exposure model will not fix global brightness. With mean s_k = 0 the exposures are relative; brightness comes from the CDF fit and, for the render, `L_spa`.
  - Qualifies Rung 0's "this is the number Rungs 1 and 2 must improve" (pseudo-target consistency). Per-view curve variation is equally small with and without detach (PC1 0.992 to 0.998; RMS 1.42 to 4.47/255 baseline, 1.46 to 4.87/255 detach; Rung 0 Q2 PCA table). A shared F with one s_k is therefore unlikely to change consistency by itself. `detach` has the least consistent targets and the best renders, so consistency becomes a diagnostic.
- **Takeaway:** the Rung 0.5 direction stands. *Inferred:* the detached targets' extra inconsistency comes from the curve's shape, so F's dark-end slope is the lever. The attached-s_k ablation matters most for buu and the varying-exposure set.
- **Next:** write the Rung 2 plan; build the varying-exposure set and run `baseline` and `detach` on it; re-render the bike 2×2 for seeds 1 and 2 before showing Rung 0.5 to Wei.

### 2026-11-06: Research direction approved by Prof. Chen and Wei; report due 18 Dec

- **Rung / type:** Rung 2 · decision
- **Why:** confirm that the Rung 2 direction (one shared monotone curve plus one exposure per view, H1 and H2) meets the ECE 701 requirements before the main experiments start.
- **What was done:** Bart shared the proposal slides with Wei on 2026-10-28 (that hand-off was not logged at the time). On 2026-11-06 at 14:10 he emailed the slides (`ECE701_Research_proposal_Bart_Kowal`) to Prof. Chen, cc Wei, and asked for approval and for the report deadline and format. The email summarised the reproduction (18.47 dB pooled PSNR on LOM vs 18.34 reported), Rung 0 and 0.5 (60 runs), the proposed model and H1/H2, and pointed to slides 2, 6, 7, 8 and 24.
- **Reproduce:** no runs and no code change. Source: the email thread "ECE701 research proposal: request for approval (Luminance-GS)", 2026-11-06, screenshots provided by Bart on 2026-11-08.
- **Results** (replies, quoted from the thread):
  - Wei, 14:30: "I am ok with this direction and share me any results you obtain in your experiments. Please also follow Prof. Chen's other suggestions."
  - Prof. Chen, 14:44: "The proposal looks good to me. Please send over your report in PDF by December 18. The format is flexible, but please include as much detail as possible."
  - Bart acknowledged both replies (14:38 and 14:52).
- **Takeaway:** the direction is approved by both supervisors. The report is a **PDF due 2026-12-18**, format flexible, as detailed as possible. That leaves 13 days after the 5 Dec experiment freeze. *Inferred:* "Prof. Chen's other suggestions" means the deadline and format guidance in Prof. Chen's reply; no other suggestions appear in this thread.
- **Next:** start the varying-exposure set and the H1/H2 runs. Send Wei results as they come in. Plan the report for a detail-heavy PDF.

### 2026-11-08: M1 plan and varying-exposure builder reviewed; init switched to the geometric mean

- **Rung / type:** Rung 2 (M1) · code + setup
- **Why:** check that Bart's M1 plan (`Luminance-GS/Implementation_guides/M1_vexp_plan.md`) and the new dataset builder (`Luminance-GS/examples/build_vexp.py`) work with the repo before step 1. Recipe from the explainer's section 8.7: a gain 2^u per training view, u in [−1, 1].
- **What was done:**
  - Audited both against `datasets/colmap.py`, `simple_trainer_ours.py`, `diagnostics.py`, `run_rung0.py`, `rescore_runs.py`, the LOM data and the 30 Rung 0 baseline/detach run folders. No blocking bug; the layout, the step 2 runner/re-scorer diffs, re-scoring with a LOM reference depth and the time estimate all hold.
  - Ran the builder's logic in memory on all five scenes, with no files written: gains, the JPEG round trip, the trainer's own `Parser`/`Dataset`/undistortion, the HE-CDF and `fit_exposure_form`. This exercised the `--verify` code, which had never run before.
  - `build_vexp.py`: (1) the s_k initialisation now uses the geometric mean, as in the explainer's section 8.6. The arithmetic mean gave the init a mean of +0.11 to +0.13 stops; slope and r are unchanged. (2) Rebuilding or re-verifying some scenes merges them into `gains.*`/`oracle.*`, and refuses before writing anything if the other rows used another seed, range or sampling. (3) The `low` path guard checks every scene. Merge, guards and dry run were tested in a scratch folder (deleted).
  - `.gitignore`: added `Luminance-GS/results/**/rescore/*.png`, and fixed the capital P in the proposal-PDF rule (it matched only through `core.ignorecase`).
  - Plan updated in place (untracked): tolerances, all-scene numbers, the H2 caveat, guards that keep `results/rung0/` safe, T4 residual RMSE, and T5 paired against signed u.
- **Reproduce:** branch `main`, commit `ea3f8ab` plus the uncommitted, untracked `build_vexp.py` and `M1_vexp_plan.md`, and the modified `.gitignore`. Dataset seed 701, stratified sampling. No training runs.
- **Results** (measured in memory with the luminancegs env; full table in `M1_vexp_plan.md` step 1):

| scene | clip frac at 2× | ratio error max (stops) | init slope / r | oracle slope / r | paired init RMSE (stops) |
|---|---|---|---|---|---|
| buu | 0 | 0.020 | −1.04 / −0.952 | −1.08 / −0.968 | 0.006 |
| chair | 0 | 0.046 | −1.04 / −0.991 | −1.09 / −0.995 | 0.013 |
| sofa | 0 | 0.011 | −1.02 / −0.991 | −1.07 / −0.996 | 0.004 |
| bike | 1.8e-6 | 0.060 | −0.95 / −0.990 | −1.04 / −0.989 | 0.019 |
| shrub | 0 | 0.028 | −0.98 / −0.983 | −1.11 / −0.980 | 0.014 |

  Re-encode PSNR minimum 50.4 dB. Natural LOM spread sd 0.20 (buu) and 0.08 to 0.10 stops (the others); u_k sd 0.58 to 0.59. Paired r (minus the same view on LOM) is −0.999 to −1.000 for the init and the oracle.
- **Takeaway:**
  - The plan's 0.02-stop ratio check would have failed on chair, bike and shrub. 8-bit rounding of very dark views (bike mean 7 levels) is not symmetric, so the tolerance is now 0.07.
  - *Inferred:* the initialisation already meets the explainer's H2 exposure threshold (\|r\| ≥ 0.9, slope near −1), so exposure recovery on this set is a sanity check, and the PSNR comparison against `detach` carries H2.
  - Discrepancies recorded: the builder's arithmetic-mean init disagreed with the explainer (fixed in the code). The explainer and the protocol describe independent draws, while the plan uses stratified draws (with an `--sampling iid` switch). Slides 20, 22 and 24 were not checked, because the PC has no PDF reader.
- **Next:** M1 step 1 (`python build_vexp.py --verify`), then the step 2 runner/re-scorer options and the smoke test. Tell Wei about the H2 threshold.

### 2026-11-08: Varying-exposure LOM set built and verified; runner options added; smoke test passed

- **Rung / type:** Rung 2 (M1) · setup + code
- **Why:** M1 steps 1 to 3 of `Luminance-GS/Implementation_guides/M1_vexp_plan.md`. The set is the H2 test set; this entry records it before the 30-run baseline batch.
- **What was done:**
  - Built `Luminance-GS/data/LOM_vexp/` (all 5 scenes). Dataset seed 701, stratified u_k in [−1, 1], JPEG quality 100 with no chroma subsampling. Verified it with the trainer's own `Parser`/`Dataset`; manifest in `Luminance-GS/results/vexp/dataset/` (gains, oracle, previews).
  - Checks: test views in `low/`, all of `high/` and `colmap_sparse/` are byte-identical to `LOM_full` (MD5); every training view changed. Split sizes, image order, cameras and validation images are identical (asserted). The previews brighten left to right.
  - Code: `run_rung0.py --data_root` (default `LOM_full`; it refuses a non-default data root with the default `results/rung0` root), and `rescore_runs.py --ref_root` (default `--root`). Verified: the default dry-run command is identical to before (diffed), the varying-exposure dry run lists 30 runs, and the Rung 0 re-score still reports 60 done.
  - Smoke test: buu, `baseline` and `detach`, seed 0, 300 steps, re-scored against `results/rung0/buu_baseline_seed0` depth.
  - Slides 9, 13, 20, 22 and 24 checked from screenshots Bart provided. They correct the 2026-11-08 review entry, which said the slides were not checked. Slide 20's recipe matches the builder, except that it says "draw u_k uniformly" (the set uses stratified draws).
  - Updated `CLAUDE.md` (Rung 2 in progress, repo map, `--data_root`/`--ref_root`) and the run-batch skill (data-root pre-flight, varying-exposure re-score command) before the batch.
- **Reproduce:** branch `main`, commit `2e714d6` plus uncommitted `run_rung0.py`, `rescore_runs.py`, `CLAUDE.md`, the run-batch skill and plan edits. From `Luminance-GS/examples`: `python build_vexp.py --verify`, then `python run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp/smoke --scenes buu --variants baseline detach --seeds 0 --max_steps 300` and `python rescore_runs.py --root ../results/vexp/smoke --ref_root ../results/rung0`.
- **Results** (source `Luminance-GS/results/vexp/dataset/oracle.csv`; ratio error after undistortion):

| scene | n train | ratio error max (stops) | init slope / r | oracle slope / r | oracle explained | natural sd (stops) |
|---|---|---|---|---|---|---|
| buu | 22 | 0.020 | −1.04 / −0.952 | −1.08 / −0.968 | 0.957 | 0.20 |
| chair | 43 | 0.046 | −1.04 / −0.991 | −1.09 / −0.995 | 0.978 | 0.08 |
| sofa | 29 | 0.011 | −1.02 / −0.991 | −1.07 / −0.996 | 0.974 | 0.08 |
| bike | 36 | 0.060 | −0.95 / −0.990 | −1.04 / −0.989 | 0.984 | 0.08 |
| shrub | 30 | 0.028 | −0.98 / −0.983 | −1.11 / −0.980 | 0.983 | 0.10 |

  Build: max clip fraction 1.8e-6 (bike), 0 elsewhere; re-encode PSNR minimum 50.4 dB (console output). Smoke (`results/vexp/smoke/`, git-ignored): both runs `ok` (0.87 and 0.63 min). The trainer's `mean_input` per view over the LOM run's matches 2^{u_k} within 0.0198 stops (r 0.99998), and both re-scores used the `results/rung0` reference depth.
- **Takeaway:** the set matches the plan and slide 20's recipe, and the trainer reads the gained images. Numbers are identical to the in-memory check in the previous entry.
- **Next:** Bart starts the 30-run batch with `/run-batch` (about 5 h 10 min; stop the PC sleeping first), then re-score with `--ref_root ../results/rung0` and write `vexp_analyze.py`. When M1 is done, message Wei (plan step 7.4).

### 2026-11-08: M1 batch: official and `detach` on the varying-exposure set (30 runs), re-scored

- **Rung / type:** Rung 2 (M1) · experiment
- **Why:** M1 steps 4 and 5 (`M1_vexp_plan.md`). Measure what varying exposure costs the official code and the `detach` reference. This sets the bar Rung 2 has to beat for H2.
- **What was done:** 5 scenes × {`baseline`, `detach`} × seeds {0, 1, 2}, 10k steps, on `data/LOM_vexp`. All 30 runs are `ok` and each has `val_step9999.json`, `ckpt_9999.pt` and `curve_state.pt`. Re-scored all 30 against the LOM reference depth `results/rung0/<scene>_baseline_seed0` (checked in every `rescore/val_summary.json`). Flags per `cfg.json`: `--diagnostics`, plus `--detach_pseudo_target` for `detach`.
- **Reproduce:** branch `main`, commit `31bfa65` (`examples/` clean). From `Luminance-GS/examples`: `python run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants baseline detach --seeds 0 1 2`, then `python rescore_runs.py --root ../results/vexp --ref_root ../results/rung0`. Wall time: 16:10 to 21:30 (official 11.4 to 15.1 min per run, `detach` 7.4 to 9.6); re-scoring about 3 s per run.
- **Results** on the varying-exposure set (mean of 3 seeds; ×noise = mean difference / pooled seed std; raw PSNR, SSIM and LPIPS from `stats/val_step9999.json`, bm PSNR from `rescore/`):

| scene | official raw / bm PSNR | `detach` raw / bm PSNR | bm cost, vexp − LOM: official / `detach` | `detach` − official: raw / bm / LPIPS | change in `detach` bm gain vs LOM |
|---|---|---|---|---|---|
| buu | 22.01 / 22.33 | 22.81 / 24.26 | −3.67 (6.5×) / −2.11 (2.0×) | +0.80 (1.0×) / +1.93 (1.6×) / −0.009 (0.7×) | +1.56 (2.2×) |
| chair | 14.76 / 17.82 | 15.49 / 19.89 | −3.12 (18.5×) / −3.20 (5.5×) | +0.72 (0.7×) / +2.07 (3.5×) / −0.041 (1.1×) | −0.08 (0.1×) |
| sofa | 18.77 / 20.04 | 21.67 / 23.84 | −5.19 (10.8×) / −3.57 (4.3×) | +2.90 (1.5×) / +3.80 (4.4×) / −0.076 (3.5×) | +1.62 (1.7×) |
| bike | 15.48 / 19.24 | 14.55 / 20.42 | −0.21 (1.5×) / −0.89 (3.5×) | −0.93 (0.9×) / +1.19 (4.3×) / −0.074 (6.4×) | −0.68 (2.7×) |
| shrub | 10.74 / 17.13 | 9.83 / 16.71 | −1.24 (1.5×) / −1.35 (3.8×) | −0.90 (1.8×) / −0.42 (1.0×) / −0.027 (0.6×) | −0.11 (0.2×) |

  Sources: `summarize_runs.py results/vexp` and `results/rung0 --variants baseline detach`; vexp − LOM differences computed from the same files, paired by scene, variant and seed. Other measurements:
  - **Seed noise is larger on the varying-exposure set:** `detach` raw PSNR sd is 2.59 dB on sofa and 1.38 on chair, against 0.29 and 0.03 on LOM.
  - **Raw PSNR on buu rises** by +1.20 (official) and +1.25 (`detach`) on the varying-exposure set, while bm PSNR falls.
  - **Bike hue error:** `detach` has 12.3° ± 1.0 on the varying-exposure set against 31.8° ± 1.9 on LOM. `detach` − official is −4.6° (5.0×) here and +10.3° (6.4×) on LOM.
- **Takeaway:**
  - *Measured:* varying exposure costs both methods 2 to 5 dB of bm PSNR on buu, chair and sofa, and up to about 1.4 dB on bike and shrub. `detach` still beats the official code on bm PSNR on chair, sofa and bike (above 2× noise). Its gain over the official code does not grow consistently under varying exposure: it moves by more than 2× noise only on buu (+1.56) and bike (−0.68), in opposite directions.
  - *Inferred:*
    - The H2 bar is `detach` on this set, with up to about 2 to 3.6 dB of bm PSNR to recover on buu, chair and sofa. Part of that cost is 8-bit quantisation on darkened views, which no model can recover (plan section 2 caveat).
    - The buu raw-PSNR rise is probably a brightness shift, not better quality. Check `mean_render` against `mean_gt` in T1.
    - The bike hue result is unexplained; it belongs in T7.
- **Next:** write and run `examples/vexp_analyze.py` (plan section 5: T1 to T7, per-view T5 against signed u, s_k tracking T4). Then write `M1_vexp_results.md` and message Wei (plan step 7.4). The H2 bar is the `detach` row above.

### 2026-11-08: M1 analysis (`vexp_analyze.py`): the official per-view curves do not compensate exposure

- **Rung / type:** Rung 2 (M1) · analysis + code
- **Why:** M1 step 6 (plan section 5). Turn the 30 varying-exposure runs and their 30 LOM partners into tables T1 to T7 and figures 1 to 4 for `M1_vexp_results.md`.
- **What was done:** wrote `examples/vexp_analyze.py`. It reuses the `rung0_analyze` helpers and `build_vexp.fit_exposure_form`/`slope_r`, and writes only to `results/vexp/summary/` (guarded).
  - It stops unless every run has the right `data_dir`, flags and LOM reference depth.
  - It recomputes the init and the histogram oracle on both sets, because `oracle.json` holds only the varying side.
  - Integrity checks, all passed:
    - re-score = training eval to 2.5e-6 dB;
    - the recomputed init and oracle equal `oracle.json` exactly;
    - `rel_l1_gt` is identical in all 60 runs.
- **Reproduce:** branch `main`, commit `31bfa65` plus the new uncommitted `examples/vexp_analyze.py`. Run `python vexp_analyze.py` from `Luminance-GS/examples` (242 s).
- **Results** (source `Luminance-GS/results/vexp/summary/tables.md`, `numbers.json`, `figures/`; bm = brightness-matched; pooled = 5 scenes):
  - **T1/T3, the H2 bar:**
    - On the varying set, `detach` vs official: pooled bm PSNR 21.03 ± 0.72 vs 19.31 ± 0.33 (+1.72, 3.1×); pooled LPIPS 0.306 vs 0.352 (−0.045, 3.5×).
    - The `detach` − official gap does not change detectably from LOM, pooled (bm +0.46, 0.8×).
  - **T2:**
    - Pooled cost of varying exposure in bm PSNR: official −2.68 (8.2×), `detach` −2.22 (4.3×).
    - Buu's raw-PSNR rise is a brightness shift: official validation renders went from 0.571 to 0.513 mean (GT 0.491; −0.058, 7.9×).
  - **T4, exposure (Q3):**
    - The s_k fitted to the final curves *rise* with u: slope +0.07 to +0.31 (official) and +0.10 to +0.44 (`detach`), r +0.80 to +0.98. Ideal is −1; the init gives −0.95 to −1.04 and the oracle −1.04 to −1.11.
    - Paired RMSE of s + u: 0.61 to 0.84 stops, against 0.004 to 0.019 for the init and 0.038 to 0.082 for the oracle.
    - Model-free check: curve values at fixed input levels correlate +0.94 to +0.97 with u (chair, buu, sofa, seed 0). The fit returns slope −1.000 on synthetic compensating curves.
    - Pseudo-target brightness leak (paired, 0 = compensated, 1 = passes through): official 0.27 to 0.56, `detach` 0.36 to 0.65. Render leak 0.06 to 0.54. Input check 1.00 to 1.02.
    - Cross-view curve spread (×255): 2.3 to 2.6 on LOM, 6.6 to 7.8 on the varying set (pooled).
  - **T5, the dark branch (Q4):**
    - The shared dark render's fit to the input drops 3.6 to 11.9 dB per scene (pooled −7.4 official, −7.5 `detach`).
    - Per view it drops on both sides of u = 0, more steeply for brightened views (pooled slope −13.4 dB/stop for u > 0 vs +5.7 for u < 0, official).
  - **T6:** pseudo-target consistency `rel_l1_pseudo` (pooled) 0.071 → 0.202 (official) and 0.084 → 0.248 (`detach`); GT floor 0.062.
  - **T7:**
    - Bike `detach` hue error 31.8° → 12.3° (12.9×); saturation ratio falls on chair and sofa.
    - Wall time +0.6 min (official) and +0.2 min (`detach`) per run.
- **Takeaway:**
  - *Measured:* the official per-view curves (and `detach`'s) do not compensate exposure. Their per-view part is a near-uniform upward shift that grows with input brightness, so it goes in the opposite direction. The pseudo-targets still half-compensate only because the shared curve is concave.
  - *Inferred:* an explicit s_k initialised at log2(m̄/m_k), which already has slope −1, removes that leak by construction. That is the mechanism H2 relies on. The shared dark branch is a large cost that Rung 2 keeps unchanged (plan 3.3: a 2^{−s_k} dark branch is an M2 design question for Bart).
- **Next:** write `M1_vexp_results.md` (Q1 to Q4), update `experiment_protocol.md`, the explainer's H2 note and `CLAUDE.md`, then message Wei.

### 2026-11-09: M1 done: results report, revised H2 criterion, and the sign of Rung 0's curve variation

- **Rung / type:** Rung 2 (M1) · decision + analysis
- **Why:** M1 step 7. Answer Q1 to Q4 in a report, and carry what M1 changes into the protocol and the H2 criterion.
- **What was done:**
  - Wrote `Luminance-GS/Implementation_guides/M1_vexp_results.md` from `results/vexp/summary/`. Numbers as in the previous entry; it adds the varying-set reference table for Rung 2.
  - Added notes, without rewriting old text, to:
    - `docs/experiment_protocol.md`: the set as built, the `results/vexp` root, the RMSE, leak and dark-branch metrics, the H2 reference table, and a correction to "beat the initialisation";
    - explainer sections 8.7 and 8.11 (H2 note);
    - `CLAUDE.md` (H2 line, Rung 0 and Rung 2 rows, docs index).
  - Ticked the plan's "Done when" list.
  - Two extra read-only checks on the local curve snapshots, below.
- **Reproduce:** branch `main`, commit `9344652` (`examples/` clean). The two checks were inline Python on `diagnostics/curves_step*.npz`, `curve_bias` averaged over bins 0 to 29.
- **Results** (*measured*):
  - **Sign of Rung 0's curve variation.** On LOM, the per-view curve bias correlates +0.97 to +1.00 with the view's log2 mean input brightness in all 30 Rung 0 runs (`baseline` and `detach`, seeds 0 to 2). Rung 0 reported only |r|; the variation *follows* brightness, it does not compensate it.
  - **The direction is set early and only grows.** On the varying set (seed 0, both variants), r(bias, u_k) is +0.94 to +0.97 in every scene from step 1000 to step 10000, and at step 1 in four scenes (shrub −0.95). The spread across views grows from about 0 at step 1 to 0.017 (buu) to 0.16 (shrub `detach`) at step 10k.
  - **Pseudo-target consistency in units of the GT floor:** `detach` goes from 0.97–1.72 on LOM to 1.60–8.98 on the varying set; official from 0.69–1.29 to 2.27–6.23.
- **Decision** (recorded in the protocol and the explainer):
  - H2's \|r\| ≥ 0.9 exposure threshold is met by the initialisation alone, so it becomes a sanity check.
  - H2 is carried by bm PSNR against `detach` on the varying set, using that set's own seed noise (`detach` bm sd up to 1.51 dB), together with Rung 2's pseudo-target leak (T4b).
  - To tell Wei.
- **Takeaway** (*inferred*): Rung 2's s_k starts on the compensating side (slope −1) where the official curves sit on the wrong one. A near-zero pseudo-target leak would be a qualitative difference, not only a parameter saving. Why the bias network goes the wrong way is not identified.
- **Next:** message Wei (H2 bar, revised criterion, stratified draws, slide 20's extra check). Then M2: build Rung 2 behind flags. The open design question from plan section 3.3 is Bart's call: a per-view 2^{−s_k} on the dark branch.

### 2026-11-11: M2 start: exposure-aware dark branch (option A), and a review of the M2 plan

- **Rung / type:** Rung 2 (M2) · decision
- **Why:** M1 found that one shared dark branch cannot fit photos up to 2 stops apart. Its fit to the dark input drops from 46.2 to 38.8 dB (pooled, `detach`), by 3.6 to 11.9 dB per scene (source: `Luminance-GS/Implementation_guides/M1_vexp_results.md`, Q4). Rung 2 changes only the curve, so it would inherit this misfit, and a weak H2 result could not be pinned on either part.
- **Decision** (Bart, 2026-11-09, option A; plan: `Luminance-GS/Implementation_guides/M2_rung2_plan.md`):
  - New flag `--dark_branch {shared, measured, model, gains}`, default `shared` (the official code). Otherwise view k's dark render is multiplied by 2^{−s_k} before `loss_regress_low`. `measured` = log2(m̄/m_k), fixed; `model` = Rung 2's own s_k; `gains` = the set's true gains, for diagnosis only.
  - Stop-gradient: `loss_regress_low` never trains s_k, so H3 stays separate.
  - The 2×2 on the varying set: rows are the curve (`detach` or Rung 2), columns the dark branch (shared or exposure-aware): `detach`, `detachexp`, `rung2`, `rung2exp`. The row effect is H2; the column effect is the dark branch's share of the varying-exposure cost.
  - The switch is off on LOM, so H1 is unchanged. It goes slightly beyond the approved plan: tell Wei on 13 Nov.
- **Review** (Claude Code, 2026-11-10, against the code at `c5fa94c`, read-only plus in-memory checks): part A matches the code. Folded into the plan, each marked "review":
  - fixes: the sign in unit test 9 (the synthetic CDFs must be G(min(1, 2^{s_k} x))); milestone numbers (the deck has M4 = the 13 Nov check-in, so the ablations are M5); the LOM-row wording (the content/exposure split is unknown, as M1 found); the guard order in step 1;
  - added: `num_GS` per cell, because the switch also re-weights each view's `L_low` gradient by 2^{−s_k}; a ratio-based speed estimate (M1's 300-step `detach` smoke took 0.63 min, which scales to 21 min against the real 8.1; source `results/vexp/smoke/runs.csv`); same-seed repeats as the reference for the determinism checks; notes on reusing the analysis helpers; the `--ref_root` rule for every root other than `results/rung0`.
- **Reproduce:** branch `main` (Bart chose to stay on it), commit `c5fa94c`, `examples/` clean. No runs and no code changes in this entry.
- **Open, for Bart:**
  - the dark-end alignment of Rung 2's curve loss, before part C. `detach`'s truncating LUT maps level ℓ to about CDF[ℓ−1]; the plan's interpolated fit maps it to about CDF[ℓ], one bin brighter. A one-bin shift of the target removes that (recommended);
  - the H1 rule: plan 6.5 (buu, chair, sofa, bike; not below −2× noise) against the explainer's 8.11 (every scene, within the detectable effect);
  - whether LOM overexposure is part of H1 (a question for Wei).
- **Takeaway** (*inferred*): the measured s_k is off from the true gains by 0.08 to 0.19 stops on this set (`M1_vexp_plan.md`, step 1 table), and darkened views lost tonal levels to 8-bit rounding. So `detachexp`'s dark fit should climb toward 46.2 dB but not reach it.
- **Next:** doc updates (explainer, `CLAUDE.md`, protocol, curve notes, settings, run-batch skill), then part A: the switch, its checks and a 300-step smoke test. Then ask Bart before the 15-run `detachexp` batch (about 2 h).

### 2026-11-11: M2 part A: `--dark_branch` built; smoke test passed after two fixes

- **Rung / type:** Rung 2 (M2) · code
- **Why:** M2 plan part A (steps 1 to 3): build the exposure-aware dark branch decided in the previous entry, and check it before the 15-run `detachexp` batch.
- **What was done:**
  - `simple_trainer_ours.py`:
    - `Config.dark_branch`, default `shared`;
    - `Runner.measure_exposures`: s_k = log2(m̄/m_k) from `trainset[i]`, written to `exposure_init.json`;
    - `Runner.load_gains` and `Runner.dark_scale`;
    - `train()` multiplies `colors_low` by 2^{−s_k} right after the render split. The `model` guard runs before anything is written.
  - `diagnostics.py`: `s_dark` and `fit_psnr_lowrender_exp_vs_input` are the last two columns of `pseudo_targets.csv`. `_load_run_state` asserts the run's `dark_branch` (`MODEL_DEFAULTS`).
  - `rescore_runs.py`: variant names may contain digits, and `MODEL_FLAGS` are passed on from `cfg.json`. `run_rung0.py`: variant `detachexp` = `--detach_pseudo_target --dark_branch measured`.
  - **Two bugs found by the smoke test, both fixed:**
    - `torch.exp2` on CUDA fails in this env: torch 1.13.1 compiles it at run time (NVRTC), and `nvrtc-builtins64_117.dll` is missing. The factor is now exp(−ln2·s).
    - The flag loop in `rescore_runs.py` reused the progress counter `k`. Only the printout was wrong.
- **Reproduce:** branch `main`, commit `c5fa94c` plus uncommitted changes to the four files above. From `Luminance-GS/examples`:
  - `python run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp/smoke_m2 --scenes buu --variants detach detachexp --seeds 0 --max_steps 300`;
  - then `python rescore_runs.py --root ../results/vexp/smoke_m2 --ref_root ../results/rung0`;
  - plus one direct trainer run with `--dark_branch gains` (`buu_detachgains_seed0`).
  - The smoke folders are git-ignored.
- **Results** (*measured*, from the smoke runs' `cfg.json`, `exposure_init.json`, `diagnostics/` and `rescore/`):
  - **Default path unchanged:**
    - `run_rung0.py --dry_run` prints identical commands for the old variants (0 differences);
    - `rescore_runs.py --root ../results/vexp --dry_run` still finds the 30 M1 runs re-scored;
    - the new `detach` run's step-0 loss row equals M1's smoke run to every printed digit, and later rows agree within 2.2e-4 relative.
  - **Exposures:** `s_measured` equals `oracle.json` `s_init` for all 22 buu views (max difference 0.0). `gains` gives −(log2_ratio − mean) within 1.1e-7.
  - **Built-in check:** `mean_pseudo` is identical between `detach` and `detachexp` (max difference 0.0, in `diagnostics/` and `rescore/`). `detach`'s new fit column equals its old one exactly.
  - **Dark fit as trained,** `detachexp` − `detach` (buu, seed 0, 300 steps): +1.89 dB on average, higher on 12 of 22 views. By u:
    - +9.40 dB for u < −0.5 (n = 5);
    - +1.44 for −0.5 ≤ u < 0;
    - −1.80 for 0 ≤ u < 0.5;
    - −0.85 for u ≥ 0.5 (n = 6).
- **Takeaway** (*inferred*):
  - The switch works as designed and leaves the default path and the curve path untouched.
  - At 300 steps there is no densification yet (`num_GS` 1090 in both runs), and the gain is clear only on darkened views. For brightened views the factor (up to 2×) also scales up the immature render's structural error, which absolute-error PSNR penalises.
  - The 10k-step batch decides.
- **Next:** ask Bart before the `detachexp` batch (15 runs, about 2 h). Part B (`rung2.py`, tests, preview) can be written meanwhile, as new files only.

### 2026-11-11: M2 open items decided; `detachexp` batch launched

- **Rung / type:** Rung 2 (M2) · decision + setup
- **Why:** the three open items of the 2026-11-11 review entry, and plan step 4 (the `detachexp` batch).
- **Decisions** (Bart, 2026-11-11):
  1. **Dark-end alignment: the one-bin shift.** Rung 2's curve loss and `cdf` init use T_k = [0, CDF_k[0], …, CDF_k[253]], so every level ≥ 1 reads the same CDF bin as `detach`'s truncating LUT and level 0 stays black. The step 6 fallback is then the smoothness ablation in M5.
  2. **H1 rule: plan 6.5.** In each of buu, chair, sofa and bike, Rung 2 − `detach` in brightness-matched PSNR is not below −2× noise, and SSIM and LPIPS are not worse by more than 2× noise. Shrub is reported but does not decide. This replaces the explainer's 8.11 wording (every scene, "within the detectable effect").
  3. **Overexposure in H1:** pending Wei (13 Nov). Until then H1 is tested on low light only.
  - Recorded in `M2_rung2_plan.md` (header, 2.2, step 6, 6.5, risk 1, section 9), the explainer (8.6, 8.11, Q8, Q15), `docs/experiment_protocol.md`, `docs/curve_estimation.md` and `CLAUDE.md` (H1 line).
- **Setup:** Bart committed part A as `b8b811a`. With Bart's go-ahead, Claude started the batch in the background at 14:17 (pre-flight: GPU free, 3.9 TB free, dry run 15 runs and 0 done, sleep on AC already 0).
- **Reproduce:** branch `main`, commit `b8b811a`. From `Luminance-GS/examples`: `python -u run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants detachexp --seeds 0 1 2`, console in `results/vexp/batch_console_detachexp.log` (git-ignored).
- **Results:** pending (batch running).
- **Next:**
  - After the batch: re-score with `--ref_root ../results/rung0`, quick look (`summarize_runs.py`, `detach` vs `detachexp`), and a results entry.
  - Part B is written but not yet logged (`rung2.py`, `test_rung2.py`, `rung2_preview.py`; uncommitted). It gets its own entry once the full preview has finished, together with the shape-prior finding from its first run.

### 2026-11-11: M2 part B: Rung 2 module, tests and preview; the dropped shape prior breaks H1's premise

- **Rung / type:** Rung 2 (M2) · code + experiment (CPU only, no 3DGS)
- **Why:** plan steps 5 and 6: build Rung 2 as new files and preview its curve before any GPU run.
- **What was done:** `rung2.py` (`ExposureCurve`, knots, `cdf` init, `curve_loss`, one-bin `hist_target`); `test_rung2.py` (13 tests: the plan's 10 plus target/round trip, `used_range_max`, alignment against `tools.LUT_mapping`); `rung2_preview.py` (replays 10k steps of 10·L_curve per view with the trainer's optimisers, plus a full-batch optimum). After the first run, two EXPLORATORY configs (not in the plan): the official shape-prior term 0.5[mse(p, X) + 0.01 mse(p, T_k)] with one learned global gamma, on the shared F (`priorF`) or on each composed curve (`priorL`).
- **Reproduce:** branch `main`, commit `b8b811a` plus the three new (untracked) files. From `examples/`: `python test_rung2.py`; `python rung2_preview.py` (lr 1e-3, `results/rung2/preview/`, 920 s); `python rung2_preview.py --lr_F 1e-2 --out ../results/rung2/preview_lrF1e-2` (918 s). Seed 0, CPU, 2 threads, during the batch.
- **Results** (*measured*; sources: the two `tables.md`):
  - Tests 13/13. Synthetic recovery of s within 0.0001 stops; shifted target vs official LUT at levels 1-16 max 0.0015 (unshifted 0.098).
  - **Shape prior:** `detach`'s seed-0 curves sit at (HE-CDF + pseudo curve)/2: mean |diff| 0.009-0.020, against 0.034-0.119 from either alone (buu, bike, sofa on LOM; buu varying). The plan's L_curve ("L_hist minus the shape-prior term") therefore fits pure HE, a different target.
  - P5 machinery check: `detach`'s own curves through the preview's code reproduce its re-scored `pseudo_psnr_gtmean` within 3.8e-6 dB (buu LOM, 22 views).
  - Plan default (`quadratic-cdf`), LOM, pseudo-target bm PSNR − `detach`'s (P5, diagnostic only): buu −10.85, chair −7.00, sofa −12.81, bike −8.45, shrub +1.50 dB; P5 rule fires. Same at lr 1e-2. Applied-curve distance to `detach` (P4, training photos only) 32-46 levels.
  - `priorF` at lr 1e-2: γ 0.164/0.108/0.136/0.075/0.077 vs `detach` mean γ 0.195/0.095/0.149/0.065/0.068; distance to `detach` on LOM 5.4-14.3 levels; P5 bm gap LOM −0.07/+0.06/−0.19/+0.00/+0.22, varying −0.50/+2.07/+1.10/+0.60/+1.61. At lr 1e-3 it cannot reach that (gap −5.8 to −11.3 on four scenes).
  - Pseudo-target leak (P3): default +0.007 to +0.098, `priorF` −0.003 to +0.029, `priorL` +0.086 to +0.122; M1 `detach` +0.36 to +0.65.
  - Plan rules: knots stay quadratic (usedrange −8.4%/−9.1%, < 30%); lr gap ≤ 2.64% (1e-3), ≤ 0.33% (1e-2). The identity init never comes within 0.01 of the `cdf` F at either lr.
- **Takeaway:**
  - *Measured:* the H2 mechanism holds in the replay (leak near 0, s_k tracking the gains with slope −0.89 to −1.04).
  - *Inferred:* H1 as planned would compare different targets. One global gamma on F (K + N + 1 parameters) reproduces `detach`'s targets on LOM. F needs lr ≈ 1e-2, because steps on softplus increments move it far less than the official curve's direct steps.
  - The one-bin shift was premised on `detach` ≈ CDF[ℓ−1]. That premise fails at the dark end, where the prior dominates. Level 0 still differs: `detach` maps it to 68-86 levels on chair, bike and shrub, and F(0) = 0 maps it to 0.
- **Next:** Bart decides the curve-loss default (prior on F with one gamma, lr 1e-2; or as planned), and whether to revisit the one-bin shift. Then part C, and a final preview run with the decided default. P5 never chose anything here; it agrees with the training-photo distance.

### 2026-11-11: M2 step 4: `detachexp` on the varying-exposure set (first dark-branch column effect)

- **Rung / type:** Rung 2 (M2) · experiment
- **Why:** plan step 4. Measures the exposure-aware dark branch's effect for the `detach` curve before any Rung 2 run. This is the batch launched in the decisions entry above.
- **What was done:** 15 runs (5 scenes × seeds 0-2), all `ok`, 7.5-9.8 min (mean 8.3; M1 `detach` 8.1), batch 14:17-16:22. Re-scored against `results/rung0/<scene>_baseline_seed0` depth, about 9 s per run. Quick look only: `summarize_runs.py --variants detach detachexp --reference detach`, plus two read-only scratch scripts for dark fit, `num_GS` and pooled means. `cfg.json` and re-score flags were checked for all 15 runs.
- **Reproduce:** branch `main`, commit `b8b811a` (the untracked part B files are not imported). From `Luminance-GS/examples`: `python -u run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants detachexp --seeds 0 1 2`, then `python rescore_runs.py --root ../results/vexp --ref_root ../results/rung0`. Consoles in `results/vexp/batch_console_detachexp*.log` (git-ignored).
- **Results** (*measured*). Each cell is `detachexp` − `detach`, paired by seed, with ×noise = mean Δ / pooled seed sd. Dark fit = mean PSNR of the dark render, as L_low sees it, against the input. Sources: each run's `rescore/val_summary.json`, `rescore/pseudo_targets.csv` and `stats/val_step9999.json`.

  | Scene | bm PSNR | raw PSNR | SSIM | LPIPS | dark fit: shared → exp (LOM `detach`) | num_GS |
  |---|---|---|---|---|---|---|
  | buu | −0.24 (−0.2×) | −1.13 (−2.0×) | +0.0222 (+2.2×) | −0.0351 (−2.1×) | 41.18 → 42.41 (46.25), +1.2× | −31.5% (−4.7×) |
  | chair | +0.47 (+0.8×) | +0.67 (+0.6×) | +0.0213 (+1.2×) | −0.0437 (−1.2×) | 38.02 → 46.74 (49.02), +8.5× | −26.7% (−2.5×) |
  | sofa | +0.53 (+0.5×) | +1.88 (+0.9×) | +0.0130 (+1.2×) | −0.0024 (−0.1×) | 35.57 → 45.44 (47.42), +6.6× | −23.3% (−3.7×) |
  | bike | +0.42 (+1.4×) | +0.69 (+0.8×) | +0.0263 (+1.7×) | −0.0052 (−0.5×) | 41.86 → 47.30 (47.72), +12.4× | −16.5% (−7.5×) |
  | shrub | +0.11 (+3.4×) | −0.07 (−0.5×) | +0.0049 (+3.6×) | −0.0052 (−3.9×) | 37.11 → 40.68 (40.81), +15.3× | −5.0% (−2.4×) |
  | pooled | 21.03 → 21.28, +0.26 (+0.5×) | +0.41 (+0.5×) | +0.0176 (+1.9×) | −0.0183 (−1.4×) | 38.75 → 44.52 (46.24), +17.9× | |

  - Built-in check (plan 2.1, 6.1): same-seed pseudo-targets are identical; the largest |Δ log2 `mean_pseudo`| is 0.0000 in all 15 pairs.
  - Pooled seed sd shrinks: bm PSNR 0.72 → 0.31, raw 1.15 → 0.25, SSIM 0.0126 → 0.0019, LPIPS 0.0167 → 0.0069.
  - Per-view dark-fit gain vs |u_k|: r = 0.18 on buu, 0.53-0.74 on the others.
  - Colour, same table: bike hue error −3.35° (−2.5×). The saturation ratio moves away from 1 on bike (−0.024, −4.4×) and buu (0.940 → 0.847, −2.2×).
- **Takeaway:**
  - *Measured:* the switch does its job. Dark fit is +5.8 dB pooled, real in chair, sofa, bike and shrub. On buu, `detach`'s own dark fit varies 1.5 dB across seeds, so buu's +1.2 dB is not detectable. Pooled, the fit ends 1.7 dB below LOM: buu −3.8, chair −2.3, sofa −2.0, bike −0.4, shrub −0.1.
  - *Measured:* SSIM and LPIPS improve in all five scenes, but only shrub (all three metrics) and buu (SSIM, LPIPS) pass 2×. Pooled, nothing passes 2× (SSIM +1.9×). Brightness-matched PSNR does not move beyond noise except on shrub, +0.11 dB.
  - *Measured:* `detachexp` grows 5-32% fewer Gaussians, real in all five scenes. *Inferred:* with the shared dark branch, extra Gaussians absorb the exposure mismatch between views. The column effect is therefore not only "better fit", as review item 7 predicted.
  - *Inferred:* the smaller seed noise in the exposure-aware column lowers the detectable effect for `rung2exp` − `detachexp`. The bar in that column is 21.28 dB bm pooled.
  - Plan 5.3 `detachgains` ("dark fit more than 2 dB below LOM"): not met pooled (1.7 dB), met on buu and chair individually. It runs only with Bart's OK.
- **Next:** send Wei this column effect (plan step 4). Bart decides the Rung 2 curve-loss default (part B entry above), then part C and M3.

### 2026-11-13: Rung 2 curve loss keeps the shape prior (one global gamma on F); part B choices confirmed

- **Rung / type:** Rung 2 (M2) · decision
- **Why:** the open items of the 2026-11-11 part B entry. Plan step 6's stop rule had fired, and part C waited on these choices.
- **Decisions** (Bart, 2026-11-13):
  1. **Shape prior kept, as one learned global γ on the shared F** (`--rung2_prior F`, the default). L_curve gains the official term 0.5·[mse(p, F) + 0.01·mse(p, T_k)], with p = clamp(x, 1e-3, 1)^γ and γ = exp(ρ) starting at 1. Parameters: K + N + 1.
     - *Reason:* in the official loss the HE weight drops to 0.5 at step 3000, and from then on the best curve sits halfway between the HE-CDF and the gamma curve. `detach`'s curves sit there. Dropping the prior (the plan's 2.2 "L_hist minus the shape-prior term") changed what Rung 2 is trained toward, so H1 would have failed for that reason alone. Bart: a mistake in the plan, and a fix to it rather than tuning on the normal-light images.
     - *Transparency:* the P5 flag, which uses the normal-light images, is what prompted the investigation. The decision rests on the official loss and on training-photo evidence: the decomposition of `detach`'s curves and the P4 applied-curve distance.
     - *Not the official form* (`priorL`, the prior on each view's curve): it leaks (+0.09 to +0.12) and pulls s_k toward 0.
     - Tell Wei: the prior puts back a piece the agreed design had removed.
  2. **Learning rate of F and γ:** by plan step 6's own rule, applied with the prior on: final objective within 5% of the full-batch optimum, trying 1e-3, then 3e-3, then 1e-2. Bart asked that closeness to `detach` stay out of the justification, because it leans toward the answer H1 tests. s stays at 1e-3. Result: next entry.
  3. **Knots: quadratic**, the pre-registered rule (`usedrange` −8.4% / −9.1%, below 30%). The `cdf` init stays (the identity init never converged).
  4. **One-bin shift: kept.** A learnable black level is an M5 ablation only, as a fallback if M3 shows a problem at level 0.
  5. **`detachgains`: not now.**
- **Recorded in:** `M2_rung2_plan.md` (2.2 note, 7.1, 8.4), `CLAUDE.md`, `docs/curve_estimation.md` ("Rung 2 as built"), explainer 8.6 and the 10. TL;DR, `docs/experiment_protocol.md`.
- **Next:** part C and the final preview with the learning-rate ladder (entries below), then ask Bart before M3.

### 2026-11-13: M2 step 6, final preview: the learning-rate rule with the prior on picks 1e-2

- **Rung / type:** Rung 2 (M2) · experiment (CPU only, no 3DGS)
- **Why:** Bart's condition on the learning rate (entry above), and the preview of the decided default.
- **What was done:**
  - `rung2_preview.py` reworked. The default is `quadratic-cdf-priorF`, using the prior inside `ExposureCurve`, the trainer's own code. It is replayed at lr_F 1e-3, 3e-3 and 1e-2 (F and γ; s at 1e-3). Around it: `usedrange`, the identity init, the unshifted target, no prior, and `priorL`.
  - First, a scratch check: the plan's full-batch optimum (3k steps at 1e-2) is not converged with the prior. Bike LOM gives 5.012e-3 against 4.4295e-3 at 30k steps, 13% above. So the optimum is now 10k steps at 3e-2 (within 0.013% of 30k), or a polish of the best replay if that ends lower.
- **Reproduce:** branch `main`, commit `9b9e070` plus uncommitted `rung2.py` and `rung2_preview.py`. From `examples/`: `python rung2_preview.py --threads 4` (1,286 s, seed 0), writing `results/rung2/preview_final/`.
- **Results** (*measured* on the replay; source `results/rung2/preview_final/tables.md`):
  - **Ladder** (largest gap above the optimum over 5 scenes × 2 sets): 1e-3 +201.5%; 3e-3 +7.0% (bike +6.2% LOM, +7.0% varying; the others +0.9 to +3.8%); 1e-2 +0.82%. The rule picks **1e-2**.
  - **Knots:** `usedrange` −0.3%, so quadratic stays. **Init:** the identity init never comes within 0.01, so `cdf` stays.
  - **Default at 1e-2:**
    - γ 0.164/0.108/0.136/0.075/0.077, the same on both sets within 0.001.
    - Leak (P3) −0.003 to +0.029. s_k against u_k: slope −0.91 to −1.04, paired RMSE 0.010–0.037.
    - Applied-curve distance to `detach` on LOM (P4): 5.4–14.3 levels. Unshifted with the prior: 6.9–15.3. No prior: 32–46.
  - **P5 (diagnostic only), bm gap to `detach`:**
    - LOM −0.07/+0.06/−0.19/+0.00/+0.22 dB; varying set −0.50/+2.07/+1.10/+0.60/+1.61 dB.
    - The flag fires on buu and sofa when measured against `detach`'s pseudo-target seed sd (0.02 and 0.00 dB). Against H1's noise (`detach`'s validation bm sd, 0.25 and 0.40 dB) the gaps are 0.3× and 0.5×.
  - **Visual (scratch):** bike view 29 through the final replayed F looks the same as `detach`'s pseudo-target, noise included. Input levels 0/1/2/8/16 map to 0/80/89/193/227.
- **Takeaway:**
  - *Measured:* the plan's own learning-rate rule, applied with the prior on, picks 1e-2. At 1e-3, F and γ cannot reach their optimum in 10k steps; at 3e-3 they fall short on bike.
  - With the prior, the shifted target is still closer to `detach` than the unshifted one in every LOM scene (training photos only).
  - P5 changed nothing.
- **Next:** part C (next entry), then Bart's go for M3.

### 2026-11-13: M2 part C: Rung 2 in the trainer (`--curve_model rung2`); regression and smoke checks passed

- **Rung / type:** Rung 2 (M2) · code + setup
- **Why:** plan steps 7 to 9.
- **What was done:**
  - `rung2.py`: the prior inside `ExposureCurve` (`prior`, `rho`, `gamma`, `prior_curve`, `loss`, `f_params`), and `curve_loss(prior=...)`. New test 14: the prior term equals the official algebra, and with the prior on F, s gets no gradient from it. 14/14 tests pass.
  - Trainer:
    - `Config` gains `curve_model` and the `rung2_*` flags; every default reproduces the official code, and `rung2_lr_F` defaults to 1e-2. The trainer asserts that `MODEL_DEFAULTS` equals the `Config` defaults.
    - New: the guards, `build_rung2`, `rung2_forward`, Rung 2's loss in `train()`, schedulers built over every curve-side optimiser, the gauge projection, end-of-run asserts, and `grad_check_rung2`.
  - `diagnostics.py`: Rung 2 branches (snapshot keys, `rung2_state.json`, `exposures_by_step.csv`, curve-state save and load). `rescore_runs.py`: `MODEL_FLAGS`. `run_rung0.py`: variants `rung2`, `rung2exp` and `rung2att`, refused in `results/rung0`.
- **Reproduce:** branch `main`, commit `9b9e070` plus uncommitted changes to these files. From `examples/`, all into git-ignored smoke folders:
  - `run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp/smoke_m2 --scenes buu --variants rung2 rung2exp rung2att --seeds 0 --max_steps 300`;
  - `run_rung0.py --root ../results/rung2/smoke_m2 --scenes buu bike --variants rung2 --seeds 0 --max_steps 300`;
  - a `detach` smoke into `results/vexp/smoke_m2c`;
  - re-scores with `--ref_root ../results/rung0`;
  - 20-step `--grad_check` runs.
- **Results** (*measured*):
  - **Default path unchanged:**
    - The runner's dry-run commands are identical to HEAD's.
    - Re-scores of `results/vexp/buu_detach_seed0` and `results/rung0/buu_baseline_seed0` with the new code are bit-identical to their `rescore/` outputs (max |diff| 0 in every shared column and key).
    - The 300-step `detach` loss log is identical at step 0 (`loss_regress_low` 0.2573000490665436). Steps 100–200 are within 1e-5, the same gap as between the two older smokes.
  - **Rung 2 smokes (all `ok`):**
    - 55 parameters for buu (32 + 22 + 1) and 69 for bike. |mean s| ≤ 2.2e-8, F strictly increasing, `s_init` equal to `oracle.json` within 2.7e-8.
    - `rung2` and `rung2exp` with the same seed: s, F, γ and `mean_pseudo` are bit-identical.
    - `fit_exposure_form` on `curve_adj` recovers the run's own s_k within 0.0008–0.0034 stops. The re-scored `mean_pseudo` is identical to the run's.
  - **grad_check:**
    - `rung2`: L_enh and L_low send nothing to θ, s or ρ.
    - `rung2att`: s gets 0.239 from L_enh; θ and ρ get nothing.
    - `rung2exp`: s gets nothing from L_low.
    - Official `detach`: the output is unchanged.
  - **Speed:** 300-step smokes take 0.51–0.59 min for `rung2`, against 0.62 for `detach`.
- **Takeaway:**
  - Part C is done, so M2 is complete apart from Bart's commit.
  - *Inferred:* about 6.6–7.7 min per 10k-step Rung 2 run, so M3 (45 runs) takes about 5–6 h.
  - The 300-step bike pseudo-target is mid-trajectory (γ 0.54), so the dark end is judged from the preview, not from the smoke image.
- **Next:** Bart's go for the M3 batch (plan 5.1, with the sleep check). Tell Wei that the prior is back.

### 2026-11-14: P5 flag on the final preview cleared; M3 batch launched

- **Rung / type:** Rung 2 (M2 → M3) · decision + setup
- **Why:** plan step 6 says to stop and ask Bart when P5 flags two or more LOM scenes. The final preview (entry of 2026-11-13) flagged buu and sofa.
- **Decision** (Bart, 2026-11-14): **confirmed, proceed with the default.**
  - The plan's "LOM's brightness-matched seed noise" means `detach`'s *validation* noise, the noise H1 is judged against.
  - Against that bar the pseudo-target gaps are small. Buu: −0.07 dB against a validation bm sd of 0.25 dB, i.e. −0.3×. Sofa: −0.19 dB against 0.40 dB, i.e. −0.5×. Source of the sd: `results/rung0/<scene>_detach_seed{0,1,2}/rescore/val_summary.json`.
  - **Doc vs code (rule 8):** `rung2_preview.py` divides by `detach`'s *pseudo-target* bm PSNR sd instead: 0.02 dB (buu) and 0.00 dB (sofa). The same gaps then read −4.7× and about −700×, which is why the flag fired. `results/rung2/preview_final/` stays as written.
  - P5 chose nothing; the default is unchanged.
- **Setup:** Bart committed parts B and C as `c304662` and approved M3. At his request (option b of the run-batch skill), Claude started the plan's four commands as one background process at 17:18.
  - Pre-flight: tree clean; all 10 data folders complete; GPU free; 3.9 TB free; sleep on AC already 0 (never); dry runs list 10 + 5 + 20 + 10 = 45 runs, none done.
  - The first run printed 55 curve parameters with the decided defaults.
- **Reproduce:** branch `main`, commit `c304662`. From `Luminance-GS/examples`, in order:
  - `python -u run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants rung2 rung2exp --seeds 0`
  - `python -u run_rung0.py --root ../results/rung2 --variants rung2 --seeds 0`
  - the same two with `--seeds 1 2`

  Consoles in `results/{vexp,rung2}/batch_console_m3_{seed0,seeds12}.log` (git-ignored).
- **Results:** pending. *Inferred* estimate: seed 0 done about 19:00–19:15, all 45 runs about 22:15–23:05.
- **Next:** at seed 0, re-score those runs with `--ref_root ../results/rung0`, then run `rung2_analyze.py --seeds 0` (`results/rung2/summary_seed0/`). After all seeds, re-score and run the full analysis.

### 2026-11-14: M3 results: H2 supported; H1 fails on bike by the pre-registered rule

- **Rung / type:** Rung 2 (M3) · experiment + code (analysis)
- **Why:** plan sections 5 and 6: the 2×2 on the varying-exposure set (H2) and Rung 2 on LOM (H1). This is the batch launched in the entry above.
- **What was done:**
  - **Batch:** all 45 runs `ok`, 17:18 to 20:48, 3.7–7.0 min per run (mean 4.67; the estimate of 6.6–7.7 was too high).
  - **Re-score:** every run re-scored against `results/rung0/<scene>_baseline_seed0` depth. The 15 seed-0 runs were re-scored at 20:35–20:38 while the last LOM runs trained, so the wall times of `sofa_rung2_seed2` and `bike_rung2_seed2` may be about 0.2–0.3 min high.
  - **`rung2_analyze.py` (new, CPU only, plan section 6):** tables R1–R6, the 6.5 decision rules, figures 1–6, and a seed-0 mode. Tested three ways:
    - `--selftest`: the Rung 2 cells are copies of `detach`/`detachexp`, and every curve-model effect came out exactly 0.
    - `--smoke`: runs on the 300-step smoke runs.
    - On the real runs it reproduces M1's T1 means, paired leak and dark-fit slopes exactly (difference 0).
  - **Integrity:**
    - `rung2` vs `rung2exp`, same seed: s, F and pseudo-targets bit-identical in all 15 pairs.
    - `fit_exposure_form` on `curve_adj` recovers each run's own s_k within 0.0066 stops.
    - The trainer's s_k match the preview's within 0.0044 stops.
- **Reproduce:** runs at commit `c304662`. From `examples/` (the script is uncommitted): `python rung2_analyze.py` (all seeds, 103 s) and `python rung2_analyze.py --seeds 0`.
- **Results** (*measured*; source `results/rung2/summary/tables.md`; seed-0 snapshot in `summary_seed0/`). Values are rung2 − detach on LOM, paired by seed (×noise, * = real):

  | Scene | bm PSNR | raw PSNR | SSIM | LPIPS | H1 rule |
  |---|---|---|---|---|---|
  | buu | −0.12 (−0.5×) | −1.54 (−3.8×) * | −0.0071 (−2.0×) | −0.0202 (−2.3×) * | meets |
  | chair | +0.40 (+2.0×) | +1.07 (+4.5×) * | +0.0065 (+7.7×) * | −0.0164 (−7.6×) * | meets |
  | sofa | −0.39 (−1.1×) | −0.34 (−1.0×) | −0.0002 (−0.1×) | −0.0090 (−1.3×) | meets |
  | bike | −0.15 (−3.8×) * | +0.33 (+4.2×) * | −0.0004 (−0.1×) | +0.0076 (+1.4×) | **fails: bm PSNR** |
  | shrub (reported only) | +0.16 (+0.5×) | +0.15 (+0.3×) | −0.0076 (−2.4×) * | +0.0498 (+1.3×) | — |
  | pooled | −0.02 (−0.3×) | −0.07 (−0.5×) | −0.0018 (−1.2×) | +0.0023 (+0.3×) | — |

  - **H1 extras (LOM, pooled):**
    - Pseudo-target bm PSNR 23.80 vs 23.80.
    - Hue error +1.23° (+4.7×, worse), mostly bike: 38.5° vs 31.8°, +6.75° (+3.3×). Angle error −0.48° (−2.7×, better).
    - Curve parameters 55–76 vs about 255k; 4.6 vs 7.8 min per run.
  - **H2, varying set, pooled factorial:**
    - Curve-model main effect: bm PSNR **+2.11 dB (+5.3×)**, raw +1.35 (+2.3×), SSIM +0.0155 (+2.3×), LPIPS −0.0242 (−2.5×).
    - Per scene, bm PSNR: buu +1.84 (+1.6×), chair +3.59 (+7.6×), sofa +2.95 (+3.5×), bike +0.56 (+2.7×), shrub +1.64 (+67.7×; LPIPS +0.054 worse).
    - Shared column +2.09 (+4.0×); exposure-aware column +2.14 (+9.1×). Dark-branch main effect +0.28 (+0.7×); interaction +0.05 (+0.1×).
    - Cells, bm PSNR: `detach` 21.03 ± 0.72, `detachexp` 21.28 ± 0.31, `rung2` 23.11 ± 0.11, `rung2exp` 23.42 ± 0.12.
  - **Mechanism:**
    - Paired pseudo-target leak: `rung2` 0.012 vs `detach` 0.512, a difference of −0.500 (−720×). Render leak 0.004 vs 0.222.
    - Rung 2's s_k: slope −1.00, paired RMSE 0.018 stops (init 0.011, oracle 0.052, `detach` post-hoc 0.726).
    - Dark fit: `rung2` 37.24 → `rung2exp` 44.87 dB (+7.63, +50.6×); LOM level 46.14.
- **Takeaway:**
  - **H2: supported** by the pre-registered rule. The main effect is real and positive and LPIPS is not worse. It is positive in all four non-shrub scenes (buu alone at +1.6×) and real in both dark-branch columns. The mechanism criterion also holds: the leak is near 0 and below `detach`'s.
  - **H1: not supported** by the pre-registered rule. Buu, chair and sofa meet it. Bike fails on brightness-matched PSNR by 0.15 dB, which is −3.8× because bike's seed noise is only 0.04 dB. Pooled, the two models agree (−0.02 dB, −0.3×). The rule is reported as written, not reinterpreted.
  - *Inferred:* Rung 2 is nearly insensitive to the exposure variation. Its pooled bm PSNR is 23.23 on LOM and 23.11 on the varying set, while `detach` drops from 23.25 to 21.03 (unpaired cell means from R1a and R3). Rung 2's seed sd on the varying set is also 0.11 against `detach`'s 0.72.
  - *Inferred, untested:* possible bike causes are the dark end (level 0 maps to 0, against `detach`'s 84 levels; risk 1) and the hue shift.
- **Next:**
  - Bart decides on H1 follow-up. Plan 5.3 pre-declares only an identity-init head-start check for a borderline H1 (5 runs; about 25 min at Rung 2's speed). The learnable black level is an M5 fallback.
  - `Rung2_results.md` by hand (Q1–Q5); send Wei the results.
  - M5: H3 (`rung2att`).

### 2026-11-15: H1 reported as not supported; head-start check launched, with its reading fixed before results

- **Rung / type:** Rung 2 (M3) · decision + setup
- **Decision** (Bart, 2026-11-15): options 1 and 2 of the H1 follow-up.
  1. H1 is reported as **not supported**, as the pre-registered rule says.
  2. The plan's pre-declared conditional run (plan 5.3, risk 5) is done.
- **What was done:**
  - **New variant:** `rung2id` in `run_rung0.py` = `--curve_model rung2 --rung2_F_init identity`, added to `NOT_IN_RUNG0`. Existing variants are unchanged.
  - **Smoke run:** `results/rung2/smoke_m2/buu_rung2id_seed0`, 300 steps, 0.5 min. The log prints "F init identity". End checks: |mean s| = 2.7e-09, F strictly increasing, 55 curve parameters.
  - **Launch:** Claude started the 5 runs at 12:43 in the background. Pre-flight: GPU free, sleep on AC 0. Console: `results/rung2/batch_console_rung2id.log` (git-ignored).
- **Reproduce:** branch `main`, commit `3bf7477` plus the uncommitted `run_rung0.py` change. From `examples/`: `python run_rung0.py --root ../results/rung2 --variants rung2id --seeds 0`.
- **Reading, fixed before any result** (plan 5.3 gives none):
  - **Comparisons:** seed 0, `rung2id` − `rung2` and `rung2id` − `detach`, per scene and pooled, in bm PSNR, raw PSNR, SSIM and LPIPS. With one seed there is no "real": each difference sits next to the 3-seed sd of the M3 cells. Also reported: how far the identity-init F ends from the `cdf`-init F, and the s_k.
  - **The check cannot change the H1 verdict:** the rule applies to the pre-registered default (`cdf` init).
  - **If the head start explains bike:** `rung2id` − `rung2` is above 2× `rung2`'s bike sd (0.03 dB) and closes most of the −0.15 dB gap to `detach`. That would make the `cdf` head start a likely contributor (*inferred*, one seed).
  - **If it doesn't:** the difference stays within about 2× that sd.
  - **Caveat:** the curve-only preview never brought the identity init within 0.01 of the `cdf` F. A difference could therefore also come from a different final F, not only from the head start, so the F gap is reported alongside.
- **Also measured while it runs** (existing runs, CPU only; for `Rung2_results.md`):
  - **Bike margin:** bm PSNR −0.155 dB against a bar of −0.082 dB (2 × 0.041). All three seeds are negative (−0.11, −0.24, −0.11). The six runs separate fully (Mann-Whitney exact p = 0.10, the smallest possible with 3 vs 3).
  - **Noise uncertainty:** from 4 degrees of freedom, the 95% interval for the noise is 0.025–0.118 dB.
  - **Near miss:** buu's SSIM passes at −1.96× noise (bar −2×).
  - **Bike, training views:** the pseudo-targets are as good as `detach`'s (bm +0.002 dB). The render fits them as well (+0.07 dB, 1.7×). The render's bm PSNR against GT is still −0.165 dB (−3.8×), the same gap as on validation, so it is not a generalisation effect.
  - **Correction (rule 4):** the entry above names the dark end as a possible bike cause, and Claude's 2026-11-14 message called the black level the more likely lever. The evidence now weakens this (*inferred*):
    - only 0.8% of bike's training pixels sit at level 0, against 14.1% on shrub, where Rung 2 is not worse (+0.16 dB);
    - bike's pseudo-target bm PSNR is equal.

    The 84-level figure is right: `detach`'s bike curve maps level 0 to 83–85 of 255; Rung 2 maps it to 0.
- **Results:** pending.
- **Next:** re-score with `--ref_root ../results/rung0`, compare as fixed above, then write `Rung2_results.md`.

### 2026-11-15: Head-start check: the identity init of F changes Rung 2's LOM result (+0.31 dB pooled, one seed); H1 verdict unchanged

- **Rung / type:** Rung 2 (M3, plan 5.3) · experiment + code (analysis)
- **Why:** the conditional run of the entry above, with the reading fixed there before any result.
- **What was done:**
  - **Runs:** 5 runs `ok`, 12:45–13:08, 3.7–6.5 min each.
  - **Re-score:** done with `--ref_root ../results/rung0`, 7–8 s per run.
  - **New script `rung2_headstart.py`** (CPU only): it checks the inputs first. Each run must be `ok` and re-scored against `rung0/<scene>_baseline_seed0`, and its cfg must equal the `rung2` seed-0 run's except for `rung2_F_init`. It writes `results/rung2/summary_headstart/`. Its `--selftest` reads `rung2id` from `rung2` seed 0, and every difference came out exactly 0.
  - **`Rung2_results.md` written** (Q1–Q5, with the long H1 section).
- **Reproduce:** branch `main`, commit `3bf7477` plus the uncommitted `run_rung0.py` (variant `rung2id`) and the new `rung2_headstart.py`. From `examples/`:
  - `python run_rung0.py --root ../results/rung2 --variants rung2id --seeds 0`
  - `python rescore_runs.py --root ../results/rung2 --ref_root ../results/rung0`
  - `python rung2_headstart.py`
- **Results** (*measured*, seed 0; M3's 3-seed sd in brackets; source `results/rung2/summary_headstart/tables.md`):

  | Scene | rung2id − rung2, bm PSNR | rung2id − detach, bm PSNR | rung2id − rung2, raw PSNR | SSIM | LPIPS |
  |---|---|---|---|---|---|
  | buu | +0.80 [0.20] | +0.38 [0.25] | +0.32 | +0.0120 | −0.0213 |
  | chair | −0.01 [0.26] | +0.63 [0.12] | +0.07 | +0.0100 | −0.0114 |
  | sofa | +0.49 [0.27] | +0.18 [0.40] | +0.11 | +0.0039 | −0.0029 |
  | bike | +0.25 [0.03] | +0.14 [0.05] | −0.13 | +0.0297 | −0.0012 |
  | shrub | +0.00 [0.03] | +0.54 [0.50] | +0.02 | −0.0038 | +0.0016 |
  | pooled | +0.31 [0.07] | +0.37 [0.07] | +0.08 | +0.0104 | −0.0070 |

  - **Hue error:** −1.84° pooled; on bike −3.84°, down to `detach`'s 33.7°.
  - **Pseudo-targets on the training views** move by +0.85, +0.27, +1.11, +0.33 and −0.01 dB bm PSNR (buu, chair, sofa, bike, shrub).
  - **F gap:** the identity-init F never comes within 0.01 of the `cdf`-init F. At 10k steps it is 8–13 levels away, mostly at levels 1–2 (bike: level 1 → 66 against 79), and still closing (bike 0.065 at 5k, 0.051 at 10k).
  - **Training objective:** the curve loss ends 0.5–1.6% *higher* with the identity init in all five scenes.
- **Takeaway:**
  - **By the pre-declared reading:** the head start is a likely contributor to the bike gap (*inferred*, one seed). Bike's +0.253 dB exceeds both 2 × 0.034 and half the 0.155 dB gap.
  - **The init changes where F ends up, not only how fast it gets there.** The identity-init curve stays less lifted at levels 1–2, and the ground truth prefers it.
  - *Inferred:* the equalisation target over-lifts the deepest shadows. An early-stopped curve does better there, as `CLAUDE.md`'s Rung 1 note on the HE-CDF's dark-end jump anticipated.
  - **H1 is still not supported** (pre-registered default).
  - **The identity init is not adopted.** `cdf` was chosen by the plan's training-photo rule, the training objective still prefers it, and the identity init wins only on ground-truth metrics. Any identity-init result is exploratory and labelled post hoc.
  - **Correction of the entry above:** the dark end does matter for bike, but at levels 1–2, not at level 0. Both inits keep F(0) = 0.
- **Next:** Bart decides whether to confirm with seeds 1 and 2 (`rung2id` on LOM, 10 runs, about 45 min; exploratory). Send Wei M3 plus this check. In M5, the dark-end levers that use training photos only (smoothness λ, K and knot spacing) come before any F-init ablation.

### 2026-11-16: Identity-init confirmation (seeds 1 and 2) launched, with its reading fixed before results

- **Rung / type:** Rung 2 (M3 follow-up) · decision + setup. **Exploratory:** the setting was picked after seeing seed-0 validation results.
- **Decision** (Bart, 2026-11-16): confirm the identity init with seeds 1 and 2 on LOM. That is 10 runs, about 45 min.
- **Setup:**
  - `rung2id` with seeds 1 and 2, `results/rung2/`. The flag set is unchanged from the 2026-11-15 smoke run.
  - Pre-flight: HEAD `993636e`, tree clean except `.vscode/`, GPU free, sleep on AC 0, 3.6 TB free. The dry run lists 10 runs.
  - Claude started the batch in the background at 21:23. Console: `results/rung2/batch_console_rung2id_s12.log`.
- **Reproduce:** from `examples/`, `python run_rung0.py --root ../results/rung2 --variants rung2id --seeds 1 2`, then `python rescore_runs.py --root ../results/rung2 --ref_root ../results/rung0`.
- **Reading, fixed before any result:**
  - **Comparisons:** paired by seed, seeds 0–2, `rung2id` − `rung2` (the init effect) and `rung2id` − `detach`. Per scene, pooled and pooled without shrub: bm PSNR, raw PSNR, SSIM, LPIPS and hue error. Noise is sqrt(mean of the two arms' seed variances), and an effect is real above 2× (protocol).
  - **Clean replication:** seed 0 chose the question, so seeds 1 and 2 alone are also reported (mean of 2, next to the 3-seed noise).
  - **Init effect confirmed:** pooled `rung2id` − `rung2` in bm PSNR is real and positive, LPIPS is not worse beyond 2× noise, and the seed 1–2 mean is positive. **Not confirmed:** the pooled effect is within 2× noise. Bike is judged separately by the same test.
  - **Exploratory only:** `rung2id` − `detach` is put through the 12 H1 checks (plan 6.5). It cannot change the H1 verdict, which belongs to the pre-registered default. Any pass is labelled post hoc.
  - **The identity init is still not adopted on this evidence:** the training objective preferred `cdf` (entry above). Whether a training-photo-only lever (smoothness λ, K and knot spacing) gives the same dark end is an M5 question.
  - **Also reported:** the F gap and curve loss per seed.
- **Results:** pending.

### 2026-11-16: Identity init confirmed over 3 seeds (+0.44 dB pooled); exploratory H1 check meets 12 of 12; pre-registered H1 verdict unchanged

- **Rung / type:** Rung 2 (M3 follow-up) · experiment + code (analysis). **Exploratory** (post hoc).
- **Why:** the confirmation launched in the entry above, judged by the reading fixed there.
- **What was done:**
  - **Runs:** 10 runs `ok`, 21:23–22:08, 3.7–6.6 min each. Re-scored with `--ref_root ../results/rung0`, 8–11 s per run.
  - **`rung2_headstart.py`:** gained `--seeds 0 1 2` (paired effects, the pre-declared decisions, the H1 rule applied to `rung2id` − `detach`, curve loss per seed) and `--out` for test outputs under `smoke_m2/`.
  - **Tests, both before use:**
    - the seed-0 mode reproduces the committed `summary_headstart/` byte for byte;
    - the 3-seed `--selftest` gives 0 for every init effect, and its H1 table reproduces M3's R1b exactly (11 of 12, bike −0.155 dB at −3.8×).
- **Reproduce:** branch `main`, commit `993636e` plus the uncommitted changes to `rung2_headstart.py`. From `examples/`:
  - `python run_rung0.py --root ../results/rung2 --variants rung2id --seeds 1 2`
  - `python rescore_runs.py --root ../results/rung2 --ref_root ../results/rung0`
  - `python rung2_headstart.py --seeds 0 1 2`
- **Results** (*measured*; paired by seed over seeds 0–2, ×noise, * = real; source `results/rung2/summary_headstart_seeds012/tables.md`):

  | Scene | rung2id − rung2, bm PSNR | Seeds 1–2 | SSIM | LPIPS | rung2id − detach, bm PSNR |
  |---|---|---|---|---|---|
  | buu | +0.63 (3.2×) * | +0.55 | +0.0129 * | −0.0249 * | +0.52 (2.3×) * |
  | chair | +0.01 (0.1×) | +0.02 | +0.0100 * | −0.0099 * | +0.41 (2.4×) * |
  | sofa | +1.26 (3.7×) * | +1.64 | +0.0089 * | −0.0184 * | +0.87 (2.2×) * |
  | bike | +0.26 (10.9×) * | +0.26 | +0.0249 * | +0.0035 | +0.10 (3.1×) * |
  | shrub | +0.01 (0.6×) | +0.02 | −0.0015 | +0.0034 | +0.17 (0.5×) |
  | pooled | +0.44 (6.2×) * | +0.50 | +0.0110 * | −0.0093 * | +0.42 (6.0×) * |

  - **Hue error:** −1.88° pooled (8.4×), bike −4.95° (3.2×).
  - **F:** identical across seeds to 0.1 of a level for both inits. The identity-init F stays 8–13 levels from the `cdf` F in every seed.
  - **Curve loss:** higher with the identity init in all 15 pairs, by +0.3% to +1.6%.
- **Takeaway:**
  - **By the pre-declared reading:** the init effect is confirmed (pooled, pooled without shrub, bike).
  - **Exploratory:** `rung2id` meets all 12 H1 checks against `detach` (closest: bike LPIPS +1.7×).
  - **The pre-registered H1 verdict stands** (default `cdf` init: not supported).
  - *Inferred:* the bike failure comes from fitting F fully to the equalisation target, not from the shared-curve-plus-exposure model. The gain is an implicit regularisation (an under-fitted dark end, tied to init, learning rate and step count). The identity init is not adopted as the default without Bart's decision. Untested on the varying set (H2).
- **Next:** Bart and Wei decide:
  - how to present this (the report gives both results side by side);
  - whether to test `rung2id` on the varying set (15 runs, about 1.2 h, exploratory);
  - whether M5 looks for a training-photo-only lever that gives the same dark end (smoothness λ, K and knot spacing).

### 2026-11-16: Correction: the deep-shadow lift comes from the shape prior, not the equalisation target

- **Rung / type:** Rung 2 (M3 follow-up) · correction (rule 4). Found while choosing figures for Wei.
- **What was wrong:** two earlier entries (2026-11-15 head-start results, and the 3-seed entry above) and `Rung2_results.md` gave an *inferred* cause. They said the equalisation target over-lifts the deepest shadows and that the identity init fits it less fully. Figure 6 (`results/rung2/summary/figures/fig6_curves.png`, LOM panel) contradicts this. There the views' HE-CDFs are near 0 at the darkest levels, while both `detach`'s curves and Rung 2's F jump to about 0.22 at level 1.
- **Measured** (seed 0, `curves_step*.npz`, × 255 at levels 1–4):
  - **Equalisation target** (`cdf_target`, mean over views): bike 1, 8, 25, 52; sofa 0, 0, 1, 3.
  - **Shape prior x^γ:** bike 169–187 (γ 0.075); sofa 120–145 (γ 0.136).
  - **F at step 1:** `cdf` init 0, 2, 12, 25 and identity 1, 2, 3, 4 (bike), so both start near 0.
  - **F at 10k:** bike `cdf` 79, 87, 96, 106 against identity 66, 85, 101, 117. Sofa `cdf` 56, 64, 69, 74 against identity 47, 58, 66, 72.
- **Corrected reading** (*inferred*):
  - The lift in the deepest shadows comes from the official shape prior, which Rung 2 kept (D1, 2026-11-13). `detach`'s curves have it too.
  - The two inits end at different compromises between prior and target. The identity init ends less lifted at level 1, closer to the target, and the ground truth prefers that.
  - The measured results are unchanged: the init effect, the curve loss preferring `cdf`, and the F gap.
- **Consequence for M5:** the first principled lever is the shape prior. That means the already-planned `--rung2_prior none` ablation, or a lower prior weight. The smoothness weight λ and the knots come after it.
- **Updated:** `Rung2_results.md`, Q1 head-start section and M5 section.

### 2026-11-24: M5 decisions and pre-registered readings (H1b, H2b, H3 restated, E4, A1, H1-over), before any M5 run

- **Rung / type:** Rung 2 (M5) · decision. Plan: `Luminance-GS/Implementation_guides/M5_plan.md` (revised after step 0; commit `fb8f14d`).
- **Why:** M3 left four questions open:
  - H3 was never run;
  - the identity init is untested on the varying set;
  - the identity gain may only be early stopping;
  - bike's hue on the varying set is still poor.
- **Decisions (Bart, 2026-11-24):**
  - option B: a fresh pre-registered H1b test of the identity variant on new seeds;
  - M4 is done (M3 results emailed to Wei);
  - Rung 3 stays, as M6;
  - overexposure joins as E6, on Wei's general go-ahead.
- **Step 0 review** (Claude Code; Bart approved the fixes):
  - seven steps could not run as written, and are fixed in the plan;
  - definitions were added to the readings below.
- **H3 restated** (old text kept in `CLAUDE.md` with a dated note):
  - Why: the default already meets the old criterion. Buu LPIPS on LOM is 0.1824 for `rung2`, against official 0.1862 and `detach` 0.2026 (`results/rung2/summary/tables.md`, R1a). So it cannot tell `rung2att` from `rung2`.
  - New text: "Sending the image loss into the per-view exposures (F stays detached) changes quality on LOM or the varying set."
- **Readings, fixed before any run.** Common rules: pair by seed; noise = sqrt(mean of the arms' seed variances); real above 2×; pooled = five-scene mean per seed, checked against pooled without shrub; shrub not deciding.
  - **H1b (E3; `detach`, `rung2id`; LOM; seeds 3–5):**
    - the H1 rule's 12 checks, with noise from seeds 3–5 only;
    - pre-registered, but the variant was chosen from seed-0 results;
    - it does not change H1;
    - the 6-seed view is context only.
  - **H2b (E1; `rung2id`, `rung2idexp`; varying set):**
    - (a) the init main effect ½[(`rung2id` − `rung2`) + (`rung2idexp` − `rung2exp`)], noise over the four cells. Pooled bm PSNR real and positive with LPIPS not worse = confirmed; within 2× = not confirmed; real and negative = reversed; real and positive with LPIPS worse = mixed. Bike is judged alike;
    - (b) the H2 rule with the identity cells, where 1×–2× reads "inconclusive", with no extra seeds;
    - (c) report the leak and the s_k slope; a pooled leak above 0.1 is flagged.
  - **H3 (E2; `rung2att` − `rung2`; LOM and the varying set's shared column; `cdf` init):**
    - helps: on either set, pooled bm PSNR higher or pooled LPIPS lower beyond 2×;
    - harm signals: a decision scene's bm PSNR below −2× on LOM; bike hue worse beyond 2× on either set; on the varying set, a pooled leak above 0.1 or a pooled s_k slope outside −0.9 to −1.1;
    - verdicts: helps, hurts, mixed or no effect.
  - **E4 (`rung2noprior` − `rung2`, LOM):**
    - report only: every metric, plus F at grid b = 1–4, × 255;
    - expected much worse pseudo-targets: 7.0–12.8 dB below `detach` on the four decision scenes (`results/rung2/preview_final/tables.md`, P5).
  - **A1 (CPU replay, both inits, 50k steps):** gap(t) = max over the grid of |F_id − F_cdf| at the same step. Outcomes:
    - gap(50k) < 0.01 = early stopping;
    - gap(50k) ≥ 0.01 and gap(40k) − gap(50k) < 10% of gap(40k) = two end points;
    - otherwise undecided.
  - **H1-over (E6; `baseline`, `detach`, `rung2` with `--exp_name over_exp`):**
    - the H1 rule for `rung2` − `detach`, with official alongside;
    - reported next to the low-light verdict, never merged with it;
    - stop rule before launch, from a curve-only preview: γ ≤ 1, or F below the identity at fewer than 80% of interior grid points, or a pooled fit residual above 2× the low-light preview's.
- **Takeaway:** no setting is chosen and no default changes in M5. Every variant is labelled pre-registered or exploratory.
- **Next:** step 2 (runner variants and `--exp_name`, the preview script, seven 300-step smoke runs and their re-scores, the `over_exp` preview), then Bart launches batches 1, 2 and E6 with `/run-batch`.

### 2026-11-24: M5 step 2: runner variants and `--exp_name`, `rung2_replay.py`, smoke tests passed; E6 pre-launch preview passes its stop rule

- **Rung / type:** Rung 2 (M5) · code + setup. No result here is used to decide anything except the E6 stop rule logged above.
- **Code:**
  - `run_rung0.py`: variants `rung2idexp` and `rung2noprior` (both refused in `results/rung0`); `--exp_name {low, over_exp}` (default `low`).
    - Guards: `over_exp` only with a root inside `results/overexp/` (subtree test); `low` refused there; a data root without `<scene>/over_exp/` refused.
    - Tests: five refusals, none creating a folder. Dry runs before and after: 0 differing lines over 156 (timestamps masked). The six launch commands list 45, 15, 30, 15, 45 and 15 jobs.
  - `rung2_preview.py`: `exp_name` parameters in `load_set`, `objective` and `replay`, defaulting to `low` (its own outputs unchanged).
  - New `rung2_replay.py`:
    - `--mode overexp` (E6 pre-launch check) and `--mode long` (A1);
    - its output guard refused three test paths, two of them rule-6 folders;
    - code-tested on bike (long, 2k steps) and buu (overexp, 1k steps) in `smoke_m5/` folders.
  - `rung2.curve_weight`: 0.1 for `over_exp` from step 3000, 0.5 for `low`, 1 before; unit-checked on the CPU.
- **Reproduce:** branch `main`, commit `fb8f14d` plus uncommitted changes to `run_rung0.py` and `rung2_preview.py` and the new `rung2_replay.py`. From `examples/`:
  - smoke: `run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp/smoke_m5 --scenes buu --variants rung2id rung2idexp --seeds 0 --max_steps 300`, likewise `--root ../results/rung2/smoke_m5 ... rung2att rung2noprior` and `--exp_name over_exp --root ../results/overexp/smoke_m5 ... baseline detach rung2`; then `rescore_runs.py --root <each> --ref_root ../results/rung0`;
  - preview: `python rung2_replay.py --mode overexp`.
- **Smoke results** (buu, seed 0, 300 steps; all 7 `ok`, 0.5–0.9 min; re-scores 7 s each, reference `rung0/buu_baseline_seed0`; re-score vs training PSNR within 1.3e-6; source: the runs' `diagnostics/` and `rescore/`):
  - `rung2idexp` vs `rung2id` on the varying set: max |Δ s| = max |Δ F heights| = max |Δ log2 mean_pseudo| = 0.
  - `rung2noprior`: 54 curve parameters (K 32 + N 22), prior `none`, γ NaN, F strictly increasing; its re-score works.
  - `over_exp` smokes: `exp_name` `over_exp`; mean input 0.915 against 0.091 for the low-light smoke, so they train on `over_exp/`.
- **E6 pre-launch preview** (`results/overexp/preview/tables.md`; training photos only, default configuration, 10k steps, 61 s):
  - **passes the stop rule** in every scene: γ 12.77 (buu), 4.05 (chair), 5.26 (sofa), 4.44 (bike), 1.94 (shrub); F below the identity at 100% of interior grid points;
  - pooled fit residual 18.44/255 against 45.01 in low light (ratio 0.41);
  - mean CDF[253] at least 0.998 in every scene, so the pinned F(1) = 1 does not clash with the shifted target's top value.
  - *Inferred:* F ends close to the shape prior x^γ in every scene, and the darkening is strong (buu maps level 127 to about 0.5/255). Expect very dark pseudo-targets on buu.
- **A1 cost:** measured 8 s for 6k replay steps, so the full run (5 scenes, 2 × 50k + 2 × 10k steps each) is about 13 min of CPU. That is under the 30-minute threshold, so no ask is needed.
- **Next:** Bart commits, then launches the six commands with `/run-batch` (about 15.3 h, or 16.5 h with E6's optional `rung2id`; sleep off). During the batches: the `rung2_analyze.py` changes, `rung2_ablation.py`, and the A1 run.

### 2026-11-24: M5 batch launched (E1–E4 and E6, 150 runs), readings fixed before results

- **Rung / type:** Rung 2 (M5) · setup. The readings are the 2026-11-24 decision entry above, logged before any run.
- **Pre-flight:**
  - commit `dbdcfdb`, clean tree (`.vscode/` only); GPU free; 3.6 TB free; sleep on AC already 0;
  - an extra smoke run, `rung2id` on `over_exp` (`results/overexp/smoke_m5/`): `ok`, re-scored, 55 curve parameters.
- **Launch:**
  - Claude started the six commands of `M5_plan.md` steps 3, 4 and 4b at 13:09:44, in order, as a detached PowerShell process (option b, Bart's go-ahead);
  - console logs `<root>/batch_console_m5_{e1e2,e2,e3,e4,e6,e6b}.log`.
- **Reproduce:** from `examples/`:
  - `run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants rung2id rung2idexp rung2att --seeds 0 1 2`
  - `run_rung0.py --root ../results/rung2 --variants rung2att --seeds 0 1 2`
  - `run_rung0.py --root ../results/h1b --variants detach rung2id --seeds 3 4 5`
  - `run_rung0.py --root ../results/rung2 --variants rung2noprior --seeds 0 1 2`
  - `run_rung0.py --exp_name over_exp --root ../results/overexp --variants baseline detach rung2 --seeds 0 1 2`
  - `run_rung0.py --exp_name over_exp --root ../results/overexp --variants rung2id --seeds 0 1 2`
- **Expected time** (*inferred* from measured minutes per run: `baseline` 12.6, `detach` 7.9, Rung 2 4.5–4.7): about 16.3 h. E1–E4 should end about 22:00, everything about 05:30 on 25 Nov.
- **Results:** pending.

### 2026-11-25: M5 batch finished (165 runs, all ok), one sleep interruption

- **Rung / type:** Rung 2 (M5) · setup. Completes the 2026-11-24 launch entry above. Correction to it: the six commands hold **165** runs (45 + 15 + 30 + 15 + 45 + 15), not 150; 150 left out E6b.
- **Outcome (measured, `runs.csv` of each root):** 165 of 165 runs `ok`, none failed. Status file: E1+E2 (varying set) done 18:12:45, E2 LOM 19:18:26, E3 22:09:36, E4 23:16:35, E6 05:18:05, E6b 06:34:46 (ALL DONE). Wall time 17 h 25 min from 13:09:44.
- **Sleep interruption:**
  - The PC slept from 15:35:16 to 17:19:22 on 24 Nov (Kernel-Power 42, "System Idle"), although the AC sleep timeout was 0. A USB device woke it.
  - `vexp/chair_rung2id_seed2` was suspended at step 4944. It resumed and finished `ok`, but its recorded 108.2 min is not a compute time. As with Rung 0's `sofa_detach_seed1`, its results are kept and its time is excluded. *Inferred:* the pause does not change training (no wall-clock dependence in the trainer).
  - From 21:27:57, a helper (scratchpad `stay_awake.ps1`, `SetThreadExecutionState` ES_CONTINUOUS | ES_SYSTEM_REQUIRED, no power settings changed; Bart's OK) kept the PC awake while the launcher ran. It stopped by itself at 06:35:11 and cleared the request. There was no further sleep during the batch.
- **Minutes per run** (mean, range; slept run excluded):

  | Root | Variant | Mean min | Range |
  |---|---|---|---|
  | `vexp` | `rung2id` | 4.4 | 3.6–6.3 |
  | `vexp` | `rung2idexp` | 4.3 | 3.5–6.2 |
  | `vexp` | `rung2att` | 4.5 | 3.6–6.5 |
  | `rung2` | `rung2att` | 4.4 | 3.6–6.3 |
  | `rung2` | `rung2noprior` | 4.5 | 3.6–6.5 |
  | `h1b` | `detach` | 7.1 | 6.3–9.1 |
  | `h1b` | `rung2id` | 4.3 | 3.6–6.5 |
  | `overexp` | `baseline` | 11.1 | 9.3–14.2 |
  | `overexp` | `detach` | 7.9 | 6.8–11.2 |
  | `overexp` | `rung2` | 5.1 | 4.0–8.6 |
  | `overexp` | `rung2id` | 5.1 | 4.0–8.6 |

  Shrub is the slow scene on `over_exp` (Rung 2 about 8.5 min).
- **Also seen (measured):** Windows logged "WHEA-Logger event 1, fatal hardware error" at 15:15:53 (twice) and 18:10:47 on 24 Nov, and at 00:00:10 on 25 Nov. There was no crash or reboot (last boot 13 Nov), and every run active at those moments finished `ok`. There were 11 such events in 30 days, including 10 Nov, so this is not new. *Inferred:* recovered device errors, harmless to the runs.
- **Re-scoring:** not done yet (it needs Bart's OK). E1–E4 and E6 runs have training-time metrics only.
- **Next:** re-score all four roots with `rescore_runs.py --ref_root ../results/rung0`, then step 5: `rung2_analyze.py` / `rung2_ablation.py` changes and tests, the A1 replay, the analyses, `M5_results.md` and the update to Wei.

### 2026-11-25: M5 step 3 analysis code: rung2_analyze.py --rung2_variant, new rung2_ablation.py, all tests pass

- **Rung / type:** Rung 2 (M5) · code. No run or reading changed. Bart's OK, 2026-11-25.
- **Why:** M5_plan.md step 3. E1–E4 and E6 need these scripts before step 5's analysis.
- **What was done:**
  - **`rung2_analyze.py`** gained two flags.
    - `--rung2_variant {rung2, rung2id}`: with `rung2id`, the Rung 2 cells are read from `rung2id` and `rung2idexp`, and the tables name them so. Default output `results/rung2/summary_rung2id/`.
    - `--out`, behind a guard that refuses M3's rule-6 folders. So the bare default command, which writes `summary/`, is now refused.
    - In `rung2id` mode, the LOM H1 verdict is labelled exploratory, and H2's "1×–2×: run seeds 3 and 4" outcome reads "inconclusive" (M5 3.2(b)).
    - `EXPECTED` has `rung2id` and `rung2idexp` entries (F init identity).
    - The analysis logic is unchanged: the internal cell names are kept, and only the labels and run sources change.
  - **`rung2_ablation.py` (new)** has one mode per job, each following M5 3.1–3.6:
    - `h3`: help and harm signals, leak, pooled s_k slope, s drift;
    - `noprior`: every metric, plus F at grid levels 1–4;
    - `h1`: the H1 rule, official alongside, arms spanning roots by seed, `exp_name` checked;
    - `init`: the init × dark-branch 2×2, noise over the four cells.

    It stops before any table if a run is missing, not ok, has the wrong flags, data, `exp_name`, seed or steps, or was re-scored against the wrong depth. Wall times leave out `vexp/chair_rung2id_seed2` (the run that slept).
- **Tests (measured; scratch outputs in the git-ignored `results/rung2/smoke_m5/`):**
  - **Guards:** `rung2_analyze.py` refused 6 bad paths and `rung2_ablation.py` refused 4, including `summary/`, `summary_headstart*/` and `preview_final/`. No folder was created.
  - **Default `rung2_analyze.py` into `smoke_m5/analyze_default`:** all 12 CSVs are byte-identical to `results/rung2/summary/`, and `tables.md` and `numbers.json` match once the "Generated" line and `meta` are masked. Its `--selftest` gives all 84 curve-model effects and every R1 difference exactly 0.
  - **`--rung2_variant rung2id`:** the LOM H1 table equals `summary_headstart_seeds012/`'s (36 values, max |d| 0). `rung2id` and `rung2idexp` agree bit for bit in s and F, and every integrity check passes.
  - **`rung2_ablation.py --selftest`:** every effect under test is exactly 0 in all four modes (h3 189, noprior 84, h1 231, init 28 per effect).
  - **`h1` reproductions:** `rung2` − `detach` (`results/rung2`, `results/rung0`) reproduces M3's R1b exactly (140 values, including bike failing on bm PSNR). `rung2id` − `detach` reproduces the head-start H1 table exactly (36 values, 12/12).
- **Reproduce:** commit `dbdcfdb` plus uncommitted `examples/rung2_analyze.py` and the new `examples/rung2_ablation.py`; test commands in the script docstrings.
- **Re-scoring** of the 165 M5 runs started at 10:10 (`rescore_runs.py --ref_root ../results/rung0`, four roots, about 10 s per run); `vexp` done 10:16:55. A1 (`rung2_replay.py --mode long`) started at about 10:20. Results: pending.
- **Next:** step 5. Run `rung2_analyze.py --rung2_variant rung2id` and the four `rung2_ablation.py` jobs, then apply the readings, write `M5_results.md` and update Wei.

### 2026-11-25: M5 A1 (long curve replay): the identity-init gap is early stopping in every scene

- **Rung / type:** Rung 2 (M5) · experiment (CPU replay, no 3DGS). Reading pre-registered on 2026-11-24 (M5_plan.md 3.5).
- **What was done:** `rung2_replay.py --mode long`.
  - Curve-only replay on the LOM low-light training photos, both inits, 50,000 steps. The learning rate decays to 1% over the replay, so this models a 50k-step run, not the 10k run continued.
  - Seed 0, 2 threads, 698 s.
  - gap(t) = max over the 255-bin grid of |F_id(t) − F_cdf(t)|.
- **Reproduce:** commit `dbdcfdb` (`rung2_replay.py` unchanged since), `python rung2_replay.py --mode long`, from `examples/`.
- **Built-in check passes in all five scenes:** the 10k replay's final gap matches the trainer's 10k gap (seeds 0–2) within 0.01. Bike: 0.0511 against 0.0510.
- **Results (measured; source `results/rung2/replay_long/tables.md`):**

  | Scene | Gap at 1k | Gap at 10k | Gap at 40k | Gap at 50k | Step where the gap halves | Outcome |
  |---|---|---|---|---|---|---|
  | buu | 0.078 | 0.034 | 0.002 | 0.002 | 4000 | early stopping |
  | chair | 0.126 | 0.031 | 0.000 | 0.000 | 3000 | early stopping |
  | sofa | 0.095 | 0.035 | 0.001 | 0.001 | 4000 | early stopping |
  | bike | 0.177 | 0.051 | 0.001 | 0.001 | 4000 | early stopping |
  | shrub | 0.106 | 0.031 | 0.002 | 0.002 | 2000 | early stopping |

  At 50k the two inits reach the same final curve objective (to 3 decimals) in every scene.
- **Takeaway:** by the pre-registered reading, every scene's gap(50k) is below 0.01, so the outcome is "early stopping".
  - *Inferred:* the identity init's gain at 10k (H1b, E3) comes from F not yet having converged at the dark end. With enough curve training, both inits reach the same F. This is a curve-only replay, so whether a 50k-step 3DGS run would lose the gain is not measured.
  - *Inferred:* the curve loss is not flat at the dark end; it pulls both inits to one F, but slowly at the learning rate of 1e-2.
- **Next:** report it next to H1b in `M5_results.md` (step 5).

### 2026-11-25: M5 re-scoring done (165 runs, no failures)

- **Rung / type:** Rung 2 (M5) · setup. Completes the re-scoring started in the step 3 code entry above.
- **What was done:** `rescore_runs.py --root ../results/<root> --ref_root ../results/rung0` for `vexp` (45 runs), `rung2` (30), `h1b` (30) and `overexp` (60). Run by Claude with Bart's OK, from 10:10:14 to 10:34:20, about 10 s per run. Console logs: `<root>/rescore_console_m5.log`.
- **Result (measured):** every root ends with "all done", with no failed or missing reference. A dry run afterwards finds 0 runs left to re-score in all four roots (vexp 120/120, rung2 60/60, h1b 30/30, overexp 60/60).
- **Next:** step 5 analyses.

### 2026-11-25: M5 E1 (H2b): the identity init on the varying set; (a) confirmed, (b) supported

- **Rung / type:** Rung 2 (M5) · experiment. Readings pre-registered on 2026-11-24 (M5_plan.md 3.2).
- **Reproduce:** batch at commit `dbdcfdb`, analysis with the step 3 code (uncommitted at the time). From `examples/`:
  - `python rung2_ablation.py --mode init` → `results/rung2/summary_h2b/`
  - `python rung2_analyze.py --rung2_variant rung2id` → `results/rung2/summary_rung2id/`

  `rung2id` and `rung2idexp` on `results/vexp`, seeds 0–2.
- **Results (measured):**
  - **(a) Init main effect, noise over four cells:** pooled +0.61 dB bm PSNR (+5.1×), LPIPS −0.0117 (−3.1×, better); without shrub +0.76 dB (+5.2×); bike +0.28 dB (+9.7×), LPIPS +0.3×. Positive in all four decision scenes (buu +0.66, chair +0.42, sofa +1.67).
  - **(b) H2 rule with the identity cells:** curve-model main effect +2.72 dB (+6.8×) pooled, +2.99 dB (+6.0×) without shrub; LPIPS −0.0360 (−3.9×); positive in 4/4 decision scenes; exp-column simple effect +2.75 dB (+12.0×). For comparison, M3's `cdf` default gave +2.11 dB (+5.3×).
  - **(c) Mechanism:** pooled paired leak 0.009 against `detach`'s 0.512; s_k slope −1.00; s moves 0.005 stops from its initialisation.
  - **Bike hue on the varying set:** `rung2id` 27.0° ± 5.6, M3 `rung2` 35.4°, `detach` 12.3°.
  - Integrity: `rung2id` and `rung2idexp` agree bit for bit in F and s.
- **Takeaway:** by the pre-registered readings, H2b(a) is **confirmed** (pooled, without shrub, and bike) and H2b(b) is **supported**. The init gain carries over to new (gained) photos of the same scenes and is larger there than on LOM (+0.44 dB). *Inferred:* the exposure model carries H2 and the init adds on top. The bike hue gap shrinks by about a third but remains.
- **Next:** `M5_results.md`; the E5 decision (Bart).

### 2026-11-25: M5 E2 (H3, restated): attaching s_k has no effect

- **Rung / type:** Rung 2 (M5) · experiment. Readings pre-registered on 2026-11-24 (M5_plan.md 3.3).
- **Reproduce:** `python rung2_ablation.py --mode h3` → `results/rung2/summary_h3/`. `rung2att` (`--rung2_attach s`) against `rung2`, LOM and the varying set, seeds 0–2.
- **Results (measured; `rung2att` − `rung2`):**

  | Set | bm PSNR | LPIPS |
  |---|---|---|
  | LOM pooled | +0.08 dB (+1.5×) | +0.0004 (+0.2×) |
  | Varying pooled | −0.01 dB (−0.1×) | +0.0015 (+0.2×) |

  - Without shrub the result is the same.
  - LOM decision scenes' bm PSNR: buu +0.06, chair +0.06, sofa +0.24, bike +0.00.
  - Bike hue: LOM +0.23° (+0.1×), varying +0.82° (+0.6×).
  - Pooled leak 0.006 (limit 0.1); pooled s_k slope −1.003 (range −1.1 to −0.9).
  - The exposures move more: s drift 0.044 against 0.018 stops on the varying set, 0.049 against 0.012 on LOM.
  - Small real side effects: LOM pseudo-target bm PSNR −0.06 dB and angle error +0.06°.
- **Takeaway:** no help signal and no harm signal, so the verdict is **no effect**. *Inferred:* 3D feedback into s_k changes the exposures by hundredths of a stop and leaves quality unchanged, so the detached default loses nothing measurable.
- **Next:** keep `--rung2_attach none` as the default (no default changes in M5).

### 2026-11-25: M5 E3 (H1b): the identity variant meets the H1 rule on fresh seeds 3–5

- **Rung / type:** Rung 2 (M5) · experiment. Reading pre-registered on 2026-11-24 (M5_plan.md 3.1).
- **Reproduce:** from `examples/`:
  - `python rung2_ablation.py --mode h1 --a rung2id --a_roots ../results/h1b --b detach --b_roots ../results/h1b --seeds 3 4 5 --out ../results/h1b/summary`
  - Context: the same with `--seeds 0 1 2 3 4 5`, `--a_roots ../results/rung2 ../results/h1b` and `--b_roots ../results/rung0 ../results/h1b`, written to `results/h1b/summary_seeds012345/`.
- **Results (measured; `rung2id` − `detach`, seeds 3–5):**

  | Scene | bm PSNR | SSIM | LPIPS |
  |---|---|---|---|
  | buu | +0.62 (+4.7×) | +0.0046 | −0.0380 |
  | chair | +0.48 (+1.8×) | +0.0154 | −0.0221 |
  | sofa | +0.68 (+1.7×) | +0.0076 | −0.0144 |
  | bike | +0.14 (+2.6×) | +0.0270 | +0.0062 (+0.9×) |
  | pooled | +0.37 (+3.7×) | +0.0101 (+8.6×) | −0.0084 |

  - 12 of 12 checks meet.
  - Context, seeds 0–5: 12 of 12, pooled +0.39 dB (+4.3×). The two `detach` code versions are acceptable to pool because of M2's regression check.
- **Takeaway:** H1b is **supported**. Report it side by side with H1 (not supported, `cdf` init), never in its place. The init was chosen after seed 0; E1 and A1 qualify it.
- **Next:** `M5_results.md`, the "What the final report says" section.

### 2026-11-25: M5 E4 (no shape prior): −6.5 dB pooled; the deep-shadow lift disappears

- **Rung / type:** Rung 2 (M5) · experiment (ablation, reported only; M5_plan.md 3.4).
- **Reproduce:** `python rung2_ablation.py --mode noprior` → `results/rung2/summary_noprior/`. `rung2noprior` (`--rung2_prior none`) against `rung2`, LOM, seeds 0–2.
- **Results (measured; `rung2noprior` − `rung2`):**
  - **bm PSNR:** buu −9.49, chair −6.91, sofa −10.88, bike −6.66, shrub +1.59; pooled −6.47 dB (−130×).
  - **Pseudo-target bm PSNR:** −7.1 to −12.6 dB in the decision scenes. This matches `preview_final`'s expectation of 7 to 13 dB.
  - **F at levels 1–4 (×255):** near 0 without the prior (for example sofa 0.04 to 0.96, buu 0.04 to 2.8), against 47 to 129 with it.
  - **Bike hue on LOM:** −27.3° (−17.8×).
  - One parameter fewer (no γ).
- **Takeaway:** the prior is what lifts the deep shadows. This directly measures the 2026-11-16 correction. *Inferred:* bike's hue gap is tied to that lift, which fits M3's "the hue gap goes with the dark end". Dropping the prior is not a fix.
- **Next:** feeds the E5 / M6 decision.

### 2026-11-25: M5 E6 (H1-over): Rung 2 fails the H1 rule on overexposure, and `detach` trails the official code there

- **Rung / type:** Rung 2 (M5) · experiment. Reading pre-registered on 2026-11-24 (M5_plan.md 3.6).
- **Reproduce:** `python rung2_ablation.py --mode h1 --a rung2 --a_roots ../results/overexp --b detach --b_roots ../results/overexp --official_roots ../results/overexp --exp_name over_exp --extra rung2id --out ../results/overexp/summary`. Every run's `exp_name` is checked to be `over_exp`.
- **Results (measured; `rung2` − `detach`):**

  | Scene | bm PSNR | Checks |
  |---|---|---|
  | buu | −5.35 dB (−28.1×) | fails all three |
  | chair | −0.40 (−3.1×) | fails all three |
  | sofa | −0.35 (−3.3×) | fails all three |
  | bike | −0.14 (−0.9×) | meets |
  | pooled | −1.26 (−17.6×) | |

  - 3 of 12 checks meet.
  - **`detach` − official:** pooled −0.94 dB (−9.7×). Official is best on chair, sofa and bike; `detach` is best on buu.
  - **Pooled bm PSNR:** official 21.69, `detach` 20.75, `rung2` 19.48, `rung2id` 19.55.
  - **`rung2id` − `rung2` (exploratory):** +0.07 dB (+2.0×, not real).
  - **Buu:** `rung2`'s pseudo-targets are 5.65 dB below `detach`'s, with raw PSNR +1.68 dB and saturation ratio +0.36.
- **Takeaway:** H1-over is **not supported**, and matching `detach` is a weaker bar on overexposure, because the detach gain is a low-light result. *Inferred:* the one-γ shape prior is a low-light default. On overexposure it becomes a strong power curve (the preview's buu γ = 12.8) that crushes mid-tones and, applied per channel, raises saturation. Nothing was tuned on overexposure validation (plan risk 6).
- **Next:** report it next to the low-light H1 verdict, as a limitation of the one-γ prior.

### 2026-11-25: Decisions after M5: M6 builds on the identity init; E5 runs before Rung 3; overexposure is reported as a limitation

- **Rung / type:** Rung 2 / Rung 3 · decision. Bart, 2026-11-25, after Claude's review of his reasoning.
- **1. M6 (Rung 3) builds on `rung2id`** (F initialised at the identity).
  - **Reasons:**
    - The official curve also starts at the identity (`curve_estimation.md` lines 39–40: the global curve starts as `linspace(0, 1, 255)`, and the bias network has Xavier gain 0.01). So the choice has a reason that does not depend on M5's results.
    - H1b passed on fresh seeds (12/12, pre-registered), and H2b(a) is confirmed on the varying set.
    - On the `cdf` base, Rung 3 could "win" just by fixing bike's known dark-end deficit.
  - **Caveats:**
    - The init was chosen after seeing seed 0.
    - The varying set has the same scenes and ground truth, so E1 is not independent data.
    - Fresh seeds re-test only the 3DGS randomness.
    - A1 shows the gain is early stopping of F. So M6 keeps 10k steps and the same learning rates, and reports Rung 3's curve loss at 10k next to its base's.
  - **Reporting is unchanged:** H1 (`cdf`, pre-registered) stays the H1 verdict, with H1b side by side.
- **2. E5 runs before Rung 3, on the identity base.**
  - The colour-preserving variant, `rung2idlum` − `rung2id`.
  - Readings are logged before any run; design in `E5_luminance_plan.md`.
  - The comparison runs already exist (`rung2id`: LOM seeds 0–2, E1, E6b), so 45 new runs, about 3.5 h (*inferred* from M5's per-run minutes).
  - If E5 "fixes" by its pre-registered rule, M6 builds on `rung2idlum`.
  - **Cutoff:** if E5 is not launched by Fri 27 Nov, Rung 3 goes ahead on `rung2id` without it.
- **3. Overexposure is reported as a limitation.** The diagnosis is split into measured and inferred (`M5_results.md`, E6). An exploratory overexposure check (15 runs) joins E5's batch; it cannot change H1-over.
- **Correction to Claude's earlier note.** "Whether F is fitted to a luminance histogram or to per-channel values" is not an open question: `losses.py` line 56 computes the HE-CDF on the channel-mean grey. A luminance variant that uses the same grey leaves F's training untouched.
- **Measured, for E5's readings** (validation, mean over seeds 0–2, from `rescore/val_summary.json`):
  - **Bike hue error:**

    | Arm | LOM | Varying set |
    |---|---|---|
    | `detach` | 31.8° | 12.3° |
    | `rung2id` | 33.6° | 27.0° |

    The varying-set gap comes largely from `detach`'s own drop there; the cause is not established.
  - **Overexposure saturation ratio** (prediction / GT; above 1 means oversaturated):

    | Arm | buu | chair | sofa | bike |
    |---|---|---|---|---|
    | official | 0.90 | 1.39 | 1.44 | 1.15 |
    | `detach` | 1.24 | 1.55 | 1.60 | 1.34 |
    | `rung2` | 1.60 | 1.59 | 1.64 | 1.36 |
- **Next:** the E5 plan for Bart's approval before any code, and a draft update to Wei.

### 2026-11-25: E5 plan approved; readings pre-registered before any code or run

- **Rung / type:** Rung 2 (E5) · decision. Bart approved `E5_luminance_plan.md` on 2026-11-25, including its section 4 (readings and adoption rule) as written. No E5 code or run existed at this point.
- **What is tested:** `--rung2_color luminance` (variant `rung2idlum`, on the identity base):
  - Y = (R + G + B)/3, the same grey the HE-CDF target uses (`losses.py` line 56);
  - out_c = clamp(x_c · F(min(1, 2^{s_k} Y)) / max(Y, 1e-6), 0, 1).
  - The default `rgb` reproduces the current code.
  - **Built-in check:** F, s and γ must equal `rung2id`'s at the same seed (max |Δ| ≤ 1e-5).
- **Comparison:** `rung2idlum` − `rung2id`, paired by seed, seeds 0–2, on LOM, the varying set and `over_exp`. The `rung2id` arms already exist (LOM seeds 0–2, E1, E6b).
- **General rules (as in M5):**
  - noise = sqrt(mean of the arms' seed variances); an effect is real above 2× noise;
  - pooled = the five-scene mean, checked against pooled without shrub;
  - shrub never decides.
- **Primary reading:**
  - **"Fixes"** if both hold:
    - bike's hue error on the varying set falls by more than 2× noise;
    - no decision scene (buu, chair, sofa, bike) loses bm PSNR beyond 2× noise on LOM or on the varying set.
  - **"Fixes at a cost"** if the hue falls beyond 2× noise but some decision scene loses bm PSNR beyond 2× noise.
  - **"No fix"** otherwise, including a hue change within 2× noise.
- **Adoption into M6's base:** `rung2idlum` replaces `rung2id` only if the verdict is "fixes" and pooled SSIM and LPIPS are not worse beyond 2× noise on either set. Otherwise M6 builds on `rung2id`, and E5 is reported as an ablation.
- **Reported without a decision:**
  - every metric on both sets, per scene and pooled;
  - the hue error in every scene, the saturation ratio, the angle error and the pseudo-target bm PSNR;
  - the share of clipped channel values;
  - the H1 rule for `rung2idlum` − `detach` on LOM (exploratory; it changes neither H1 nor H1b).
- **Overexposure (exploratory; it cannot change H1-over, and nothing is tuned on it):**
  - "Colour accounts for part of the overexposure gap" if pooled bm PSNR of `rung2idlum` − `rung2id` rises beyond 2× noise.
  - Report the fraction of `rung2id`'s −1.20 dB pooled gap to `detach` that it closes, and the saturation ratios.
  - No direction is predicted.
- **Limits stated before results:**
  - Detection limit: 2× noise on bike's varying-set hue is about 8–11° (*inferred* from `rung2id`'s *measured* sd of 5.6°), against a 14.7° gap to `detach`.
  - `detach`'s own bike hue error falls from 31.8° on LOM to 12.3° on the varying set (*measured*; cause not established), so E5 can remove only the part caused by per-channel application.
  - Luminance scaling keeps the dark photos' colour noise, so LPIPS could get worse even if hue improves (*inferred*). The adoption rule checks this.
- **Reproduce:** branch `main`, commit `01d43c5`; plan `Luminance-GS/Implementation_guides/E5_luminance_plan.md`.
- **Next:**
  - code behind `--rung2_color` (default `rgb`), then the unit, regression and smoke tests of plan section 3;
  - ask Bart before the 45-run batch (about 3.5 h, *inferred*).

### 2026-11-25: E5 code: `--rung2_color` and variant `rung2idlum`; unit, regression and smoke tests pass

- **Rung / type:** Rung 2 (E5) · code. As planned in `E5_luminance_plan.md` section 3.
- **What was done:**
  - `rung2.py`:
    - `map_pixels(..., color="rgb")` with the luminance branch;
    - `clipped_share` (the share of channel values the pseudo-target clips at 1).
  - `simple_trainer_ours.py`:
    - `Config.rung2_color` (default `rgb`);
    - `rung2_forward` passes it on, and `projected` = (Y, Y, Y) in luminance mode;
    - refusal without `--curve_model rung2`;
    - the colour mode in the start-up and grad-check prints.
  - `diagnostics.py`: `MODEL_DEFAULTS["rung2_color"]`, and `"color"` in `rung2_state.json`.
  - `rescore_runs.py`: `MODEL_FLAGS`.
  - `run_rung0.py`: variant `rung2idlum` (also in `NOT_IN_RUNG0`).
  - `test_rung2.py`: tests 15–16.
  - `rung2_ablation.py`:
    - `--mode lum` (→ `results/rung2/summary_e5/`), with `detach` alongside as context, the F/s/γ identity check, the clipped share and the readings of the previous entry;
    - `EXPECTED_ALL` entries for `rung2idlum`, and for `rung2id` with `rung2_color: rgb` (`cfg.json` files without the key count as `rgb`).
  - Docs: `curve_estimation.md` and `CLAUDE.md`.
- **Tests (all *measured*):**
  - **Unit tests: 16/16 pass.**
    - The 14 existing tests are unchanged.
    - `rgb` equals the M3 formula bit for bit (`torch.equal`) under `none`, `s` and `all`.
    - **Grey pixels:** luminance vs `rgb` max |Δ| is 1.2e-7. That is above the plan's 1e-7, from float32 rounding of the channel mean; the test tolerance is 1e-6.
    - **Ratios:** channel ratios are kept to 1.8e-7 (relative), and the output's channel mean equals L_k(Y) to 1.2e-7.
    - **Gradients:** they follow `--rung2_attach`, and d/ds_k matches central differences (rel. 1e-5).
  - **Regression:** a 300-step `rung2id` smoke on the varying set (buu, seed 0) against M5's `results/vexp/smoke_m5/buu_rung2id_seed0`.
    - F, s, heights, γ, `exposures_by_step.csv` and every pseudo-target column are identical (max |Δ| 0).
    - The 3DGS side differs: validation PSNR by 2.0e-4 dB, render columns by up to 2.5e-3 dB, the loss log by 1.8e-5.
    - A repeat of the same new-code run differs from the first by the same order (1.1e-4 dB, 4.3e-3, 1.2e-5).
    - So the 3DGS training is not bit-reproducible run to run on this GPU, and this is not the code change. The curve, the exposures and the pseudo-targets are bit-reproducible.
  - **Smokes:** 300 steps, buu, seed 0: `rung2id` and `rung2idlum` on LOM, the varying set and `over_exp` (`smoke_e5/` under `rung2/`, `vexp/`, `overexp/`).
    - **Runs:** all ok, about 0.5 min each, and all re-scored (7 s each).
    - **The pair, on every set:**
      - F, s and γ are identical (max |Δ| 0.0);
      - the pseudo-targets differ (pseudo bm PSNR by 0.64, 0.57 and 0.32 dB);
      - `cfg.json` and `rung2_state.json` carry the right colour.
    - **`over_exp` reads `over_exp/`:** mean training input 0.915, against 0.091 on LOM.
  - **Ablation selftest:** `rung2_ablation.py --mode lum --selftest` (the luminance arm read from `rung2id`):
    - all 273 `rung2idlum` − `rung2id` effect rows are exactly 0, and the F/s check gives 0;
    - it reproduces the `over_exp` `rung2id` − `detach` gap: −1.20 dB (16.0×);
    - `rung2id`'s clipped share is 0 on LOM and the varying set, and 1.3% pooled on `over_exp` (input saturation).
  - **Refusal:** `--rung2_color luminance` without `--curve_model rung2` exits with the message.
- **Reproduce:**
  - branch `main`, commit `01d43c5`, plus uncommitted changes to the seven `examples/` files above;
  - `python test_rung2.py`;
  - `python run_rung0.py --root ../results/rung2/smoke_e5 --variants rung2id rung2idlum --scenes buu --seeds 0 --max_steps 300`, the same with `--data_root ../data/LOM_vexp --root ../results/vexp/smoke_e5`, and with `--exp_name over_exp --root ../results/overexp/smoke_e5`;
  - then `rescore_runs.py --root <smoke root> --ref_root ../results/rung0`.
- **Next:** Bart's OK for the 45-run batch (about 3.5 h, *inferred* from M5's per-run minutes), with the PC kept awake.

### 2026-11-25: E5 batch: 45 `rung2idlum` runs, all ok and re-scored

- **Rung / type:** Rung 2 (E5) · experiment (batch). Launched on Bart's OK.
- **What was done:**
  - `rung2idlum` on LOM, the varying set and `over_exp`, seeds 0–2, 15 runs each, then re-scoring of the three roots.
  - A stay-awake helper (`SetThreadExecutionState`, ES_CONTINUOUS | ES_SYSTEM_REQUIRED) watched the launcher. No power setting was changed.
- **Reproduce:** branch `main`, commit `01d43c5`, plus uncommitted changes to the seven `examples/` files of the previous entry. From `examples/`:
  - `python run_rung0.py --root ../results/rung2 --variants rung2idlum --seeds 0 1 2`
  - `python run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants rung2idlum --seeds 0 1 2`
  - `python run_rung0.py --exp_name over_exp --root ../results/overexp --variants rung2idlum --seeds 0 1 2`
  - then `python rescore_runs.py --root ../results/<root> --ref_root ../results/rung0` for `rung2`, `vexp` and `overexp`.
- **Results (measured, from each root's `runs.csv`):**
  - 45 of 45 `ok` (return code 0), and all 45 re-scored (7–8 s each).
  - **Minutes per run:**
    - LOM 3.4–5.8 (mean 4.1);
    - varying 3.5–6.1 (mean 4.3);
    - `over_exp` 3.7–8.2 (mean 4.8; shrub 8.1–8.2).
  - **Timeline:** training ran 13:53–17:12 and re-scoring finished 17:18, so the batch took 3 h 25 min.
  - No run was above 15 min, so the PC did not sleep. The helper log ends "stopped 17:19:25: launcher 45628 exited; sleep request cleared".
- **Next:** `rung2_ablation.py --mode lum` and the exploratory H1 checks (next entry).

### 2026-11-25: E5 results: luminance fixes bike's hue but costs buu and sofa; not adopted, so M6 builds on `rung2id`

- **Rung / type:** Rung 2 (E5) · experiment. The readings were pre-registered on 2026-11-25, before any code or run ("E5 plan approved").
- **Reproduce:** from `examples/`:
  - `python rung2_ablation.py --mode lum` → `results/rung2/summary_e5/`.
  - `python rung2_ablation.py --mode h1 --a rung2idlum --a_roots ../results/rung2 --b detach --b_roots ../results/rung0 --official_roots ../results/rung0 --extra rung2id --title "E5, exploratory" --out ../results/rung2/summary_e5_h1`
  - The same with `--a_roots`, `--b_roots` and `--official_roots ../results/overexp --exp_name over_exp --out ../results/overexp/summary_e5`.
- **Built-in check:** F, s and γ are identical to `rung2id`'s in all 45 pairs (max |Δ| 0.0). Any difference is the colour handling alone.
- **Results (measured; `rung2idlum` − `rung2id`; ×noise; * = real):**

  | Scene | bm PSNR, LOM | bm PSNR, varying | hue err (°), LOM | hue err (°), varying |
  |---|---|---|---|---|
  | buu | −2.24 (−9.4×) * | −1.64 (−5.8×) * | −2.6 * | −3.6 * |
  | chair | +1.16 (+5.8×) * | +0.84 (+3.8×) * | +2.4 * | +2.5 * |
  | sofa | −1.10 (−1.4×) | −1.91 (−3.1×) * | −0.5 | −0.5 |
  | bike | +2.50 (+38.6×) * | +2.24 (+11.3×) * | 33.6 → 9.6 * | 27.0 → 9.3 (−4.4×) * |
  | pooled | +0.12 (+0.7×) | −0.03 (−0.3×) | −5.7 * | −4.5 * |

  - **Pooled, LOM / varying:**
    - SSIM −0.0131 (−6.7×) * / −0.0135 (−9.8×) *; without shrub still real (−2.4×, −4.8×);
    - LPIPS +0.0006 / −0.0046 (−2.2×, better);
    - raw PSNR −0.74 * / −0.83 *.
  - **Saturation ratio:** rises by +0.29 to +0.49 in every scene. LOM, `rung2id` → `rung2idlum`: chair 0.47 → 0.76, bike 0.52 → 0.88, buu 0.87 → 1.26, sofa 0.86 → 1.34.
  - **Clipped share** (LOM): buu 8.3%, shrub 12.4%, sofa 0.01%.
- **Readings:**
  - **Primary: "fixes at a cost".** Bike's hue falls beyond 2×, but buu (both sets) and sofa (varying) lose bm PSNR beyond 2×.
  - **Adoption: not adopted.** The verdict is not "fixes", and pooled SSIM is worse on both sets. M6 builds on `rung2id`; E5 is reported as an ablation.
  - **H1 rule for `rung2idlum` − `detach` on LOM (exploratory):** 11 of 12 checks meet; buu bm PSNR fails (−1.72, −6.6×). Pooled +0.54 dB (+3.2×).
  - **Overexposure (exploratory):** pooled −1.56 dB (−19.2×; without shrub −1.34), so not "colour accounts for part of the gap". It widens `rung2id`'s −1.20 dB gap to `detach` to −2.75 (fraction closed −1.30). Saturation ratio: `rung2idlum` 0.44, `rung2id` 1.37, `detach` 1.31. H1 rule against `detach`: 1 of 12.
- **Takeaway:**
  - *Measured, and isolated by the built-in check:* applying F per channel causes bike's hue error, since luminance mode removes it, below even `detach`'s 31.8° and 12.3°.
  - *Inferred:* luminance mode keeps the photo's own saturation. That is right only where the input's saturation matches the GT (chair, bike), and too much for buu and sofa. Sofa barely clips, so clipping does not explain sofa's loss. Per-channel F desaturates every scene instead, so neither handling is right everywhere.
  - On overexposure, per-channel F's re-saturation of the washed-out photos was helping.
- **Next:** `E5_results.md`; `M6_rung3_plan.md` on `rung2id`.

### 2026-11-26: M6 step 0: plan checked against the code; zone weights fixed at s_init; harm 3 on the decision scenes

- **Rung / type:** Rung 3 (M6) · decision (step 0 of `M6_rung3_plan.md`). No code, no runs.
- **Why:** the plan's step 0 checks its claims against the code before Bart settles the design and confirms the readings.
- **What was done:**
  - Read every code path the plan names.
  - Recomputed section 1.4's photo statistics with the trainer's loader (`rung2_preview.load_set`, training photos only).
  - Read the `rung2id` run files.
  - Applied the corrections in `M6_rung3_plan.md`; its status now reads "step 0 done".
- **Reproduce:** branch `main`, commit `89b5061`, `examples/` clean (the M6 plan is untracked). The checks were read-only; nothing was saved.
- **Results (measured):**
  - **Confirmed:**
    - every code hook the plan names;
    - its numbers: `rung2id` LOM pooled bm PSNR 23.67 ± 0.07, the detection-limit table, 87–108 curve parameters, `rel_l1_pseudo` 0.0848 pooled;
    - section 1.4: the percentiles match exactly, lit shares and CDF gaps within 0.02, bike's zone targets at level 8 are 230/94/160 (plan 228/94/159).
  - **Discrepancies (rule 8; corrected in the plan):**
    - E5 was already committed; the plan said it was not.
    - F and s depend on the seed through the DataLoader's view order. Across seeds 0–2, `rung2id`'s F differs by up to 7.4e-5 on LOM and 2.0e-4 on the varying set. s differs by up to 5.3e-3 stops, the same size as s's drift from s_init (RMS 0.0014–0.0059). The seed sd of `rel_l1_pseudo` is at most 4.8e-5. Source: `results/{rung2,vexp}/*_rung2id_seed*/diagnostics/rung2_state.json` and `rescore/consistency.csv`.
    - The base's γ is 0.074–0.165. A view with s_k < 0 maps input 1 below 1.
    - The "chromatic in lit zones" shares are a hard w_lit > 0.5 split. The soft shares are 0.76, 0.19 and 0.73 (chair, sofa, bike), and 42–57% of those pixels sit in the ramp.
    - Bike's LOM bm PSNR seed sd is 0.002 dB (`rescore/val_summary.json`), so its 2× bar is about 0.005 dB.
  - **Gaps added to the plan:**
    - refusals for `--rung2_F_init cdf` and `--rung2_s_init zero`;
    - per-zone arrays under new keys only, because `rung2_headstart.py:124` and `rung2_ablation.py:326` and `:541` would broadcast a [2, 255] array without an error;
    - the loss parts keys that `log_losses` reads;
    - `rung3_zones: 1` in `EXPECTED_ALL["rung2id"]`;
    - both PROTECTED lists, since today `rung2_replay.py --mode long` or `--mode overexp` would overwrite A1's and E6's outputs;
    - the exact guide specification;
    - a hash on the preview's predictions, and protection for them.
- **Decisions (Bart, 2026-11-26):**
  - **D6:** the zone weights, targets and shares are fixed per view at s_init and built once on the CPU.
    - s_k's drift is under 1% of the zone width (0.62–1.34 stops).
    - The curve side stays deterministic; a CUDA weighted `bincount` would not be.
    - The preview takes about 2–3 min and A2 about 10 min (*inferred*).
  - **D5:** harm 3 fires if the mean per-scene relative change in `rel_l1_pseudo` over buu, chair, sofa and bike exceeds +20%. Shrub and the pooled value are reported only.
    - Shrub is about 40% of the pooled value.
    - E5's luminance mode moved the pooled value by +8.0%, but buu +12.7%, chair +30.0%, sofa +18.7%, bike +14.3% and shrub −6.4%: a four-scene mean of +18.9%.
- **Takeaway:**
  - The plan is sound. Before any code, the corrections remove a crash at step 0, silent misreads and an unprotected file of pre-registered predictions.
  - *Inferred:* bike's very small noise means harm 1 and 4.2's cost test fire on almost any bike drop. The rule is kept as in M5, E5 and H1.
- **Next:**
  - Bart decides D1–D4 and gives his OK on section 4, by Fri 27 Nov.
  - Then step 1: the decision entry, H4 and the Rung 3 row in `CLAUDE.md`, and the protection lists.
  - Bart commits the plan together with that entry before any M6 code.

### 2026-11-26: M6 step 1: Rung 3 design and readings pre-registered (H4), before any M6 code or run

- **Rung / type:** Rung 3 (M6) · decision. Bart chose D1–D4 as recommended and approved `M6_rung3_plan.md` section 4 as written; D5 and D6 are in the previous entry. No M6 code or run exists.
- **Design (plan section 2):**
  - **Flags:** `--rung3_zones 2` (the default 1 is Rung 2, code path untouched), with `--curve_model rung2 --rung2_F_init identity`; variant `rung3`.
  - **Model:** L_k(x, p) = w_sh(p) F_sh(min(1, 2^{s_k} x)) + w_lit(p) F_lit(min(1, 2^{s_k} x)), on R, G and B.
    - F_sh and F_lit are Rung 2 curves (K = 32 quadratic knots, identity init). One s_k per view (mean 0) and one γ shared by both curves (D3). M = 2 (D2).
  - **Weights (D1, D6):** fixed per view and built once on the CPU, with no gradient.
    - The guide is log2 of the 16-px area average of the s_init-gained grey, bilinear back to full size.
    - w_lit = clamp((g − c_1)/(c_2 − c_1), 0, 1), with c_1 and c_2 the 25th and 75th percentiles of g over all training pixels.
  - **Curve loss:** Σ_m π_k,m [w(t) mse(L_k,m, T_k,m) + λ smooth + 0.5 (mse(x^γ, F_m) + 0.01 mse(x^γ, T_k,m))].
    - T_k,m is the one-bin-shifted HE-CDF of the zone-weighted 1/4-size grey histogram; π_k,m is the zone share.
    - With M = 1 this equals `ExposureCurve.loss`. Weight 10, Rung 2's learning rates, 10k steps, detached. 87–108 curve parameters (2K + N + 1).
- **Comparison:** `rung3` − `rung2id`, paired by seed, seeds 0–2.
  - LOM: `results/rung3/` against `results/rung2/`. Varying set: both in `results/vexp/`.
  - Noise = sqrt(mean of the arms' seed variances); an effect is real above 2×. Pooled is checked against pooled without shrub; shrub never decides.
- **H4:** "A per-pixel convex mix of two shared monotone curves, weighted by exposure-aligned local brightness and each fitted to its zone's histogram, changes quality relative to the single global curve, on LOM or the varying set."
  - **Help:** on either set, pooled bm PSNR higher or pooled LPIPS lower, beyond 2× noise.
  - **Harm signals:**
    1. any decision scene's bm PSNR below −2× noise, on either set;
    2. pooled bm PSNR lower or pooled LPIPS higher beyond 2×, on either set;
    3. on LOM, the mean over buu, chair, sofa and bike of the per-scene relative change in `rel_l1_pseudo` above +20% (D5);
    4. on the varying set, a pooled leak above 0.1, or a pooled s_k slope outside −0.9 to −1.1.
  - **Verdict:** helps, hurts, mixed or no effect, as for H3. No direction is predicted.
- **Bike's hue (4.2):**
  - **"Fixes":** bike's LOM hue error falls beyond 2× noise, does not rise beyond 2× on the varying set, and bike's bm PSNR does not fall beyond 2× on either set.
  - **"Fixes at a cost":** the hue falls, but bike's bm PSNR falls beyond 2×.
  - **"No fix":** anything else.
- **Mechanism check (4.3):** the directions come from the photo-only preview (no normal-light image read) and are logged before the batch.
  - **Saturation:** a decision scene whose preview change in mean pseudo-target saturation on chromatic pixels is at least 0.02 predicts the sign of its LOM validation saturation-ratio change.
  - **Hue:** a bike preview hue-drift change of at least 1° predicts the direction of its LOM hue error.
  - **Readings:** as predicted, partly, not as predicted, or no prediction.
- **Reported without a decision (4.4):**
  - every metric on both sets, with `detach` as context;
  - both curves, γ and the zone shares; s against `rung2id`'s; the curve loss at 10k from two sources;
  - the exploratory H1 rule for `rung3` − `detach`, which changes neither H1 nor H1b;
  - the optional exploratory `over_exp` arm (D4), which cannot change H1-over.
- **Limits stated before results:**
  - locality and zone-wise equalisation change together;
  - one configuration, not tuned;
  - seeds re-test mainly the 3DGS randomness;
  - bike's LOM bm PSNR bar is about 0.005 dB (sd 0.002 dB), so harm 1 and 4.2's cost test fire on almost any bike drop;
  - flattened contrast between zones would be a legitimate "hurts" (risk 1).
  - No default changes before the freeze; Rung 3 is reported as the stretch result.
- **Reproduce:** branch `main`; the plan at commit `1939361` plus the uncommitted step-1 edits (status, step 1, section 11); `Luminance-GS/Implementation_guides/M6_rung3_plan.md` sections 2 and 4.
- **Next:**
  - Bart commits the plan with this entry.
  - Then step 2: code and unit tests (plan section 3, tests 1–2).
  - No run before the regression, the smokes, the preview (step 3) and Bart's OK on the batch (about 2.3 h, or 3.4 h with `over_exp`, *inferred*).

### 2026-11-26: Finished M5/E5 outputs protected (rule 6), with one shared guard for the analysis scripts

- **Rung / type:** setup · code (analysis and replay scripts only; the trainer is untouched, so no run is affected). Bart chose "all of it" on 2026-11-26.
- **Why:**
  - M5's and E5's finished outputs were not protected.
  - Three scripts could overwrite finished folders with a bare command: `rung2_preview.py` (default `preview_final/`, protected since 2026-11-24), `rung2_headstart.py` (`summary_headstart*/`), and `rung2_replay.py --mode long` / `--mode overexp` (A1's `replay_long/`, E6's `overexp/preview/`).
- **What was done:**
  - **New `examples/protected.py`** (stdlib only): `FINISHED`, the 22 finished result folders of CLAUDE.md rule 6, and `refuse_finished(out, tag)`. `python protected.py` lists them.
  - **Folders newly protected:**
    - in `results/rung2/`: M5's and E5's `summary_h3/`, `summary_noprior/`, `summary_h2b/`, `summary_rung2id/`, `summary_e5/`, `summary_e5_h1/` and `replay_long/`, plus the 2026-11-11 `preview/` and `preview_lrF1e-2/`;
    - `results/h1b/summary/` and `summary_seeds012345/`;
    - `results/overexp/summary/`, `summary_e5/` and `preview/`.
  - **Scripts:** `rung2_analyze`, `rung2_ablation`, `rung2_replay`, `rung2_preview` and `rung2_headstart` now check `protected.py` before writing anything.
    - `rung2_analyze.PROTECTED` (M3's folders only) and `rung2_replay.PROTECTED` are removed.
    - The docstrings say which old commands now refuse.
  - **CLAUDE.md:** rule 6 lists the new folders and the two `.md` reports, and the repo map names `protected.py`.
  - **`.claude/settings.json`:** 16 `ask` entries added (52 in total). The `ask` list and `protected.FINISHED` name the same result folders (checked).
  - The older `rung0_analyze`, `rung05_analyze` and `vexp_analyze` are unchanged and can still overwrite their own outputs.
- **Reproduce:** branch `main`, commit `1939361` plus uncommitted changes to the five scripts above and the new `protected.py`. From `examples/`: `python protected.py`, then a bare command such as `python rung2_preview.py`, which must refuse.
- **Results (measured):**
  - All 22 folders exist.
  - Each of the four `guard` functions refused 12 finished paths, citing rule 6.
  - 8 allowed paths (for example `results/rung3/summary`, `results/rung2/preview_new`) are not treated as finished.
  - These 8 bare commands exit 1 before writing: `rung2_headstart.py`, the same with `--seeds 0 1 2`, `rung2_preview.py`, `rung2_replay.py --mode long`, the same with `--mode overexp`, `rung2_ablation.py --mode lum`, the same with `--mode h3`, and `rung2_analyze.py --rung2_variant rung2id`.
  - Two selftests still run (exit 0) and write only into git-ignored smoke folders: `rung2_ablation.py --mode noprior --selftest` and `rung2_headstart.py --seeds 0 1 2 --selftest`.
  - `git status` showed no change under `results/` outside the smoke folders.
- **Takeaway:** finished outputs from Rung 0 to E5 are now refused by every rung2-era script, not only by Claude's edit prompts.
- **Next:** once M6's preview is logged (step 3), add `results/rung3/preview/` to `protected.FINISHED`, rule 6 and the `ask` list.

### 2026-11-26: M6 step 2: Rung 3 code behind `--rung3_zones`; unit tests and the CUDA check pass

- **Rung / type:** Rung 3 (M6) · code. As pre-registered ("M6 step 1"); `M6_rung3_plan.md` section 3, tests 1–2.
- **What was done:**
  - **New `rung3.py`:**
    - `build_zones`, on the CPU: the guide on the s_init-gained grey, the centres, the weight maps, the zone targets (histc's float32 bins, float64 sums) and the zone shares;
    - `ZoneExposureCurve`: θ [2, K], s, ρ, with the zone constants as buffers; the weight maps are not saved.
  - **`simple_trainer_ours.py`:**
    - `Config.rung3_zones` (default 1) and `Config.rung3_blur` (16);
    - the refusals of plan 2.4;
    - `build_rung3`, `rung3_forward` and the zone-loss branch in `train()`;
    - grad-check and end-of-run prints.
  - **`diagnostics.py`:**
    - `MODEL_DEFAULTS`;
    - npz and state written under new keys only (no `curve_global`, `F_heights`, `F_grid` or `heights`);
    - `curve_state.pt` gains `zones`;
    - `_load_run_state` checks the recomputed constants within 1e-6;
    - `example_*_wlit.png`.
  - **`rescore_runs.MODEL_FLAGS`**, and in `run_rung0.py` the variant `rung3` (also in `NOT_IN_RUNG0`).
  - **New `test_rung3.py`.**
  - **Docs:** `curve_estimation.md` ("Rung 3 as built"), `CLAUDE.md` (flags, repo map), the plan (status, step 2).
  - The guide's area step is adaptive pooling to (H // 16, W // 16), the same operation as the plan's `interpolate(mode="area", scale_factor=1/16)` but with integer division; the plan now says so.
- **Reproduce:**
  - Branch `main`, commit `6679632` plus uncommitted changes to the files above.
  - From `examples/`: `python test_rung3.py`, `python test_rung3.py --cuda`, `python test_rung2.py`.
- **Results (measured):**
  - **Unit tests: 9/9 pass, and `test_rung2.py` 16/16.**
    - **M = 1:** zone targets, composed curves, pseudo-targets and the loss (steps 0 and 3000, `low` and `over_exp`) equal Rung 2's bit for bit.
    - **Equal curves with w = 1/2:** they equal Rung 2's to 0.0.
    - **Histogram:** with weight 1, the counts equal `torch.histc`'s exactly, on 4096 bin-edge values and on three buu training photos (374 × 499).
    - **Exposure invariance:** guide max |Δ| 4.8e-7 (one float32 ulp); weights 2.4e-7.
    - **Monotonicity, gradients and refusals** hold.
  - **CUDA check:** no run-time-compiled kernel fails. GPU against CPU, max |Δ|: pseudo-target 1.2e-7, composed curves 1.8e-7, loss 1.5e-8. Buffers arrive unchanged.
  - **Trainer refusals on buu data:** the official curve model, `cdf` init, `--rung3_zones 3`, and luminance with `--rung2_s_init zero` all exit with the message.
  - **300-step check run** (buu, seed 0, `--grad_check`, re-scored; in the scratchpad, not one of the plan's smokes):
    - 87 curve parameters; centres 15.98 / 31.36 (×255), c_2 − c_1 = 0.973 stops, matching section 1.4's 16.0 / 31.4; mean zone shares 0.535 / 0.465;
    - no gradient from L_enh or L_low into θ, s or ρ;
    - both curves strictly increasing; |mean s| = 0;
    - re-score val PSNR equals the training eval (8.6632); state and npz hold only the new keys.
- **Takeaway:**
  - The Rung 3 path is built and, at one zone, reproduces Rung 2 exactly. The default path runs no Rung 3 code; test 3 (regression) checks it.
  - **Observed** in buu view 17's w_lit map: the large dark colour checker and the figurine's dark base fall in the shadow zone. *Inferred:* objects larger than the 16-px guide block are zoned by their own brightness, not by their surroundings, so the "lit-zone curve for dark objects" mechanism acts mainly on details smaller than about 16 px. The design is unchanged (rule: nothing retuned); the results should say this.
- **Next:**
  - Step 3: `rung2_replay.py --mode rung3` (the preview), the regression smoke against `results/vexp/smoke_e5/buu_rung2id_seed0`, and the smokes.
  - Then the preview's predictions, its stop rule and its sha256 go into the log, and Bart's OK on the batch.

### 2026-11-27: M6 step 3, tests 3 and 4: the rung2id path is unchanged; the Rung 3 smokes pass

- **Rung / type:** Rung 3 (M6) · code (tests). `M6_rung3_plan.md` section 3, tests 3 and 4.
- **What was done:** five 300-step smokes (buu, seed 0), all re-scored against `results/rung0/buu_baseline_seed0`:
  - `rung2id` and `rung3` in `results/rung3/smoke_m6/` (LOM) and in `results/vexp/smoke_m6/` (varying set);
  - `rung3` in `results/overexp/smoke_m6/`.
  - The checks are a read-only scratchpad script.
- **Reproduce:** branch `main`, commit `490978e`; `examples/` clean apart from the new preview mode in `rung2_replay.py` (next entry). From `examples/`:
  - `python run_rung0.py --root ../results/rung3/smoke_m6 --variants rung2id rung3 --scenes buu --seeds 0 --max_steps 300`;
  - the same with `--data_root ../data/LOM_vexp --root ../results/vexp/smoke_m6`;
  - `--exp_name over_exp --root ../results/overexp/smoke_m6 --variants rung3`;
  - then `rescore_runs.py --root <each> --ref_root ../results/rung0`.
- **Results (measured):**
  - **Test 3, regression** (`results/vexp/smoke_m6/buu_rung2id_seed0` against E5's `results/vexp/smoke_e5/buu_rung2id_seed0`):
    - F on the grid, s, heights, γ, `exposures_by_step.csv` (88 rows) and every pseudo-target column (5 in `diagnostics/`, 21 in `rescore/pseudo_targets.csv`) are identical (max |Δ| 0).
    - The 3DGS side differs as in E5's own repeat: validation PSNR by 3.3e-4 dB, render and fit columns by up to 8.8e-3.
  - **Test 4, smokes:** all 5 runs ok, 0.50–0.57 min each (the LOM `rung2id` timing partner 0.57, `rung3` 0.51).
    - Each `rung3` run: 87 curve parameters, both curves strictly increasing, |mean s| ≤ 2.2e-8.
    - State and npz carry the zone keys and none of `F_grid`, `heights`, `curve_global`, `F_heights`. `curve_state.pt` has `zones` 2. There are 3 w_lit images, and the log has the end print. Re-score val PSNR equals the training eval in every run.
    - Mean zone shares (shadow / lit): LOM 0.535 / 0.465, varying 0.533 / 0.467, `over_exp` 0.493 / 0.507.
    - Centres (×255): LOM 15.98 / 31.36; varying 15.83 / 31.28; `over_exp` 231.34 / 246.76.
    - `over_exp` reads `over_exp/` (mean input 0.915; LOM 0.091).
  - **Preview fidelity:** `rung3.build_zones` on `rung2_preview.load_set("buu", "lom")` gives exactly the zone targets, shares, centres and s_init that the LOM smoke saved in `curve_state.pt` (max |Δ| 0).
- **Takeaway:**
  - The default path runs no Rung 3 code (bit-identical curve side), and every Rung 3 output is in place.
  - On `over_exp`, buu's zones are only log2(246.76 / 231.34) = 0.09 stops apart (LOM 0.97), just above the 0.05 refusal line. *Inferred:* the exploratory overexposure arm barely separates zones, so Rung 3 should differ little from `rung2id` there.
- **Next:** the preview (test 5) and its entry with the predicted directions and the sha256; then Bart's OK on the batch.

### 2026-11-27: M6 step 3, test 5: the preview passes its stop rule; plan 4.3's predicted directions fixed before the batch

- **Rung / type:** Rung 3 (M6) · experiment (photo-only curve replay) and pre-registered predictions. `M6_rung3_plan.md` test 5 and 4.3. No normal-light image was read, and no 3DGS run exists.
- **What was done:**
  - `rung2_replay.py --mode rung3` (new; the trainer's model, optimisers, schedule and gauge) replayed `rung3`'s and `rung2id`'s curve training. 10k steps, seed 0, the same view order for both.
  - On the LOM low-light photos: everything below. On the varying set: the exposure check only.
  - The `rung3` zones come from `rung3.build_zones`, which equals the trainer's build bit for bit (previous entry).
- **Reproduce:** branch `main`, commit `490978e` plus the uncommitted `--mode rung3` in `rung2_replay.py`. From `examples/`: `python rung2_replay.py --mode rung3` (307 s) → `results/rung3/preview/`.
- **Pre-registration record:** `results/rung3/preview/numbers.json`, sha256 `991f45a9d21bf631d0a7a77a2736b167a8cc07e3ce2d0c0c0a3d77731b93974f`. `--mode rung3` of the analysis checks it.
- **Stop rule: passes.**
  - Every curve is strictly increasing on both sets.
  - max |F_sh − F_lit| is 0.17–0.39 on LOM (threshold 0.01).
  - s RMS against the `rung2id` replay: at most 0.032 stops on LOM and 0.0325 on the varying set (buu; limit 0.05).
- **Predicted directions (plan 4.3; LOM; source `tables.md`):**

  | scene | Δ sat, chromatic pixels (rung3 − rung2id) | prediction | lit/shadow brightness: photo, rung2id, rung3 | max \|F_sh − F_lit\| |
  |---|---|---|---|---|
  | buu | +0.102 | val sat ratio up | 2.07, 1.54, 1.23 | 0.386 |
  | chair | +0.096 | up | 2.32, 1.57, 1.27 | 0.344 |
  | sofa | +0.069 | up | 2.27, 1.56, 1.24 | 0.375 |
  | bike | +0.024 | up | 1.72, 1.29, 1.12 | 0.175 |
  | shrub (reported only) | +0.014 | – | 1.85, 1.28, 1.13 | 0.171 |

  - **Hue:** bike's hue drift from the photo changes by −0.72° (rung2id 10.40°, rung3 9.68°). That is below the 1° minimum, so there is **no hue prediction**.
- **Also measured:**
  - **Lighting order:** no view in any scene has its shadow zone brighter than its lit zone, for either model.
  - **Contrast:** the zones flatten the lit/shadow contrast further than `rung2id` already does (risk 1).
  - **Curves:** F_sh > F_rung2id > F_lit at mid-dark levels; for example buu at grid level 16 gives 150, 119 and 85 (×255). γ is unchanged (buu 0.1649 against 0.1647).
  - **Fixed weights (D6):** Rung 3's own s drift is larger than `rung2id`'s in buu (0.031 against 0.006 stops RMS on the varying set). If the weights followed the final s, they would change by at most 0.061 in buu (0.007–0.019 elsewhere).
  - **Section 1.4:** reproduced, except that the soft chromatic shares are 0.55, 0.76, 0.19, 0.73 and 0.59.
- **Takeaway:**
  - The preview gives Rung 3 something to test: distinct curves, less desaturation in every scene, no inverted lighting.
  - *Inferred:* the flatter zone contrast is the main risk for bm PSNR (risk 1). Bike's predicted saturation change (+0.024) barely clears the 0.02 minimum.
- **Next:**
  - Add `results/rung3/preview/` to `protected.FINISHED`, rule 6 and the `ask` list.
  - Write the hash into `rung2_ablation.py --mode rung3` (step 4).
  - Bart's OK on the batch.

### 2026-11-27: M6 batch launched (45 `rung3` runs), readings fixed before results

- **Rung / type:** Rung 3 (M6) · experiment (batch). Started by Claude at 14:48 on Bart's explicit request, after the run-batch pre-flight.
- **Readings:** pre-registered in "M6 step 1" (2026-11-26) and "M6 step 3, test 5" (predictions, sha256 `991f45a9…3974f`). `results/rung3/preview/` is protected.
- **Done so far:**
  - `results/rung3/preview/` added to `protected.FINISHED`, rule 6 and the `ask` list. A re-run of the preview now refuses, and the file's sha256 is unchanged.
  - **Pre-flight:**
    - HEAD `419ffc7`, clean apart from `.vscode/`;
    - all 10 scene folders complete (`over_exp/` on LOM);
    - GPU free (RTX 3080 Ti, no training job); 3.5 TB free;
    - dry runs give 3 × 15 runs with the planned flags (`--curve_model rung2 --rung2_F_init identity --rung3_zones 2`), none already done.
  - **Launch:** a detached PowerShell launcher (PID 11148; scratchpad `m6_batch.ps1`) runs plan section 6's three `run_rung0.py` commands, then `rescore_runs.py --ref_root ../results/rung0` on `results/rung3`, `results/vexp` and `results/overexp`. Console: `results/rung3/batch_console_m6.log`.
  - **Stay-awake:** M5's helper, recreated as scratchpad `stay_awake.ps1` (`SetThreadExecutionState` ES_CONTINUOUS | ES_SYSTEM_REQUIRED, renewed every minute). It watches the launcher and clears the request when the launcher exits. No power setting was changed. Log: `results/rung3/batch_console_m6_stayawake.log`.
- **Reproduce:** branch `main`, commit `419ffc7`. From `examples/`:
  - `python run_rung0.py --root ../results/rung3 --variants rung3 --seeds 0 1 2`;
  - the same with `--data_root ../data/LOM_vexp --root ../results/vexp`;
  - with `--exp_name over_exp --root ../results/overexp`;
  - then `rescore_runs.py` on each root.
  - `rung2_ablation.py` is edited during the batch (next entry); the trainer does not import it.
- **Results:** pending. The first run (`buu_rung3_seed0`) was at 87% after 3 min 35 s (40 it/s).
  - *Inferred:* about 3.4 h of training at 4.3–4.8 min per run, then about 8 min of re-scoring, so it should finish around 18:25.
- **Next:**
  - When it finishes: check all 45 are `ok` and re-scored.
  - Run `rung2_ablation.py --mode rung3` (after its selftest) and the exploratory `--mode h1` commands of plan section 7.
  - Log the readings, write `M6_results.md`, and remind Bart that the helper has stopped by itself.

### 2026-11-27: M6 step 4: `rung2_ablation.py --mode rung3` written; selftest exactly 0

- **Rung / type:** Rung 3 (M6) · code (analysis; the trainer does not import it, so the running batch is unaffected). `M6_rung3_plan.md` section 7 and test 6.
- **What was done (`rung2_ablation.py`):**
  - **`--mode rung3`** → `results/rung3/summary/`.
    - **Arms:** `rung3` − `rung2id` on LOM (`results/rung3` against `results/rung2`), on the varying set (`results/vexp`) and on `over_exp` (`results/overexp`, exploratory), with `detach` as context.
    - **Readings (plan 4.1–4.3), as logged in "M6 step 1":** H4's help and harm signals (harm 3 = the decision-scene mean of the per-scene change in `rel_l1_pseudo`, +20%); bike's hue; the 4.3 check against the preview's predictions.
    - **Hash check:** `numbers.json` is read only if its sha256 equals the logged `991f45a9…3974f`; otherwise the script stops.
    - **Also:** the mechanism (leak, s_k slope, s drift, max |Δs| against `rung2id`), the zone curves, γ, zone shares, the curve loss at 10k (the last 10 logged values and the preview's all-view objective) and three figures.
  - **`EXPECTED_ALL`:**
    - `rung3` (`rung3_zones` 2, `rung3_blur` 16);
    - `rung2id` now also needs `rung3_zones` 1. A `cfg.json` without the key counts as 1, via `CFG_DEFAULTS_ALL`.
  - **Also:** `results/rung3` among the output guard's roots, and the `rel_l1_pseudo` metric.
- **Reproduce:** branch `main`, commit `419ffc7` plus uncommitted changes to `rung2_ablation.py`. From `examples/`:
  - `python rung2_ablation.py --mode rung3 --selftest` → git-ignored `results/rung2/smoke_m5/ablation_rung3_selftest/`.
- **Results (measured):**
  - **Selftest** (the `rung3` arms read from `rung2id`'s runs):
    - all 273 `rung3 − rung2id` effect rows are exactly 0;
    - the readings come out "no effect", "no fix" and "not as predicted", as they must at zero effect;
    - the leak (0.009) and the s_k slope (−1.004) it reads are M5 E1's `rung2id` values.
  - **Hash check:** it refuses a wrong hash and a missing file (simulated in memory; the protected file was not touched).
  - **Regression of the old modes:** `--mode h1 --a rung3 … --selftest` and `--mode lum --selftest` still pass. E5's F/s/γ check gives max |Δ| 0.0.
  - **Run time:** the bug found while testing (unequal columns in the mechanism table) is fixed; the selftest now runs in 2 s.
- **Next:** after the batch, run `--mode rung3` and the two exploratory `--mode h1` commands of plan section 7.

### 2026-11-27: M6 results: H4 **hurts** (Rung 3 −3.5 dB bm PSNR pooled); bike's hue "fixes at a cost"; the 4.3 check "as predicted"

- **Rung / type:** Rung 3 (M6) · experiment. Follows "M6 batch launched" and "M6 step 4" (both today). The readings of "M6 step 1" (2026-11-26) and "M6 step 3, test 5" are applied unchanged; the preview's hash matched (`991f45a9…3974f`).
- **What was done:**
  - **Runs:** 45 `rung3` runs (LOM, the varying set, `over_exp`; seeds 0–2; 10k steps), 14:48–18:40. All `ok`, and all re-scored against `results/rung0/<scene>_baseline_seed0`. 4.0–5.2 min per run (shrub 6.4–8.9).
  - **Analysis:** `--mode rung3`, then the two exploratory `--mode h1` commands of plan section 7.
  - **Stay-awake helper:** stopped with the launcher; no power setting was changed.
- **Reproduce:** branch `main`, commit `419ffc7` (training) plus the uncommitted `rung2_ablation.py` (analysis). From `examples/`:
  - plan section 6's three `run_rung0.py … --variants rung3 --seeds 0 1 2` commands, then `rescore_runs.py` on each root;
  - `python rung2_ablation.py --mode rung3` → `results/rung3/summary/`;
  - `--mode h1` → `results/rung3/summary_h1/` and `results/overexp/summary_m6/`.
- **Results** (`rung3` − `rung2id`, paired by seed, ×noise, * = real; source `results/rung3/summary/tables.md`):

  | scene | LOM bm PSNR | LOM raw PSNR | LOM SSIM | LOM LPIPS | varying bm PSNR | LOM pseudo bm PSNR |
  |---|---|---|---|---|---|---|
  | buu | −4.88 (−22.0×) * | −1.57 * | −0.0318 * | +0.0398 * | −4.45 (−13.6×) * | −5.69 |
  | chair | −3.61 (−15.6×) * | −1.65 * | −0.0315 * | −0.0054 * | −4.03 (−20.0×) * | −3.89 |
  | sofa | −7.69 (−17.8×) * | −4.01 * | −0.0316 * | +0.0251 * | −8.40 (−14.0×) * | −8.98 |
  | bike | −0.70 (−9.0×) * | +0.13 * | −0.0166 * | −0.0183 * | −0.92 (−12.3×) * | −1.28 |
  | shrub | −0.40 (−31.8×) * | −0.09 * | +0.0025 * | +0.0030 | −0.39 (−11.5×) * | −0.60 |
  | pooled | −3.45 (−45.1×) * | −1.44 * | −0.0218 * | +0.0088 (+6.7×) * | −3.64 (−31.2×) * | −4.09 |

- **Readings:**
  - **H4 (4.1): hurts.** There is no help signal.
    - Harm 1 fires in all four decision scenes on both sets, and harm 2 fires for pooled bm PSNR and LPIPS on both sets.
    - Harm 3 does not fire: +16.4% against the +20% limit (buu −0.9%, chair +31.0%, sofa +27.0%, bike +8.4%).
    - Harm 4 does not fire: leak 0.008, slope −1.002.
  - **Bike's hue (4.2): fixes at a cost.** The hue error falls 33.58° → 23.42° on LOM (−10.16°, −7.0×), and by −3.88° on the varying set (−0.9×). Bike's bm PSNR falls by −0.70 dB (LOM) and −0.92 dB (varying).
  - **4.3: as predicted.** The validation saturation ratio rises in buu (+0.256), chair (+0.180), sofa (+0.244) and bike (+0.022, +3.1×).
- **Exploratory:**
  - **H1 rule, `rung3` − `detach`:** 5 of 12 on LOM (pooled −3.04 dB) and 8 of 12 on `over_exp`; neither is supported.
  - **`over_exp`, `rung3` − `rung2id`:** +0.56 dB pooled (+7.4×), still −0.63 dB below `detach`.
- **Post hoc** (after the readings; reads the GT): the lit/shadow brightness ratio, with the preview's definition (zone-weighted mean grey, training views; scratchpad script `m6_gt_contrast.py`, not in the repo).
  - photo: 2.07, 2.32, 2.27, 1.72, 1.85 (equal to the preview's);
  - **GT: 1.56, 1.70, 1.59, 1.33, 1.56** (buu, chair, sofa, bike, shrub);
  - `rung2id` pseudo-targets (preview replay): 1.54, 1.57, 1.56, 1.29, 1.28;
  - `rung3` pseudo-targets (preview replay): 1.23, 1.27, 1.24, 1.12, 1.13.
- **Takeaway:**
  - **The cost is in the pseudo-targets.** Pseudo bm PSNR falls by about as much as validation bm PSNR, with the same sign, in every scene. The trainer did what the preview replayed: the curve losses at 10k are within 3% of the preview's (buu 0.00966 against 0.00992).
  - *Inferred:* equalising each zone's histogram on its own lifts the shadow zone toward the lit one. For example, buu's level 16 maps to 150 on F_sh and 85 on F_lit (×255). So Rung 3's zone contrast (1.12–1.27) falls well below the GT's (1.33–1.70), which one global curve already matches within 0.03 in buu, sofa and bike. This is plan risk 1, realised.
  - Rung 3 is reported as a negative result, and no default changes (plan 4.5).
- **Next:**
  - write `M6_results.md` and update `CLAUDE.md`;
  - protect `results/rung3/summary/`, `summary_h1/` and `results/overexp/summary_m6/`;
  - send Wei an update; A2 is optional.

### 2026-11-27: M6 outputs protected (rule 6); `M6_results.md` and `CLAUDE.md` updated

- **Rung / type:** Rung 3 (M6) · setup. Follows "M6 results" (previous entry).
- **What was done:**
  - **Protected:** `results/rung3/summary/`, `results/rung3/summary_h1/`, `results/overexp/summary_m6/` and `Implementation_guides/M6_results.md` were added to `protected.FINISHED` (the folders), CLAUDE.md rule 6 and the `ask` list in `.claude/settings.json`.
  - **`CLAUDE.md`:** H4's verdict, the Rung 3 row, the repo map and the docs index.
  - **`M6_rung3_plan.md`:** steps 4 and 5 marked done.
  - The stay-awake helper's log shows "stopped 18:40:47: launcher 11148 exited; sleep request cleared".
- **Check (measured):**
  - `python protected.py` lists the three new folders as existing;
  - re-running `rung2_ablation.py --mode rung3`, and the `--mode h1` command into `summary_h1/`, both refuse (exit 1);
  - `summary/tables.md` has the same hash before and after.
- **Rounding note on the previous entry:** "within 0.03 in buu, sofa and bike" uses the exact gaps (0.015, 0.030, 0.033). From the ratios rounded to two decimals, bike's gap reads 0.04, so `M6_results.md` says "within 0.04".
- **Next:** Bart commits; Wei update (draft in `wei_drafts/` on request); A2 optional.

### 2026-11-28: M6 A2: `rung2_replay.py --mode rung3long` written; its reading fixed before the run

- **Rung / type:** Rung 3 (M6) · code (curve-only replay; CPU; the trainer does not import it) and the reading, fixed before the run. Plan step 6, on Bart's request today.
- **What it does:**
  - Per LOM scene, it replays `rung3`'s zone-curve training and `rung2id`'s curve training for 10k and for 50k steps. The machinery is the preview's (`replay_zones`, `replay`): identity init, seed 0, the same view order, and the learning rate decayed to 1% over each replay.
  - Output: `results/rung3/replay_long/`.
- **Reading (no decision depends on it; H4's verdict stands whatever it says):**
  - D = max over the 255-bin grid of |F(10k) − F(50k)|, per zone curve for `rung3` and for `rung2id`'s F.
  - A model is **early-stopped** in a scene if its largest D ≥ 0.01 (A1's line), and **converged by 10k** otherwise.
- **Built-in check:** the 10k replays reproduce the preview's final objectives (`results/rung3/preview/numbers.json`, read only) within 1e-6.
- **Reported only:**
  - the split max |F_sh − F_lit| at both lengths;
  - the pseudo-targets' lit/shadow ratio at both lengths (photo-only, the preview's definition), which shows whether longer training would change the contrast finding of "M6 results";
  - γ, the s RMS between lengths, and the 10k replay's distance from the trainer's mean zone curves.
- **Smoke (measured):** `--scenes buu --steps 1000 --check_steps 1000 --out ../results/rung3/smoke_a2` (git-ignored) runs in 9 s.
  - D = 0 exactly at equal lengths, so the replay is deterministic.
  - Cost: 1.97 ms per `rung3` step and 1.11 ms per `rung2id` step. *Inferred:* about 3 min per scene, so about 16 min in all.
- **Reproduce:** branch `main`, commit HEAD plus the uncommitted `--mode rung3long` in `rung2_replay.py`. From `examples/`: `python rung2_replay.py --mode rung3long`.
- **Next:** run it, then log the result.

### 2026-11-28: M6 A2 result: Rung 3 is early-stopped like its base, but longer training leaves the contrast loss in place

- **Rung / type:** Rung 3 (M6) · experiment (curve-only replay; CPU). The reading was fixed in the previous entry, before the run.
- **What was done:** `python rung2_replay.py --mode rung3long` (from `examples/`), 879 s. Branch `main`, the HEAD commit plus the uncommitted `--mode rung3long` (`rung2_replay.py` sha256 prefix `bdfb0c2788cfae13`). Output: `results/rung3/replay_long/` (`tables.md`, `numbers.json`, `dist_by_step.csv`, two figures).
- **Built-in check: passes in every scene.**
  - The 10k replays reproduce the preview's final objectives exactly (|Δ| < 1e-6, both models).
  - Reported only: the 10k replay's zone curves are within 2e-5 to 7e-5 of the trainer's seed-mean curves.
- **Results** (measured; D = max |F(10k) − F(50k)|, 0–1 scale; ratio = the pseudo-targets' lit/shadow brightness, photo-only):

  | scene | `rung3` D (sh, lit) | `rung2id` D | split 10k → 50k | `rung3` ratio 10k → 50k | `rung2id` ratio 10k → 50k |
  |---|---|---|---|---|---|
  | buu | 0.047, 0.046 | 0.034 | 0.386 → 0.395 | 1.231 → 1.241 | 1.544 → 1.549 |
  | chair | 0.029, 0.055 | 0.036 | 0.344 → 0.365 | 1.267 → 1.280 | 1.568 → 1.566 |
  | sofa | 0.054, 0.038 | 0.038 | 0.375 → 0.392 | 1.238 → 1.249 | 1.558 → 1.564 |
  | bike | 0.068, 0.070 | 0.059 | 0.175 → 0.260 | 1.124 → 1.162 | 1.292 → 1.357 |
  | shrub | 0.021, 0.060 | 0.045 | 0.171 → 0.192 | 1.132 → 1.134 | 1.280 → 1.278 |

- **Reading:**
  - **Both models are early-stopped in every scene.** Every D ≥ 0.01, and Rung 3's largest D exceeds `rung2id`'s in all five scenes.
  - **Where the curves move:** at levels 1–2. For example, buu's F_sh at level 1 goes from 40 to 50 (×255), and `rung2id`'s F from 42 to 51, A1's dark-end pattern.
  - **What does not move:** γ (for example buu 0.1649 → 0.1645). The curve objectives fall slightly at 50k for both models.
- **Takeaway:**
  - Rung 3 stops early in the same way as its base, so the comparison at 10k is like for like.
  - Longer training does not undo the contrast loss behind H4's "hurts". Rung 3's lit/shadow ratio moves by +0.002 to +0.038 and stays at 1.13–1.28, against `rung2id`'s 1.28–1.57 and the GT's 1.33–1.70 ("M6 results", post hoc).
  - *Inferred:* the verdict is not an artefact of the 10k budget. No decision depends on this (plan step 6).
- **Next:**
  - protect `results/rung3/replay_long/` (rule 6);
  - add A2 to `CLAUDE.md` and the plan, and the A2 line to the Wei draft.
  - `M6_results.md` is protected; an A2 addendum there needs Bart's OK.

### 2026-11-28: M6 A2 added to `M6_results.md` as an addendum (Bart's OK)

- **Rung / type:** Rung 3 (M6) · decision (report). No code, no runs.
- **What was done:** with Bart's OK, a section "Addendum (2026-11-28): A2, the long replay" was added at the end of the protected `M6_results.md`, with a one-line pointer under its header. Sections 1–10 are unchanged.
  - The addendum repeats the previous entry's table and reading, and adds the GT ratio column from section 2.
  - It also states two limits: there is no 3DGS in the replay, so 50k-step validation metrics are not measured; and it uses one seed.
  - The numbers come from `results/rung3/replay_long/tables.md`.
- **Also:** CLAUDE.md rule 6 notes the addendum. The file stays protected.
- **Next:** M7, the final tables and figures; freeze on Sat 5 Dec.

### 2026-12-01: M6b step 0: plan checked against the code; the anchored targets shift the average target, so a tied control is added; freeze moved to 7 Dec

- **Rung / type:** Rung 3b (M6b) · decision (step 0 of `M6b_rung3b_plan.md`). No code, no runs.
- **Why:** the plan (written in the project thread on 2026-12-01) asks for its code claims and its approximate quick check (section 1.3) to be checked before Bart settles its decisions.
- **What was done:**
  - Read every code path the plan names.
  - Ran two read-only scripts, piped to the env's Python. Nothing was saved, and only the low-light training photos were read (no normal-light image):
    1. the anchored targets of plan 2.1 with `rung2_preview.load_set` and `rung3.build_zones`, on LOM, the varying set and `over_exp`;
    2. 10k-step replays on LOM with `rung2_replay`'s machinery (seed 0): `rung2id`, `rung3b` (T* in `replay_zones`) and a tied control (one Rung 2 curve fitted to Σ_m π_m T*_m).
  - Revised `M6b_rung3b_plan.md` (status "step 0 done") and wrote `A3_oracle_budget_plan.md` (a draft).
- **Reproduce:** branch `main`, commit `9808e28`, `examples/` clean; both plans untracked. The scripts are described in plan section 1.3. Test 5's preview will reproduce the replay numbers with saved outputs.
- **Results** (measured; source: this session's script output; full tables in plan section 1.3):
  - **Confirmed:**
    - every code claim;
    - the all-ones histogram gives Rung 2's target bit for bit (every view, 5 scenes, 3 sets);
    - every β root exists, exact to 3e-16 in float64;
    - the `rung2id` replay reproduces M6's protected preview (`results/rung3/preview/numbers.json`).
  - **Quick check:** target-level numbers within 0.02, except bike's and shrub's global ratios (2.342 and 1.789, against 2.30 and 1.73) and shrub's β_sh median (1.70 against 1.66).

  | scene | lit/shadow ratio: rung2id / rung3 / rung3b / tied control | split rung3 → rung3b | max \|F_tied − F_rung2id\| |
  |---|---|---|---|
  | buu | 1.544 / 1.231 / 1.504 / 1.550 | 0.386 → 0.161 | 0.070 |
  | chair | 1.568 / 1.267 / 1.622 / 1.678 | 0.344 → 0.107 | 0.042 |
  | sofa | 1.558 / 1.238 / 1.516 / 1.595 | 0.375 → 0.156 | 0.082 |
  | bike | 1.292 / 1.124 / 1.279 / 1.288 | 0.175 → 0.049 | 0.029 |
  | shrub | 1.280 / 1.132 / 1.276 / 1.283 | 0.171 → 0.033 | 0.017 |

  - **Discrepancies (rule 8; corrected in the plan):**
    - the approximation's fitted numbers were off by up to 0.064 (sofa's ratio; bike's split 0.049 against 0.106), so its "a gap above 0.03 means check the code" rule would have fired on correct code;
    - the manipulation check passes with 0.008–0.010 to spare (buu −0.040, sofa −0.042; limit −0.05);
    - plan 1.2's "the flattening … does not need locality" is wrong (New 1);
    - test 1's 1e-9 anchoring tolerance holds only before the float32 cast;
    - the planned β re-score check reads `rung2_state.json`, which `_load_run_state` never reads;
    - a bool tie flag would not survive `rescore_runs`' `--flag value`, so the flag is `--rung3_curves {free, tied}`.
  - **New 1:** M6's zone targets decompose the global target exactly, Σ_m π_m T_m = T (max deviation 1.2e-7).
    - So M6 with tied curves has `rung2id`'s gradients: M6's whole change was letting the curves separate.
    - The anchored targets do not decompose it (Σ_m π_m T*_m − T up to +0.16). The tied control moves F by up to 0.08 and chair's ratio to 1.678.
    - So `rung3b` − `rung2id` mixes locality with a shifted average target.
  - **New 2:** 1^β = 1, so each anchored zone target saturates near M6's level (shadow target reaches 0.99 at levels 14–35, global 22–42). F_sh is pulled up at the shadow zone's top (buu level 32: 215 against 188).
- **Decisions (Bart, 2026-12-01):**
  - **D7:** add the tied control `rung3bt` (`--rung3_curves tied`) on LOM and the varying set, 30 more runs.
    - Section 4 is redrafted on the 2×2: H4b on `rung3b` − `rung3bt`; H4c on R′ = 1 − (`rung3b` − `rung3bt`)/(`rung3` − `rung2id`). The plan's comparisons are reported alongside.
    - Bart confirms section 4 at step 1.
  - **D8:** A3, an oracle error budget (least-squares fits of five curve classes to the training views' GT; CPU), runs only after M6b's step-1 commit and decides nothing.
  - **D5:** the experiment freeze moves from Sat 5 Dec to **Mon 7 Dec** (`CLAUDE.md` updated).
- **Takeaway:** the plan is sound, and with the control it is a clean 2×2 test of M6's explanation. *Inferred:* the likely outcome is explanatory rather than a performance gain. Locality's own contrast effect with anchored targets (`rung3b` − tied control) is 75–95% smaller than M6's (`rung3` − `rung2id`) in the decision scenes.
- **Next:** Bart reviews section 4 and the A3 plan. Then step 1 (the decision entry, H4b and H4c in `CLAUDE.md`, the commit) before any 3b code.

### 2026-12-02: M6b step 1: Rung 3b design and readings pre-registered (H4b, H4c), before any M6b code or run

- **Rung / type:** Rung 3b (M6b) · decision. Bart confirmed `M6b_rung3b_plan.md` section 4 as written, and D2–D4 and D6 as recommended. D1, D5, D7 and D8 are in "M6b step 0" (2026-12-01). No M6b code or run exists.
- **Design (plan section 2):**
  - **Flags:** `--rung3_target {zone, anchored}` and `--rung3_curves {free, tied}`, both acting only with `--rung3_zones 2`; the defaults are M6 exactly. Variants: `rung3b` (anchored) and `rung3bt` (anchored, tied).
  - **Anchored targets:** per view k and zone m, T*_k,m = T_k,m^β_k,m.
    - β is the root of μ_k,m(T_k,m^β) = μ_k,m(T_k). μ is the zone mean on M6's zone-weighted 1/4-size grey histogram, and T_k is the global HE target (D2).
    - Bisection on ln β in [−6, 6], 80 halvings, float64, then cast. Built once on the CPU. An empty zone gets β = 1; a failed root stops the build.
    - Everything else is `rung3`'s.
  - **Tied control:** both zone curves share one θ [1, K].
    - With zone targets it has `rung2id`'s gradients, because M6's zone targets decompose the global target.
    - With anchored targets it fits one curve to their share-weighted average.
  - **Parameters:** `rung3b` 2K + N + 1 (87–108); `rung3bt` K + N + 1 (55–76).
- **The 2×2, paired by seed, seeds 0–2:**
  - **Effects:** L_z = `rung3` − `rung2id` (M6); L_a = `rung3b` − `rung3bt`; A = `rung3bt` − `rung2id`.
  - **Roots:** on LOM, `results/rung3b/` (D6) against `results/rung3/` and `results/rung2/`; on the varying set, all in `results/vexp/`.
  - **Noise:** sqrt(mean of the arms' seed variances); for the four-arm interaction, sqrt(half the sum of the four variances). Real above 2×. Pooled is checked against pooled without shrub; shrub never decides.
- **H4b (4.1):** "With each zone's histogram-equalisation target raised to the power that gives that zone the global target's mean brightness, letting the two curves separate (mixed per pixel by M6's fixed brightness-zone weights) changes quality relative to the same targets with the curves tied, on LOM or the varying set."
  - M6's help rule and harms 1–4, applied to L_a.
    - Harm 3: `rel_l1_pseudo` of `rung3b` against `rung3bt`, decision-scene mean above +20%.
    - Harm 4: `rung3b`'s pooled leak above 0.1, or its slope outside −0.9 to −1.1.
  - Verdict: helps, hurts, mixed or no effect. No direction predicted.
- **H4c (4.2):** "M6's loss comes from the brightness allocation of its zone targets: when the targets give each zone the global target's mean brightness, letting the curves separate costs much less than it did in M6, on LOM and on the varying set."
  - **Quantities:** R′ = 1 − L_a / L_z on pooled bm PSNR; the interaction I = L_a − L_z, per seed.
  - **Explained:** on both sets, I > 2× noise and R′ ≥ 0.75 (D3).
  - **Partly explained:** I > 2× noise on at least one set, and not "explained".
  - **Not explained:** I not above 2× noise on either set ("worse" if below −2× on both).
  - **Not testable:** the preview's manipulation check failed and the batch ran anyway.
  - **Prediction: explained.** Basis (*inferred*, photo-only): with anchored targets, locality's own contrast effect is 75–95% smaller than M6's in the decision scenes ("M6b step 0").
- **4.3 and 4.4:** bike's hue (fixes, fixes at a cost, no fix) and the saturation mechanism check, both on L_a. The 4.4 directions come from the preview (`rung3b` − `rung3bt`) and are logged with its sha256 before the batch.
- **Stop rule (test 5; ask Bart before the batch if any holds):**
  - a curve not strictly increasing;
  - max |F_sh − F_lit| < 0.01 in every decision scene;
  - s more than 0.05 stops RMS from the `rung2id` replay;
  - `rung3b`'s lit/shadow ratio more than 0.05 below `rung2id`'s in a decision scene.
  - **Built-in checks:** the preview reproduces step 0's replay within 1e-6, and tied `rung3` matches `rung2id` within 1e-4.
- **Reported without a decision (4.5):**
  - A, `rung3b` − `rung2id`, and R as first drafted;
  - every metric, with `detach` as context;
  - the exploratory H1 rule;
  - the optional `over_exp` arm (D4: `rung3b` only, not attributed to locality);
  - A3, separately.
- **Limits stated before results (section 5):**
  - the power anchors each zone's mean but keeps its saturation;
  - 3b's split is 28–42% of M6's;
  - `rung3bt` is a control, not a candidate;
  - one configuration;
  - seeds re-test mainly the 3DGS randomness.
  - No default changes before the freeze (Mon 7 Dec).
- **Reproduce:** branch `main`, commit `79f0545` plus the uncommitted step-1 edits (the plan's status, step 1 and section 11; `CLAUDE.md`). The design and readings are `Luminance-GS/Implementation_guides/M6b_rung3b_plan.md` sections 2 and 4.
- **Next:**
  - Bart commits the plan with this entry.
  - Then Bart sets A3's predictions (logged), and step 2 starts: code and unit tests (plan section 3, tests 1–2).
  - No run before the regression, the smokes, the preview (step 3) and Bart's OK on the batch (about 5 h, or 6.3 h with `over_exp`, *inferred*).

### 2026-12-02: A3 predictions: the oracle error budget's predictions fixed before any A3 code or run

- **Rung / type:** analysis (A3, alongside M6b) · decision. Bart approved `A3_oracle_budget_plan.md` and set its predictions after M6b's step-1 commit (`8928c33`). No A3 code or run exists, and no normal-light image has been read for it.
- **Why:** A3 reads the training views' GT, so its predictions must be fixed before it runs. It runs after M6b's pre-registration, so M6b's readings cannot be shaped by it.
- **What A3 is (plan sections 1–2):**
  - least-squares fits of five curve classes to the LOM training views' normal-light images, all on Rung 2's 32 quadratic knots:
    - O-R2: one F plus s_k;
    - O-view: one curve per view;
    - O-R3: M6's two zone curves;
    - O-RGB: one curve per channel;
    - O-lum: E5's luminance mode;
  - scored as pseudo-targets, next to `rung2id`'s trained curves ("actual") and the 2D enhancers that LOM ships;
  - CPU only. It decides nothing.
- **Definitions (plan section 4):**
  - the score is bm PSNR (`psnr_gt_mean`) per training view at full resolution, averaged per scene;
  - "actual" is averaged over seeds 0–2;
  - pooled is the five-scene mean;
  - the decision scenes are buu, chair, sofa and bike;
  - threshold d = 0.5 dB (Bart).
  - The fits are deterministic, so each prediction holds or fails with no noise test.
- **Predictions (Bart, 2026-12-02):**
  - **P1:** O-view − O-R2 < 0.5 dB in every decision scene. The reduction to one curve plus exposure loses little, even with perfect targets.
  - **P2:** O-R3 − O-R2 < 0.5 dB pooled. Locality has little headroom on LOM.
  - **P3:** O-R2 − actual > O-R3 − O-R2 in every decision scene. The unsupervised target costs more than locality could gain.
  - **P4:** O-lum < O-R2 in every decision scene. With perfect curves, per-channel application beats luminance mode.
  - **P5:** O-RGB − O-R2 < 0.5 dB in every decision scene. One curve for all channels is enough.
  - **Basis of P4 and P5** (*inferred*): an exposure change passes through the camera's tone curve channel by channel, so the low → normal mapping should be one per-channel curve.
- **Readings:**
  - each prediction holds or fails, with the per-scene values reported;
  - a failed built-in check (plan section 5) makes the affected predictions "not testable" until the code is fixed;
  - nothing is retuned.
- **Reproduce:** branch `main`, commit `db2cc84` (`examples/` clean) plus the uncommitted status, section 0, section 4 and step 1 edits to `Luminance-GS/Implementation_guides/A3_oracle_budget_plan.md`.
- **Next:**
  - Bart commits the plan with this entry.
  - Then M6b step 2 (code and unit tests).
  - A3's script (`examples/oracle_budget.py`; plan section 7) is written while M6b's batch runs, or earlier if the CPU is free; it never edits a file the trainer imports.

### 2026-12-02: M6b step 2: Rung 3b code behind `--rung3_target` and `--rung3_curves`; unit tests and the CUDA check pass

- **Rung / type:** Rung 3b (M6b) · code. As pre-registered ("M6b step 1"); `M6b_rung3b_plan.md` section 3, tests 1–2.
- **What was done:**
  - **`rung3.py`:**
    - `zone_mean`, `anchor_beta`, `anchor_view` and `anchor_targets` (plan 2.1: bisection on ln β in [−6, 6], 80 halvings, float64, T* cast once to float32);
    - `build_zones(..., target)`: `anchored` replaces the targets by T* and adds `betas`; `zone` returns M6's dict unchanged;
    - `ZoneExposureCurve(..., curves, target)`: `tied` uses one θ [1, K] for both zones; `zone_betas` is a non-persistent buffer; `M` now counts zones; `summary()` gains `target`, `curves` and `zone_betas`.
  - **`simple_trainer_ours.py`:** `Config.rung3_target` (`zone`/`anchored`) and `Config.rung3_curves` (`free`/`tied`), both `Literal`s; the refusal without `--rung3_zones 2`; `build_rung3` passes both and prints the β medians and ranges.
  - **Other files:**
    - `diagnostics.MODEL_DEFAULTS` and `rescore_runs.MODEL_FLAGS` gain both flags; the npz gains `rung3_target`, `rung3_curves` and `zone_betas`;
    - `run_rung0.py`: variants `rung3b` and `rung3bt`, both in `NOT_IN_RUNG0`;
    - `test_rung3.py`: tests 10–16, and `--cuda` in three configurations;
    - docs: `curve_estimation.md` ("Rung 3b as built"), `CLAUDE.md` (flags, repo map) and the plan's status.
- **Reproduce:** branch `main`, commit `2746269` plus uncommitted changes to the six `examples/` files above. From `examples/`:
  - `python test_rung3.py`, `python test_rung3.py --cuda`, `python test_rung2.py`;
  - check runs: `run_rung0.py --root <scratchpad>/m6b_check --variants rung3b rung3bt --scenes buu --seeds 0 --max_steps 300`, then `rescore_runs.py --root <same> --ref_root ../results/rung0`.
- **Results (measured; console output and the scratchpad run files):**
  - **Unit tests: `test_rung3.py` 16/16 (M6's 9 unchanged), and `test_rung2.py` 16/16.**
    - Decomposition: max |Σ_m π_m T_m − T| is 7.6e-8 (synthetic) and 1.0e-7 (buu).
    - Anchoring: |μ(T*) − μ(T)| at most 2.2e-16 in float64 and 1.1e-8 after the cast.
    - On buu's training photos β_sh is 1.99 (1.72–2.81) and β_lit 0.37 (0.33–0.41), step 0's values.
    - Tied curves against Rung 2: the gradients agree to 3.0e-8 (relative), with M6's targets and with Rung 2 fitted to Σ_m π_m T*_m. The losses differ by a constant (drift 1.5e-8); the pseudo-targets differ by 3.0e-8.
    - Also checked: w ≡ ½ gives β = 1 (to 2.2e-16); empty zones, the no-root case, refusals, determinism, and the state round trip.
  - **CUDA check:** GPU against CPU within 2.4e-7 in all three configurations (zone/free, anchored/free, anchored/tied). M6's configuration gives its step-2 values (1.2e-7, 1.8e-7, 1.5e-8).
  - **Trainer refusals (buu data):**
    - `--rung3_target anchored` and `--rung3_curves tied` without two zones exit with the message, though the TensorBoard event file is already written, as for M6's refusals;
    - `--rung3_target global` is refused by tyro.
    - The runner refuses `rung3b` in `results/rung0`.
  - **300-step check runs** (buu, seed 0; scratchpad, not the plan's smokes):
    - `rung3b`: 87 curve parameters, θ (2, 32), split 0.0058; `rung3bt`: 55 parameters, θ (1, 32), identical zone curves. Both are strictly increasing, with |mean s| ≤ 2.7e-9.
    - The stored betas and `zone_targets` equal a CPU rebuild from `rung2_preview.load_set` bit for bit, so the preview sees the trainer's targets.
    - The re-score's val PSNR equals the training eval (8.6778 and 8.6894). The new state and npz keys are present; there is no `F_grid` or `curve_global`.
    - 0.57 and 0.53 min.
- **Takeaway:** Rung 3b and its control are built. The default path's unit tests and M6's CUDA values are unchanged; test 3 (step 3) checks the default training path bit for bit.
- **Next:** step 3:
  - regression smokes (`rung3` against `smoke_m6`, `rung2id` against `smoke_e5`) and the plan's smokes;
  - `rung2_replay.py --mode rung3b` (the preview, which must reproduce step 0's replay within 1e-6);
  - the preview's predictions and sha256 logged, then Bart's OK on the batch.

### 2026-12-02: M6b step 3: the default paths are unchanged, the smokes pass, and the preview passes its stop rule; plan 4.4's predicted directions fixed before the batch

- **Rung / type:** Rung 3b (M6b) · code (tests) and experiment (photo-only curve replay), plus pre-registered predictions. `M6b_rung3b_plan.md` tests 3–5. No normal-light image was read, and no batch run exists.
- **What was done:**
  - **Smokes:** eight 300-step runs (buu, seed 0), all `ok` and re-scored against `results/rung0/buu_baseline_seed0`. The commands are plan section 6's four smoke commands, run into `results/rung3b/smoke_m6b/`, `results/rung3/smoke_m6b/`, `results/vexp/smoke_m6b/` and `results/overexp/smoke_m6b/`.
  - **Checks:** a read-only scratchpad script compared the smokes with M6's and E5's.
  - **New `rung2_replay.py --mode rung3b`** (the preview): `rung2id`, `rung3b`, `rung3bt` and tied `rung3` replayed 10k steps per scene with M6's machinery (seed 0, the same view order). LOM in full; the varying set for the exposure check.
- **Reproduce:** branch `main`, commit `3b88d1e` plus the uncommitted `--mode rung3b` in `rung2_replay.py`. From `examples/`: the smoke commands, then `rescore_runs.py --root <each> --ref_root ../results/rung0`; then `python rung2_replay.py --mode rung3b` (574 s) → `results/rung3b/preview/`.
- **Test 3, regression:** the curve side is identical to M6's and E5's smokes (max |Δ| 0) for `rung3` on LOM and on the varying set (against `smoke_m6`) and for `rung2id` (against `smoke_e5`).
  - **Compared:** curves, heights, s, γ, shares and centres; `exposures_by_step.csv` (88 rows); every pseudo-target column (5 in `diagnostics/`, 21 in `rescore/`).
  - The 3DGS side differs by at most 0.0017 dB of validation PSNR (GPU nondeterminism, as in E5 and M6).
- **Test 4, smokes:**
  - `rung3b` has 87 curve parameters and `rung3bt` 55 (θ (1, 32), identical zone curves).
  - All curves are strictly increasing, with |mean s| ≤ 2.2e-8.
  - The betas and `zone_targets` equal a CPU rebuild bit for bit on LOM, the varying set and `over_exp`, and the npz betas equal the state's.
  - The re-score equals the training eval.
  - 0.50–0.57 min per run, against `rung3`'s 0.50–0.52. The last two runs overlapped a 30-s test of the preview mode.
- **Test 5, preview: the stop rule passes.**
  - Every curve is strictly increasing on both sets.
  - `rung3b`'s split is 0.049–0.161 on LOM (no collapse).
  - s RMS against the `rung2id` replay is at most 0.0199 (`rung3b`) and 0.0324 (`rung3bt`) stops, both on varying-set buu (limit 0.05).
  - The manipulation check passes: `rung3b`'s ratio minus `rung2id`'s is −0.040 (buu), +0.054, −0.042, −0.014 (limit −0.05).
- **Built-in checks: pass.**
  - The `rung2id` replay reproduces M6's preview exactly (objective and ratio |Δ| = 0).
  - The replays reproduce step 0's printed numbers: gaps ≤ 4.7e-4 for 3-decimal values and ≤ 0.5 at ×255.
  - Tied `rung3` matches the `rung2id` replay's F within 1.2e-7.
  - **Plan deviation (rule 8):** the plan said "within 1e-6" for step 0. Step 0 printed rounded values only, so this check ran at that precision (0.6 of the last digit).
- **Pre-registration record:** `results/rung3b/preview/numbers.json`, sha256 `80a23e912a4169184998abba6ebf5ae26c622073555f604599d5ea5306af0787`. `--mode rung3b` of the analysis will check it.
- **Predicted directions (plan 4.4, on `rung3b` − `rung3bt`; LOM; source `results/rung3b/preview/tables.md`):**

  | scene | Δ sat, chromatic pixels | prediction (val sat ratio) | lit/shadow: rung2id / rung3 (M6) / rung3bt / rung3b | split |
  |---|---|---|---|---|
  | buu | +0.039 | up | 1.544 / 1.231 / 1.550 / 1.504 | 0.161 |
  | chair | +0.030 | up | 1.568 / 1.267 / 1.678 / 1.622 | 0.107 |
  | sofa | +0.036 | up | 1.558 / 1.238 / 1.595 / 1.516 | 0.156 |
  | bike | −0.001 | no prediction | 1.292 / 1.124 / 1.288 / 1.279 | 0.049 |
  | shrub (reported only) | +0.001 | – | 1.280 / 1.132 / 1.283 / 1.276 | 0.033 |

  - **Hue:** bike's hue drift changes by −0.34° (`rung3b` − `rung3bt`), below the 1° minimum, so there is **no hue prediction**.
  - **Also measured:**
    - no view of any model has its shadow zone brighter than its lit zone;
    - γ of `rung3b` and `rung3bt` agree (buu 0.1546 / 0.1546; `rung2id` 0.1647);
    - the betas are as step 0's (buu β_sh 1.99, range 1.72–2.81).
- **Protected:** `results/rung3b/preview/` was added to `protected.FINISHED`, CLAUDE.md rule 6 and the `ask` list. A re-run of the preview now refuses (exit 1), and the file's sha256 is unchanged.
- **Takeaway:**
  - Rung 3b behaves as planned. `rung3b` differs from its tied control by a split of 0.05–0.16 and lowers the lit/shadow ratio by 0.007–0.079, against M6's 0.15–0.32.
  - *Inferred:* the saturation change against the control is small but positive in buu, chair and sofa.
- **Next:** Bart's OK on the batch (step 4). It is 60 runs, about 5 h, or about 75 runs and 6.3 h with `over_exp` (*inferred* from M6's minutes), so it needs the stay-awake helper. Then `rung2_ablation.py --mode rung3b`, with the sha256 above as a constant, is written during the batch.

### 2026-12-02: M6b batch launched (75 runs, `rung3b` and `rung3bt`), readings fixed before results

- **Rung / type:** Rung 3b (M6b) · experiment (batch), step 4. Started by Claude at 15:47 on Bart's explicit request ("include the optional over_exp runs ... launch"), after the run-batch pre-flight.
- **Readings:** pre-registered in "M6b step 1" (2026-12-02, commit `8928c33`) and "M6b step 3" (the 4.4 predictions, sha256 `80a23e91…af0787`). `results/rung3b/preview/` is protected.
- **Pre-flight:**
  - HEAD `a1b7b03`, clean apart from `.vscode/`;
  - all 10 scene folders complete (`low/`, `high/`, COLMAP, transforms; `over_exp/` on LOM);
  - GPU free (RTX 3080 Ti, no training process); 3.8 TB free;
  - the dry runs list 30 (`results/rung3b`), 30 (`results/vexp`) and 15 (`results/overexp`) runs, none already done, with the planned flags (`--curve_model rung2 --rung2_F_init identity --rung3_zones 2 --rung3_target anchored`, plus `--rung3_curves tied` for `rung3bt`).
- **Launch:**
  - A detached PowerShell launcher (PID 39216; scratchpad `m6b_batch.ps1`) runs plan section 6's three `run_rung0.py` commands, then `rescore_runs.py --ref_root ../results/rung0` on `results/rung3b`, `results/vexp` and `results/overexp`.
  - Console: `results/rung3b/batch_console_m6b.log`. The launcher holds it open while a step runs, so progress is read from each root's `runs.csv` and `logs/`.
- **Stay-awake:** M5's helper, recreated as scratchpad `stay_awake.ps1` (PID 49844). It renews `SetThreadExecutionState` ES_CONTINUOUS | ES_SYSTEM_REQUIRED every minute, and clears the request when the launcher exits. No power setting was changed. Log: `results/rung3b/batch_console_m6b_stayawake.log`.
- **Reproduce:** branch `main`, commit `a1b7b03`. From `examples/`:
  - `python run_rung0.py --root ../results/rung3b --variants rung3b rung3bt --seeds 0 1 2`;
  - the same with `--data_root ../data/LOM_vexp --root ../results/vexp`;
  - `python run_rung0.py --exp_name over_exp --root ../results/overexp --variants rung3b --seeds 0 1 2`;
  - then `rescore_runs.py` on each root.
- **Results:** pending.
  - The first run (`buu_rung3b_seed0`) was at 15% after 31 s (48.9 it/s; `results/rung3b/logs/buu_rung3b_seed0.log`).
  - *Inferred* from M6's `rung3` minutes per scene and set (`runs.csv`; LOM 4.10–6.76, varying 4.13–6.66, `over_exp` 4.28–8.55): about 6.2 h of training plus about 12 min of re-scoring, so it should finish around 22:15.
- **Next:**
  - While it runs (CPU only; no edits to files the trainer imports, or to `run_rung0.py` and `rescore_runs.py`): `rung2_ablation.py --mode rung3b` and its selftest (plan test 6), then A3's script.
  - When it finishes: check all 75 are `ok` and re-scored; run `--mode rung3b` and the exploratory `--mode h1` commands of plan section 7; log the readings.

### 2026-12-02: M6b step 4 (during the batch): `rung2_ablation.py --mode rung3b` and its selftest (plan test 6)

- **Rung / type:** Rung 3b (M6b) · code (analysis). CPU only. Written while the batch ran; no file that the trainer, `run_rung0.py` or `rescore_runs.py` imports was touched.
- **Why:** plan section 7 and test 6. The readings pre-registered in "M6b step 1" are coded before any M6b result is read.
- **What was done** (`examples/rung2_ablation.py`):
  - **`--mode rung3b`** writes `results/rung3b/summary/`.
    - **Arms per set:** `rung3b`, `rung3bt`, `rung3` and `rung2id`. LOM reads `results/rung3b`, `rung3` and `rung2`; the varying set reads `results/vexp`.
    - **`over_exp`:** `rung3b`, `rung3` and `rung2id` (`results/overexp`). `detach` is context everywhere.
    - **Contrasts:** L_a, L_z, A, `rung3b` − `rung2id` and `rung3b` − `rung3`, paired by seed, on every metric and extra.
  - **Readings, as logged:**
    - **H4b on L_a,** with M6's help signals and harms 1–4. Harm 3 compares `rung3b` against `rung3bt`; harm 4 uses `rung3b`'s leak and slope.
    - **H4c:** the interaction I = L_a − L_z per seed. Its noise is sqrt(half the sum of the four arms' seed variances). R′ = 1 − L_a/L_z on pooled bm PSNR. Verdicts: explained, partly, not explained (worse), or not testable (used only if the preview's manipulation check had failed).
    - **Bike's hue and the 4.4 check,** both on L_a. The predictions are read only if `results/rung3b/preview/numbers.json` has sha256 `80a23e91…af0787` (constant `PREVIEW_M6B_SHA256`).
  - **Reported, not decided:**
    - R (first draft); A and `rung3b` − `rung2id` with M6's signals; harm 3 per contrast;
    - mechanism: leak, slope, drift, and max |Δs| against `rung2id` for the three Rung 3 arms;
    - curves at grid levels 1–64, split, γ, β and zone shares;
    - the previews' lit/shadow ratios beside M6's GT ratios (a constant from `M6_results.md` section 2; no GT is read);
    - curve losses, the `over_exp` contrasts, and five figures.
  - **Built-in checks:**
    - L_z must equal M6's protected `results/rung3/summary/numbers.json` (effects and noises, within 1e-9);
    - β must be identical across seeds and both anchored arms.
  - **Other edits:**
    - `EXPECTED_ALL["rung3"]` and `CFG_DEFAULTS_ALL` gain `rung3_target: zone` and `rung3_curves: free`;
    - new `EXPECTED_ALL` entries `rung3b` and `rung3bt`;
    - `results/rung3b` added to `guard_out`'s roots;
    - the exploratory `--mode h1` commands added to the docstring.
  - **Refactor:** M6's reading code moved into shared helpers (`consistency`, `signals`, `hue_reading`, `mechanism_check`; `mechanism_rows(ds=…)`; `load_preview_predictions(path, sha)`). The defaults are unchanged.
- **Checks** (*measured*):
  - **Refactor regression:** `--mode rung3` after the refactor reproduces the protected `results/rung3/summary/`. `numbers.json` (without meta), `tables.md` (without the "Generated" line), `cells.csv` and `effects.csv` are identical. The three figures are byte-identical to a pre-refactor run. Output went to the git-ignored `results/rung3/smoke_m6b_regress/`.
  - **`--mode rung3b --selftest`** (`rung3b` and `rung3bt` read from `rung2id`'s runs; output in `results/rung2/smoke_m5/ablation_rung3b_selftest/`): passes.
    - Every effect of L_a, A and `rung3b` − `rung2id` is exactly 0, on all three sets, every metric and group.
    - R′ = 1 and I = −L_z (within 1e-12) on both sets.
    - The L_z check gives max |Δ| 0.0.
    - The verdicts it prints (H4b "no effect", H4c "explained") are forced by the selftest's construction. They are not results.
  - **Flags against real runs:** the 30 finished LOM `cfg.json` files each match their own variant's `EXPECTED_ALL`, and none matches the other two Rung 3 variants.
  - **Output guard:** `results/rung3b/summary`, `summary_h1` and `results/overexp/summary_m6b` are allowed; the protected `results/rung3b/preview` and other folders are refused.
- **Batch at 20:32** (`runs.csv`): LOM 30/30 `ok` (3.95–6.55 min per run); varying set 29/30 `ok`. `over_exp` and the re-scoring are pending.
- **Reproduce:** branch `main`, commit `a1b7b03` plus uncommitted changes to `examples/rung2_ablation.py` (sha256 prefix `f5bf4962…`). From `examples/`:
  - `python rung2_ablation.py --mode rung3b --selftest`;
  - `python rung2_ablation.py --mode rung3 --out ../results/rung3/smoke_m6b_regress/post2/summary`.
- **Takeaway:** the M6b analysis is fixed in code before any M6b result is read, and M6's own analysis is unchanged by the refactor.
- **Next:** A3's `oracle_budget.py` (CPU) while the batch runs. When the batch finishes: `--mode rung3b` and the two exploratory `--mode h1` commands, then the readings entry.

### 2026-12-02: A3 results: the oracle error budget (P1, P2, P3 hold; P4, P5 fail)

- **Rung / type:** A3 (`A3_oracle_budget_plan.md`) · experiment (CPU, oracle diagnostic; decides nothing). Run during the M6b batch, after M6b's step-1 commit. Predictions logged before any code ("A3 predictions").
- **What was done:** `examples/oracle_budget.py` (new).
  - Five curve-model classes fitted by least squares to the LOM training views' GT (training views only).
  - Scored as pseudo-targets with the re-score's raw and bm PSNR, next to `rung2id` (the "actual" method), M6's `rung3`, E5's `rung2idlum` (seeds 0–2) and LOM's 2D enhancers.
- **Deviations from the plan:**
  1. **Exact fits.** The fits minimise the exact MSE over all full-resolution pixels, computed from per-level statistics, instead of on a 1/4-size grid. Starts: O-R2 from the identity; O-R3 and O-RGB from O-R2's solution; O-view and O-lum from two starts each, keeping the better. Adam, then an L-BFGS polish. Every class with two starts ends at the same MSE from both.
  2. **Rule 8:** LOM's `Exposure_correction/{HE, IAT, MSEC}` are computed from `over_exp/`, not `low/` (grey-level rank correlation 0.83–0.99 with `over_exp/` against 0.73–0.93 with `low/`; buu and bike, view 10). They are reported in a separate context table, so plan section 1's "its HE is the raw form of our target" is wrong.
  3. **Two checks added after the buu smoke** (the smoke showed O-lum − O-R2 = −5.85 dB): `rung3` scored through O-R3's code, and `rung2idlum` through O-lum's, must each match their own re-score. These checks can only make a prediction "not testable". The L-BFGS rounds were raised from 40 to 150 for convergence margin only.
  4. **Output** goes to `results/oracle/summary/`, not `results/oracle/`.
- **Built-in checks: all pass, every scene.**
  - `rung2id`, `rung3` and `rung2idlum`, scored through A3's class code, reproduce their own `rescore/pseudo_targets.csv` to 0.0000 dB in every view.
  - Each fitted class's MSE is at most its trained method's; O-R3 and O-RGB are at most O-R2's.
  - Convergence: the relative change over the last 10% of L-BFGS is at most 8.4e-7.
  - The GT loader copy matches `load_train_gt` exactly.
- **Results** (bm PSNR, pseudo-targets, mean over training views; *measured*; `results/oracle/summary/tables.md`):

| Scene | actual | O-R2 | O-view | O-R3 | O-RGB | O-lum | best 2D (MBLLEN, paired) | zerodce (unsup.) |
|---|---|---|---|---|---|---|---|---|
| buu | 27.57 | 30.66 | 30.87 | 31.15 | 31.68 | 24.81 | 28.85 | 26.97 |
| chair | 23.76 | 25.35 | 25.41 | 25.97 | 30.48 | 26.09 | 25.27 | 25.63 |
| sofa | 29.65 | 31.82 | 31.88 | 32.08 | 32.06 | 28.46 | 29.33 | 29.39 |
| bike | 22.83 | 24.11 | 24.12 | 24.21 | 24.30 | 24.60 | 23.80 | 23.54 |
| shrub | 17.73 | 21.03 | 21.06 | 21.06 | 21.41 | 20.77 | 19.26 | 20.36 |
| pooled | 24.31 | 26.59 | 26.67 | 26.90 | 27.98 | 24.95 | 25.30 | 25.18 |

- **Readings** (threshold 0.5 dB; decision scenes buu, chair, sofa, bike):
  - **P1 holds:** O-view − O-R2 is +0.21, +0.06, +0.06 and +0.01 (shrub +0.02). With perfect targets, per-view curves (704–1376 parameters) beat one curve plus exposure (54–75) by at most 0.21 dB.
  - **P2 holds:** O-R3 − O-R2 is +0.30 pooled (+0.37 without shrub). Per scene it ranges from +0.10 to +0.62; chair alone is above 0.5.
  - **P3 holds:** O-R2 − actual against O-R3 − O-R2 is +3.09 vs +0.49 (buu), +1.59 vs +0.62 (chair), +2.17 vs +0.27 (sofa), +1.28 vs +0.10 (bike). Pooled, the target costs +2.29 dB bm and +7.40 dB raw.
  - **P4 fails:** O-lum − O-R2 is −5.85 (buu) and −3.36 (sofa), but +0.74 (chair) and +0.49 (bike).
  - **P5 fails:** O-RGB − O-R2 is +1.02 (buu) and +5.13 (chair); sofa +0.24, bike +0.19.
- **Reported only:**
  - **Within-class target cost:** O-R3 − `rung3` is +6.68 dB pooled bm (zone targets); O-lum − `rung2idlum` is +1.22.
  - **2D enhancers** (per view, no 3D consistency): `rung2id`'s pooled 24.31 bm is below MBLLEN's 25.30 and zerodce's 25.18. Its raw PSNR (19.20) lies between theirs (21.90 and 13.54).
- **Takeaway** (*inferred*):
  - **The reduction holds at the oracle level.** One curve plus one exposure per view loses ≤ 0.21 dB against per-view curves even with perfect targets. That is a strong positive result for the research question.
  - **The remaining error is mostly the unsupervised target** (1.3–3.1 dB). Two-zone locality has little headroom (≤ 0.62 dB).
  - **P5's premise fails in chair, and partly in buu:** their low-light photos carry a white-balance-like shift against the GT. Chair's fitted blue curve lifts 15–35 levels less than red at input levels 4–64. Buu's shift is about 10 levels; sofa and bike show almost none.
  - **Luminance mode is not a better class as such.** It loses 3–6 dB in buu and sofa (colour ratios and clipping) and gains a little in chair and bike, so E5's mixed result reflects the class, not only the curve.
- **Protected:** `results/oracle/summary/` added to rule 6, `protected.FINISHED` and the `ask` list. The `CLAUDE.md` rung row and repo map are updated.
- **Reproduce:** branch `main`, commit `338f80b` plus the new `examples/oracle_budget.py` (sha256 prefix `da444d1c…`). From `examples/`: `python oracle_budget.py` (553 s, 4 threads). The smoke `python oracle_budget.py --scenes buu --out ../results/oracle/smoke_a3` writes to a git-ignored folder.
- **Next:** M6b's readings when the batch finishes. In the report, A3 becomes the "error budget" section, with one line each in the M6b and E5 write-ups, and the colour headroom goes to the other plan's E7.

### 2026-12-02: M6b results: H4c **explained** (R′ 1.10 on LOM, 1.00 on the varying set); H4b **mixed**; bike's hue "no fix"; the 4.4 check "as predicted"

- **Rung / type:** Rung 3b (M6b) · experiment (results). Readings pre-registered in "M6b step 1" (commit `8928c33`); the 4.4 predictions in "M6b step 3" (sha256 `80a23e91…af0787`, checked unchanged by the analysis).
- **Batch:** 75 runs, all `ok` and re-scored against `results/rung0/<scene>_baseline_seed0` (no error in any re-score log).
  - `rung3b` and `rung3bt` on LOM and the varying set; `rung3b` on `over_exp`.
  - The launcher finished at 22:09:45. The stay-awake helper cleared its request at 22:10:03.
  - 3.95–6.84 min per run (`over_exp` shrub up to 8.93).
- **Reproduce:** training at commit `a1b7b03` (commands in "M6b batch launched"); analysis at `9e75bc6`. From `examples/`:
  - `python rung2_ablation.py --mode rung3b` → `results/rung3b/summary/`;
  - the two `--mode h1` commands in the script's docstring → `results/rung3b/summary_h1/` and `results/overexp/summary_m6b/`.
  - **One cosmetic edit afterwards:** the m6b saturation figure's x label was clipped, so it now wraps onto two lines. The summary was re-run with it; `numbers.json` is identical apart from `meta`. Script sha256 prefix `c0147525…` (was `f5bf4962…`).
- **Built-in checks: pass.**
  - L_z equals M6's protected summary (max |Δ| 0).
  - β is identical across seeds and both anchored arms.
  - The curve losses at 10k are within 2% of the preview's (for example buu 0.00801 against 0.00814).
- **Results** (pooled bm PSNR, paired by seed, ×noise, * = real; *measured*; `results/rung3b/summary/tables.md`):

| Set | L_z = `rung3` − `rung2id` (M6) | L_a = `rung3b` − `rung3bt` | A = `rung3bt` − `rung2id` | I = L_a − L_z (four-arm noise) | R′ | `rung3b` − `rung2id` |
|---|---|---|---|---|---|---|
| LOM | −3.45 (−45.1×) * | +0.35 (+3.8×) * | −0.36 (−3.4×) * | +3.81 (+31.7×) * (0.120) | 1.10 | −0.00 (−0.1×) |
| varying | −3.64 (−31.2×) * | −0.00 (−0.0×) | −0.28 (−2.7×) * | +3.64 (+27.8×) * (0.131) | 1.00 | −0.29 (−2.6×) * |

- **Readings (pre-registered):**
  - **H4c: explained, as predicted.**
    - On both sets, I > 2× noise and R′ ≥ 0.75; the same holds without shrub (R′ 1.105 and 1.001).
    - Per scene, I is real in all 10 scene-set cells (+0.36 to +7.90 dB), with R′ between 0.91 and 1.23.
  - **H4b: mixed.**
    - Help signals: LOM pooled bm PSNR +0.35 (+3.8×); pooled LPIPS −0.0092 (−4.2×) on LOM and −0.0059 (−5.1×) on the varying set.
    - Harm 1 fires once, just past the bar: varying-set sofa, bm PSNR −0.76 (−2.1×). Sofa's pseudo-target bm PSNR also falls, deterministically, on both sets (−0.77 and −0.95).
    - L_a per scene (LOM / varying): buu +0.70* / +0.29, chair +0.81* / +0.53*, sofa +0.21 / −0.76*, bike +0.06 / −0.05.
    - Harms 2–4 do not fire: harm 3 +6.1% (limit +20%); leak 0.008; slope −1.005.
  - **Bike's hue: no fix.** L_a is −0.31° on LOM and −0.58° on the varying set; bike's LOM hue error is 35.0° against 35.3°.
  - **4.4 check: as predicted.** The saturation ratio rises in buu (+0.108*), chair (+0.057*) and sofa (+0.113*). Bike had no prediction.
- **Reported only:**
  - **`rung3b` − `rung2id`:** "hurts" by M6's signals. On LOM, bm PSNR is level, while raw PSNR (−0.80*), SSIM and LPIPS are worse; on the varying set, −0.29* bm. Chair is the exception: +1.53* (LOM), +1.00* (varying).
  - **Exploratory H1 rule, `rung3b` − `detach`:** LOM 12 of 12 checks meet (pooled +0.41, +8.6×); `over_exp` 1 of 12.
  - **`over_exp`:** `rung3b` − `rung2id` −0.81 (−10.7×); `rung3b` − `rung3` −1.38 (−13.8×). M6's +0.56 there does not survive the anchoring. There is no tied control, so this is not attributed to locality.
  - **Validation follows the pseudo-targets** in sign in 8 of 10 L_a cells. The two exceptions are within noise: LOM sofa +0.21 (0.4×) and varying bike −0.05 (−1.1×).
- **Takeaway** (*inferred*):
  - **M6's loss comes from the zone targets' brightness allocation,** not from letting the curves separate. With each zone anchored to the global mean, separation costs nothing pooled (R′ ≈ 1) and helps a little on LOM.
  - **Anchoring shifts the average target,** and that shift (A) costs about what locality then recovers. So Rung 3b ends level with `rung2id` on LOM and below it on the varying set.
  - **No default changes** (plan 4.6). `rung2id` stays the report's model.
- **Next:** `M6b_results.md`; protect `results/rung3b/summary/`, `summary_h1/` and `results/overexp/summary_m6b/` (rule 6, `protected.FINISHED`, the `ask` list); update `CLAUDE.md` (H4b and H4c, the rung row, the repo map).

### 2026-12-02: M6b outputs protected (rule 6); `M6b_results.md` written; `CLAUDE.md` updated

- **Rung / type:** Rung 3b (M6b) · setup (documentation and protection). No run or number changed.
- **What was done:**
  - **`Implementation_guides/M6b_results.md` (new):** verdicts, the 2×2 per scene, H4b in detail, the target shift A, curves and contrast, hue and 4.4, exposure and consistency, `detach` and `over_exp`, A3 context, limits, and the report wording. Every number comes from `results/rung3b/summary/`, `summary_h1/`, `results/overexp/summary_m6b/` or A3's `results/oracle/summary/`.
  - **Protected:** `results/rung3b/summary/`, `results/rung3b/summary_h1/`, `results/overexp/summary_m6b/` and `M6b_results.md`, added to `protected.FINISHED` (outputs only), the `ask` list in `.claude/settings.json` and `CLAUDE.md` rule 6. A re-run of `--mode rung3b` now refuses (exit 1).
  - **`CLAUDE.md`:** the H4b and H4c results under the goal, the Rung 3 row ("M6b done"), the repo map (`rung2_ablation.py --mode rung3b`; `results/rung3b/`, `oracle/summary/`), and the docs index (`M6b_results.md`, `M6b_rung3b_plan.md`, `A3_oracle_budget_plan.md`).
  - **`M6b_rung3b_plan.md`:** status "done 2026-12-02".
- **Reported in `M6b_results.md`, from existing outputs** (*measured*):
  - `rung3b`'s pseudo-targets sit 2.92 dB below A3's O-R3 (pooled bm; 26.90 − 23.98), against 6.68 dB for M6's `rung3`.
  - `rung2id` − `detach` on the varying set is +2.68 dB (pooled means 23.71 − 21.03), against +2.40 for `rung3b`.
- **Next:** send Wei the M6b and A3 headlines (on request); the GPU is free for the other plan (E7, E8, V1) before the freeze on Mon 7 Dec; then M7 (final tables and figures).

### 2026-12-03: E7/E8/V1 step 0: plan checked against the code; four fixes, tighter E8 readings, E9 added

- **Rung / type:** pre-freeze extras (E7, E8, E9, V1) · decision (step 0 of `E7_E8_V1_plan.md`). No code and no runs. Read-only scripts were piped to the env's Python; nothing was saved, no GPU job ran, and no normal-light image was read.
- **Why:** the plan (drafted 1 Dec in Claude Desktop) asks for step 0 before Bart settles D3–D7. Bart asked Claude Code to check it against the code and gave it the final say on changes.
- **What was done:**
  - Read every code path the plan names: the trainer, the runner, the re-score, diagnostics, `rung2.py`, `rung2_ablation.py`, the parser, `rendering_double.py` and `build_vexp.py`.
  - Checked the plan's numbers against the existing result files.
  - Revised `Implementation_guides/E7_E8_V1_plan.md` (status "step 0 done"; its section 1.5 lists every change).
- **Reproduce:** branch `main`, commit `1c95b00`; `examples/` clean; the plan file untracked.
- **Confirmed** (*measured*):
  - **A1's gaps as the plan quotes them for C1** (`results/rung2/replay_long/gap_by_step.csv`): 10k 0.004–0.007, 25k 0.0004–0.0019, 50k 0.0004–0.0017; the end of a 10k run 0.031–0.051. A1's `gap` is the same quantity as the trainer's `curve_global`.
  - Δ10 = +0.540 dB (+6.2×, noise 0.087), `summary_headstart_seeds012/`.
  - **The plan's per-step times.** 50k estimates per four-scene seed block: `rung2id` 79 min, `rung2` 81, `detach` about 150.
  - **Trainer:** only the means and the curves have learning-rate schedules, and both decay over `max_steps`.
  - **Runner:** runs that are not 10k get `--eval_steps`/`--save_steps <max>` and `--diag_steps 1 <max/2> <max>`. `final_ckpt` uses `max_steps − 1`.
  - The paths for the E8 copy resolve.
  - torch 1.13.1's `_BaseDataLoaderIter.__init__` draws from the global RNG, so evals do shift the view order.
  - **V1 and the machine:** all V1 inputs exist (5 scenes × 7 models, seed 0). The viewer switch is `--no-disable-viewer`. The GPU is idle and 3.5 TB is free.
- **Discrepancies (rule 8; fixed in the plan):**
  1. **V1a's PSNR check would fail.** It compared each PNG with `val_step9999.json` within 0.05 dB. The PNGs' 8-bit truncation moves PSNR by +0.04 to +0.22 dB: 19 of 20 runs exceed 0.05 (`rescore/val_metrics.csv`, `psnr` against `psnr_png`, seed 0, 5 scenes × 4 models). The check now compares with `psnr_png`.
  2. **The fly-through zigzags.** The parser orders the cameras train-then-test, and `transforms_train.json` is in string order. Steps along `camtoworlds[10:60]` reach 1.6–5.9 scene units, and 2.6–6.4 in file-name order. Azimuth order gives 0.74–1.91 (0.36–0.63 of the scene scale), so it becomes V1c's path P1.
  3. **The captures span only 37–59° of azimuth.** P2 becomes an arc 15° beyond the captured range on each side, not a full orbit.
  4. **The schedule assumed Rung 3b was still running.**
- **Changed design and readings (for Bart's step 1):**
  - **E8:**
    - C0: each 50k run's step-1 curves must equal its 10k partner's; the partners' snapshots exist;
    - checkpoints at 10k and 25k, for R1b (exploratory);
    - R1 reads "inconclusive" when |Δ50| ≤ 2× noise but ≥ 0.27 dB;
    - C1's limit is stated: only its 10k point discriminates.
  - **V1c** becomes a standalone `render_3d.py`, with no trainer change.
  - **E7** gets a CPU preview of its exact pseudo-targets (F, s and γ do not depend on the colour mode), with a gate.
- **Decisions (Bart, 2026-12-03):**
  - **E9 added:** an H2 dose-response on a ±2-stop set (`build_vexp.py --u_max 2.0` with the same seed, so every u_k doubles). Three arms (`detach`, `rung2`, `rung2id`), 45 runs, about 4.3 h (*inferred* from `results/vexp/runs.csv`).
  - **E8's shrub tier added** as tier 3.
  - D1 and D2 stand; D3–D7 are open.
  - **E9's basis** (*measured* on the ±1 manifest `results/vexp/dataset/gains.json`): at ±2, only 3 bike views would exceed level 255, and the darkest views fall to about 2–5 levels mean.
- **Takeaway:** the plan's science and its code claims hold. The fixes are in V1's check and paths and in E8's readings. *Inferred:* E9 is the extra most likely to add a positive result. E7 most likely reads "mixed": A3 found the luminance class loses 5.85 dB in buu and 3.36 dB in sofa even with perfect curves.
- **Next:**
  - Bart decides D3–D7 and confirms the readings (plan 3.4, 4.4 and 5.4).
  - Then the step-1 entry, `CLAUDE.md`, and Bart's commit of the plan.
  - Then E8's code, copy and smoke, and tiers 1–2 overnight.

### 2026-12-03: E7/E8/E9/V1 step 1: decisions taken and readings pre-registered, before any code or run

- **Rung / type:** pre-freeze extras · decision. Bart took D3–D7 as recommended and confirmed the readings of `E7_E8_V1_plan.md` (sections 2, 3.4, 4.4 and 5.4) as written. D1, D2, D8 and the shrub tier are in earlier entries ("E7/E8/V1 step 0"). No code, build or run exists.
- **Decisions:**
  - **D3:** `--max_steps 50000` only.
  - **D4:** 3 arms × 4 decision scenes; shrub as tier 3.
  - **D5:** E8 runs from a frozen copy, `examples_e8/`.
  - **D6:** V1 uses seed 0 and the first test view. P1 orders the cameras by azimuth; P2 is an arc 15° beyond the captured range.
  - **D7:** no overexposure arm for E7.
- **E8 readings** (plan 3.4; paired by seed, seeds 0–2; real above 2× noise; pooled = four decision scenes):
  - **C0:** each 50k run's step-1 curves equal its 10k partner's: max |Δ| 0 for `rung2id` and `rung2`, at most 1e-4 for `detach`.
  - **C1** (seed 0): the F gap at 10k, 25k and 50k is within 0.005 of A1's replay. Only the 10k point discriminates. If C0 or C1 fails, stop.
  - **R1 (primary):** Δ50 = `rung2id` − `rung2`, pooled bm PSNR, against Δ10 = +0.540 dB.
    - closes: |Δ50| ≤ 2× noise and < 0.27 dB;
    - inconclusive: |Δ50| ≤ 2× noise but ≥ 0.27 dB;
    - shrinks: Δ50 > 2× noise and < 0.27 dB;
    - persists: Δ50 > 2× noise and ≥ 0.27 dB;
    - reverses: Δ50 < −2× noise.
    - **Predicted: closes.**
  - **R1b** (exploratory): Δ at the 10k checkpoint inside the 50k runs, next to Δ10. Predicted smaller than Δ10.
  - **R2** (exploratory): the H1 rule at 50k for `rung2` and `rung2id` against `detach`, as "x of 12".
  - **R3:** 50k − 10k per arm, reported only.
- **E9 readings** (plan 5.4; pooled = five scenes, checked without shrub):
  - **Primary:** I = (`rung2` − `detach`)@±2 − (`rung2` − `detach`)@±1, pooled bm PSNR, with the four-arm noise. grows: I > 2× noise; shrinks: I < −2× noise; no change otherwise. **Predicted: grows.**
  - **Power, stated in advance** (*inferred*): "grows" needs I of about 1–1.5 dB.
  - **Replication:** H2's rule at ±2 (shared column).
  - **Reported:** the mechanism (s_k tracking, leak, dark fit), `rung2id`, and the three-point curve LOM / ±1 / ±2.
- **E7 readings** (plan 4.4; `rung2idmix` − `rung2id` on LOM and the varying set):
  - **Verdict:** H4's form (help: pooled bm PSNR higher or pooled LPIPS lower; harm signals 1 and 2) → improves / mixed / hurts / no effect.
  - **Also read:** bike's hue (fixes / fixes at a cost / no fix), and the mechanism check (LOM saturation ratio strictly between `rung2id`'s and `rung2idlum`'s in each decision scene).
  - **The preview's predictions** are logged with their sha256 before the batch. Gate: if they predict harm in every decision scene on both sets, ask Bart.
  - The report changes colour variant only on "improves".
- **V1:** decides nothing. Its fixed choices are plan section 2.
- **Reproduce:** branch `main`, commit `1c95b00`; `examples/` clean. The readings are `Luminance-GS/Implementation_guides/E7_E8_V1_plan.md` (uncommitted; status "step 1 done"). `CLAUDE.md` is updated (goal, Rung 2 row, repo map, docs index).
- **Next:**
  - Bart commits the plan with this entry and step 0's.
  - Then step 2: E8's runner change (`--extra_eval_steps`, the STOP file), the copy, and the 600-step smoke from it.
  - Then Bart's OK to launch tiers 1–2 (about 15.5 h, *inferred*; stay-awake helper).

### 2026-12-03: E8 step 2: runner change, the frozen copy `examples_e8/`, and the smoke from it (C0 exact)

- **Rung / type:** pre-freeze extras (E8) · code + test. `E7_E8_V1_plan.md` 3.3, tests 1 and 4. Plan and readings committed at `a03d68a`.
- **What was done:**
  - **`run_rung0.py`:**
    - `--extra_eval_steps` (default none) adds steps to `--eval_steps`, `--save_steps` and `--diag_steps` of runs that are not 10k. It is refused for 10k runs and for steps outside (0, max).
    - The runner exits before its next run while `<root>/STOP` exists.
  - **`.gitignore`:** `Luminance-GS/examples_*/`.
  - **The copy:** `Luminance-GS/examples_e8/` was made from `examples/` (git-ignored).
    - 30 `.py` files, identical to `examples/` (sha256); the list is in `examples_e8/SHA256SUMS_e8.txt`.
    - Key hashes: `run_rung0.py` `26a8882d…`, `simple_trainer_ours.py` `834e0e0e…`, `rescore_runs.py` `6fe42aea…`, `diagnostics.py` `c5932f9a…`, `rung2.py` `a91a269e…`.
- **Reproduce:** branch `main`, commit `a03d68a` plus the uncommitted `run_rung0.py` and `.gitignore`. From `examples_e8/`:
  - `python run_rung0.py --root ../results/long50k/smoke_e8 --variants rung2id detach --scenes buu --seeds 0 --max_steps 600 --extra_eval_steps 200 400`;
  - then `python rescore_runs.py --root ../results/long50k/smoke_e8 --ref_root ../results/rung0`.
- **Results** (*measured*; `results/long50k/smoke_e8/`, git-ignored):
  - **Dry runs:**
    - the 10k command and the non-10k command without extras are unchanged;
    - tier 1 lists 24 runs and tier 2 lists 12, each with `--eval_steps 50000 10000 25000 --save_steps 50000 10000 25000 --diag_steps 1 25000 50000 10000 25000`.
  - **Smoke** (both arms):
    - evals, checkpoints, videos and curve snapshots at 200, 400 and 600, plus snapshots at 1 and 300;
    - the re-score scores `ckpt_599.pt` and equals the training eval (|Δ psnr| 6.4e-7);
    - 0.8 and 1.0 min per run.
  - **STOP file:** created during the first run, it stopped the runner before `buu_detach_seed0`; deleting it and rerunning the same command ran it.
  - **C0 on the smoke:** the step-1 curves equal the 10k partners' exactly.
    - `rung2id` against `results/rung2/buu_rung2id_seed0`: max |Δ| 0 on F, the 22 composed curves and s.
    - `detach` against `results/rung0/buu_detach_seed0`: max |Δ| 0 on F and `curve_adj`. So the official path is unchanged at step 1 since Rung 0, stricter than the 1e-4 allowed.
  - **GPU memory:** peak allocated in the 10k runs (`train_step9999.json`) is at most 1.91 GB (shrub `detach`; decision scenes 0.21–0.78 GB), on a 12 GB card with about 2 GB in use at idle.
- **Deferred to step 3:** test 1's `render_3d.py --score` check on `ckpt_599.pt` (the script does not exist yet; the smoke's checkpoints are kept for it).
- **Takeaway:** E8's runner, its copy and C0 work as planned; tiers 1–2 are ready to launch.
- **Next:**
  - Bart commits `run_rung0.py` and `.gitignore`, so the copy matches a commit.
  - Then Bart launches tiers 1–2 with `/run-batch` from `examples_e8/` (about 15.5 h, *inferred*), with the stay-awake helper and a re-score between the tiers.
  - Step 3 (CPU) starts while they run.

### 2026-12-03: E8 tiers 1–2 launched (50k steps, from `examples_e8/`); C0 passes on the first run

- **Rung / type:** Rung 2 (pre-freeze extra E8) · experiment (batch). Started by Claude at 14:05 on Bart's explicit request ("Please start the batch for me"), after the run-batch pre-flight.
- **Readings:** pre-registered in "E7/E8/E9/V1 step 1" (2026-12-03); plan `E7_E8_V1_plan.md` section 3.4.
- **Pre-flight:**
  - HEAD `1b79f95`, clean apart from `.vscode/`. Bart committed step 2 (`da9ae28`, `45c935c`, `1b79f95`), so the copy now matches a commit.
  - All 30 `.py` files in `examples_e8/` match `SHA256SUMS_e8.txt` and `examples/` at HEAD.
  - Data: buu, chair, sofa and bike complete in `data/LOM_full/`. GPU: no training process. Disk: 3.8 TB free. No `STOP` file.
  - Dry runs from the copy: 24 runs in tier 1 and 12 in tier 2, none already done, with the flags of the step-2 smoke.
- **Launch:**
  - A detached PowerShell launcher (PID 44864; scratchpad `e8_batch.ps1`) runs tier 1, then a re-score, then tier 2 (skipped if `results/long50k/STOP` exists), then a re-score.
  - Console: `results/long50k/batch_console_e8.log`.
  - Stay-awake: the helper (scratchpad `stay_awake.ps1`, PID 48620; `SetThreadExecutionState` ES_CONTINUOUS | ES_SYSTEM_REQUIRED, renewed every minute, cleared when the launcher exits). No power setting was changed. Log: `results/long50k/batch_console_e8_stayawake.log`.
- **Reproduce:** branch `main`, commit `1b79f95`. From `examples_e8/`:
  - `python run_rung0.py --root ../results/long50k --variants rung2id rung2 --scenes buu chair sofa bike --seeds 0 1 2 --max_steps 50000 --extra_eval_steps 10000 25000`;
  - `python rescore_runs.py --root ../results/long50k --ref_root ../results/rung0`;
  - the same runner command with `--variants detach`, then the same re-score.
- **Results:**
  - **C0 on the first run** (*measured*): `results/long50k/buu_rung2id_seed0/diagnostics/curves_step00001.npz` equals `results/rung2/buu_rung2id_seed0`'s exactly. Every numeric field has max |Δ| 0 (F knots and heights, `curve_global`, the 22 composed curves, s, s_init); the view names are equal; `alpha` and `beta` are NaN in both (unused by Rung 2).
  - **Speed:** at 80 s the first run was at step 4069 (46.6 it/s; `results/long50k/logs/buu_rung2id_seed0.log`).
  - Everything else is pending.
- **Takeaway:** E8 runs as specified. The 50k runs begin from exactly the state of their 10k partners.
- **Next:**
  - The batch should finish around 05:30–06:00 Fri 4 Dec: about 15.5 h of training (*inferred*, plan section 1.4) plus two re-scores.
  - Check the first run's minutes against the estimate (within 1.3×).
  - Step 3 (CPU, in `examples/`, which the batch does not import) runs meanwhile.
  - After the batch: C0 on every run, C1, R1 and R1b, logged.

### 2026-12-03: E7/E8/E9/V1 step 3, part 1: E9's ±2 set built; `render_3d.py --score`; `--mode long50k`; E7's code, tests, smokes and preview (predictions logged here, before the E7 batch)

- **Rung / type:** Rung 2 (pre-freeze extras) · code, setup and E7's pre-registered preview predictions. Done during E8 tiers 1–2, in `examples/` (E8 runs from `examples_e8/`).
- **E8 test 3 (timing):** the first run, `buu_rung2id_seed0`, took 18.68 min (`results/long50k/runs.csv`) against the 19-min estimate. Within 1.3×, so the end time stands.
- **E9's ±2-stop set** (plan 5.3, test 1):
  - **Dry run:** 160 views. u_k(±2) = 2·u_k(±1) exactly for every view (max |Δ| 0, from `draw_gains` and M1's `gains.json`).
  - **Build:** `build_vexp.py --u_max 2.0 --dst ../data/LOM_vexp2 --manifest_dir ../results/vexp2/dataset --verify`. All five scenes built, then verify failed on chair: brightness ratio 0.101 stops from 2^u, against the hard-coded 0.1.
  - **Cause** (*measured*): the JPEG round trip, not 8-bit rounding. The rounding-only error is at most 0.03 stops in the views checked. The JPEG step moves a view's mean by −0.28 to +0.15 levels on the ±2 set (−0.24 to +0.18 on M1's ±1 set). The darkest views (32 below 5 levels mean; chair's at 3.2–3.7) turn that into about 0.1 stops.
  - **Fix:** `build_vexp.py` gains `--ratio_tol` (default 0.1, M1's value). The ±2 set was re-verified with `--verify_only --ratio_tol 0.15`, which passed:
    - loader OK and validation images identical;
    - ratios within 0.015–0.101 stops;
    - the s_k initialisation tracks u with slope −0.98 to −1.04 (r −0.987 to −0.998).
  - **Effect on the readings:** E9's s_k recovery (5.4) compares against the nominal u_k. The darkest views carry up to about 0.1 stops of JPEG offset; stated in E9's results.
  - **M1's manifest:** `results/vexp/dataset/` is byte-identical before and after (9 files, sha256).
- **`render_3d.py`** (new; plan 2.3; standalone, does not import the trainer):
  - `--score` / `--score_root` write `<root>/ckpt_scores/<run>/val_step<k>.{json,csv}`, next to the run, never inside it (guarded; protected folders refused).
  - **Test 1 (PNG):** `val_0000_enh.png` reproduced with max |Δ| 0 levels on `rung2/buu_rung2id_seed0`, `rung0/bike_detach_seed0`, `rung0/chair_baseline_seed0` and the E8 smoke.
  - **Test 2 (re-score):** `--score` on each run's last checkpoint equals `rescore/val_summary.json` with |Δ psnr| = |Δ bm| = 0. Checked on the E8 smoke's `ckpt_599` (deferred from step 2), `rung2id` 10k and `detach` 10k.
  - **Intermediate checkpoints** (smoke 199 and 399): equal the training eval to 1e-6 in psnr, ssim and lpips.
  - P1/P2 videos and the scatter: not written yet.
- **`rung2_ablation.py --mode long50k`** → `results/long50k/summary/`:
  - Arms read at their own `max_steps`; the root is added to `guard_out`; `--scenes` defaults to the four decision scenes.
  - Readings: C0, C1, R1 (five outcomes), R1b (from `ckpt_scores`), R2, R3 (learning curve, F at b = 1–64).
  - Built-in check: the 10k partners must reproduce Δ10 = +0.540 (got +0.5402) and the 10k H1 counts (11 and 12 of 12, reproduced).
  - **Selftest passes:** all 210 finite 50k − 10k effects are exactly 0, R1 = Δ10 exactly, and C0 passes.
  - C1 *fails* on the 10k data (gaps 0.031–0.051 against A1's 0.004–0.007), as it should: it catches a 10k schedule.
- **E7 code** (plan 4.2–4.3): `rung2.py` (`"mix"` in `COLORS`, `MIX = 0.5`, `_map`, `clipped_share` = either half clips), `simple_trainer_ours.py` (`"mix"` in `rung2_color`; `projected` per channel for mix), `run_rung0.py` (variant `rung2idmix`, `NOT_IN_RUNG0`), `rung2_ablation.py` (`EXPECTED_ALL["rung2idmix"]`, `--mode mix` → `results/rung2/summary_e7/`).
  - **Test 1 (unit tests):** `test_rung2.py` 18/18; new: test 17 (mix = ½(rgb + lum), max |Δ| 0) and test 18 (gradients, d/ds_k = half sum). `test_rung3.py` 16/16.
  - **Test 2 (regression):** a 300-step `rung2id` smoke on the varying set (`results/vexp/smoke_e7/`) equals M6b's (`results/vexp/smoke_m6b/`) exactly, max |Δ| 0 over 22 curve keys at steps 1, 150 and 300 and over `rung2_state.json`.
  - **Test 3 (smokes):** `rung2idmix` on LOM and the varying set (buu, seed 0). F, s and γ are bit-identical to the `rung2id` smoke beside each. Each re-score equals its training eval.
  - **Test 4 (`--mode mix --selftest`):** all 182 effects exactly 0; F/s check 0.
- **E7 preview (test 5):** `e7_preview.py` → `results/rung2/preview_e7/`, now protected (`protected.FINISHED`, rule 6, the `ask` list).
  - **Built-in check passes:** the rgb arm reproduces `rung2id`'s re-scored pseudo bm PSNR and the luminance arm reproduces `rung2idlum`'s, within 7.6e-6 dB in all 30 runs.
  - **`numbers.json` sha256 `5e8777c96af81f19979d5b9368a451e6599fa5012a8ac4be825477c2af41ecc4`**; `--mode mix` refuses any other.
  - **Gate:** does not fire.
  - **Predictions** (pseudo-target, mean over views, then seeds; decide nothing):

    | set / scene | mix − rgb, pseudo bm (dB) | sign | sat ratio rgb / mix / lum | mix between |
    |---|---|---|---|---|
    | LOM buu | −0.041 | − | 0.873 / 1.084 / 1.271 | yes |
    | LOM chair | +0.812 | + | 0.465 / 0.626 / 0.770 | yes |
    | LOM sofa | +0.236 | + | 0.861 / 1.110 / 1.339 | yes |
    | LOM bike | +0.685 | + | 0.626 / 0.842 / 1.036 | yes |
    | varying buu | −0.610 | − | 0.920 / 1.122 / 1.301 | yes |
    | varying chair | +0.626 | + | 0.499 / 0.656 / 0.797 | yes |
    | varying sofa | −0.561 | − | 0.940 / 1.179 / 1.398 | yes |
    | varying bike | +0.593 | + | 0.664 / 0.870 / 1.056 | yes |

- **Reproduce:** branch `main`, commit `1b79f95` plus the uncommitted changes listed above. From `examples/`:
  - `python test_rung2.py`; `python test_rung3.py`; `python e7_preview.py`;
  - `python rung2_ablation.py --mode long50k --selftest`; `python rung2_ablation.py --mode mix --selftest`;
  - `python render_3d.py --check_png <runs>`; `python render_3d.py --score <run> --steps 199 599`.
- **Takeaway:**
  - E7 is ready to launch (all five tests pass; the gate does not fire). *Inferred* from the preview: E7 most likely reads "mixed", with gains in chair and bike and losses in buu and varying sofa.
  - E9's dataset is ready; its smoke follows.
  - E8's analysis is ready, pending the runs and the `--score` pass.
- **Next:** V1a (`final_figures.py`) and `render_3d.py`'s P1/P2 videos; E9's smoke (300 steps; GPU overlap allowed). Then Bart's OK for the E7 batch (about 2.1 h, *inferred*) after E8, or E7 first on Friday.

### 2026-12-03: E7/E8/E9/V1 step 3, part 2: E9's smoke and dry run; V1a figures; V1c code tested

- **Rung / type:** Rung 2 (pre-freeze extras) · code and setup, during E8 tiers 1–2. Nothing decided.
- **E9** (plan 5.3, tests 2 and 3):
  - **Smoke:** `rung2id`, 300 steps on `LOM_vexp2` buu, seed 0 (`results/vexp2/smoke_e9/`).
    - It ran and was re-scored.
    - Its measured s_init tracks the ±2 gains: slope −1.02 on u, r −0.987 (`exposure_init.json` against `results/vexp2/dataset/gains.json`).
  - **Dry run:** `run_rung0.py --data_root ../data/LOM_vexp2 --root ../results/vexp2 --variants detach rung2 rung2id --seeds 0 1 2` lists 45 runs, none done.
  - Test 4 (`--mode dose --selftest`) is written during E9's run, as planned.
- **V1a:** `final_figures.py` → `results/final_figures/v1a/`.
  - **PNG check passes** on 147 panels: 5 scenes × 21 test views × 7 models. Max |PSNR(PNG vs loaded GT) − `psnr_png`| = 1.5e-6 dB against a 0.01 dB tolerance (`png_check.csv`).
  - **Output:** 26 figures. Five main figures (input | official | detach | rung2 | rung2id | GT, as rendered and brightness-matched, labelled with the re-score's psnr and psnr_gtmean). Twenty-one appendix figures, one per test view, with `rung2idlum`, `rung3` and `rung3b` added.
  - Re-run after E7 so `rung2idmix` joins the appendix.
- **V1c:** `render_3d.py --v1c`.
  - P1, P2, the three panels, 2×2 comparison videos and keyframe PNGs, as plan 2.3 specifies.
  - **Rule added (the plan said only "per scene"):** the dark-display gain and the depth range come from `rung2id`'s P1, so every model of a scene shares them.
  - **Test on buu `rung2id`:**
    - P1 has 288 frames through 25 cameras. The azimuth span is 44°, matching step 0. The largest keyframe step is 1.40 units, 0.22 of the median camera radius.
    - P2 runs from −36° to +38° and stays coherent near the captured arc. Beyond it, holes and floaters appear, as intended and labelled.
    - The dark-display gain is ×6.28. About 25 s for both paths.
  - The full V1c set runs after E7 (about 15 min of GPU, *inferred*). The Gaussian-centre scatter (CPU) is not written yet.
- **Docs:**
  - CLAUDE.md: repo map (`render_3d.py`, `final_figures.py`, `e7_preview.py`, the two new modes, `--ratio_tol`) and the `--rung2_color mix` flag.
  - `docs/curve_estimation.md`: the mix mode.
- **E8 progress:** run 1 ok (18.68 min); run 2 on schedule at 14:36.
- **Reproduce:** commit `1b79f95` plus the uncommitted changes. From `examples/`:
  - `python final_figures.py`;
  - `python render_3d.py --v1c buu --models rung2id --out ../results/final_figures/smoke_v1c` (deleted after viewing);
  - the E9 commands above.
- **Next:**
  - After E8: `render_3d.py --score_root ../results/long50k --steps 9999 24999`, then `rung2_ablation.py --mode long50k`. C0 on every run, C1, R1 and R1b, logged.
  - The E7 batch (Bart's OK).
  - V1c (`--v1c buu chair sofa bike shrub`).
  - E9 and E8 tier 3 overnight (Bart's OK).

### 2026-12-04: E8 tiers 1–2 results (50k steps): C0 and C1 pass; R1 "closes" as predicted; one `detach` run diverged (NaN)

- **Rung / type:** Rung 2 (pre-freeze extras, E8) · experiment. Readings as pre-registered 2026-12-03 ("E7/E8/E9/V1 step 1"; plan 3.4). No default or verdict changes.
- **Runs** (`results/long50k/runs.csv`): all 36 ok, no retries; tier 1 ended 21:06 on 3 Dec, tier 2 at 03:33 on 4 Dec, re-score done 03:34 (about 13.5 h against the 15.5 h estimate). Minutes per run: `rung2id`/`rung2` 15.4–21.1, `detach` 29.2–36.2. The stay-awake helper held throughout.
- **Analysis:** `render_3d.py --score_root ../results/long50k --steps 9999 24999` (72 checkpoints), then `rung2_ablation.py --mode long50k` → `results/long50k/summary/` (`tables.md`, `numbers.json`). All numbers below are *measured*; pooled = the four decision scenes, seeds 0–2.
- **C0: pass,** 36 of 36: every step-1 snapshot equals its 10k partner's, max |Δ| 0 on every key (`detach` included).
- **C1: pass.** Seed-0 F gap at 10k: buu 0.0045, chair 0.0045, sofa 0.0052, bike 0.0073, against A1's 0.0043, 0.0044, 0.0053, 0.0071 (|d| ≤ 0.0002). Seeds 1–2 and 25k/50k match to ≤ 0.0004.
- **R1 (primary): closes** (predicted: closes). Δ50 = `rung2id` − `rung2` = −0.064 dB (−0.7×) pooled bm PSNR, against Δ10 = +0.540 (+6.2×). By scene: buu +0.01, chair +0.02, sofa −0.30 (−1.6×), bike +0.02.
- **R1b: −0.189 dB (−1.3×)** at step 10k inside the 50k runs. Smaller than Δ10, as predicted; its sign is opposite to Δ10, but not beyond 2× noise.
- **Divergence (measured; not foreseen by the pre-registration):** `buu_detach_seed0` hit NaN at about step 30,162. In `loss_log.csv` the last finite row is 30,100.
  - From 30,200 on, the enhanced-branch, histogram and curve losses are NaN. The low branch stays finite but jumps from 0.005 to 0.28.
  - At 50k the pseudo-targets are NaN, the enhanced render is black (mean 0.0001 of 255), and PSNR is 5.57 with SSIM 0.002. The low render still fits its input at about 20.5 dB. At 25k the run was fine (bm 26.39).
  - So the official curve networks' branch broke, not the geometry (*inferred*).
  - None of the other 35 logs contains a NaN, so all 24 Rung 2 runs are clean.
- **R2 (exploratory), as computed:** `rung2` − `detach` at 50k meets 11/12 (10k: 11/12); `rung2id` − `detach` meets 11/12 (10k: 12/12). Bike bm PSNR fails in both: −0.09 dB (−9.1×) and −0.07 dB (−4.3×).
  - buu's "meets" is vacuous: the diverged seed inflates `detach`'s buu sd to 11.9 dB. The pooled rows against `detach` at 50k are not interpretable for the same reason.
- **R3 (reported), pooled bm PSNR, 10k run → 50k run:**
  - `rung2`: +0.44 dB (+5.9×), 24.48 → 24.93. `rung2id`: −0.16 (−1.6×), 25.02 → 24.86.
  - Inside the 50k runs (10k / 25k / 50k): `rung2id` 24.43 / 24.73 / 24.86; `rung2` 24.62 / 24.85 / 24.93.
  - At 50k the two arms' F agree to ≤ 0.5/255 at bins 1–64 (for example b = 1, buu: 50.75 against 51.19). `rung2id`'s pseudo bm drops 0.58 dB as its F moves to the cdf curve.
  - SSIM is lower at 50k in every arm (pooled −0.0206 for `rung2id`, −0.0088 for `rung2`), while LPIPS improves.
- **Takeaway (*inferred*):** the identity init's 10k gain is a budget effect. With 50k steps both inits reach the same F and the same quality, consistent with A1 ("early stopping of F"). R1b and the in-run curve suggest the 10k run's advantage also needs the schedule to anneal at 10k. H1, H1b and every default stand.
- **Reproduce:** commit `0182f97`. Runs from the frozen copy `examples_e8/` (tier-1 commands in the 2026-12-03 launch entry); analysis from `examples/` with the two commands above.
- **Next:** Bart decides how R2 reports the diverged run (open: the pre-registration did not cover a diverged run). E7 batch (Bart's OK); V1c; E9 and E8 tier 3 (shrub, 3 more `detach` runs) overnight.

### 2026-12-04: E8 R2-PH (post hoc: R2 with the diverged run left out); E7 batch launched

- **Rung / type:** Rung 2 (pre-freeze extras) · decision, analysis and experiment launch.
- **Decision (Bart, 2026-12-04):** R2 reports the pre-registered numbers as computed, says that buu's "meets" is vacuous, and adds a sensitivity labelled post hoc, R2-PH. The diverged run is not re-run: a replacement would be a selected sample, and `detach` is not bit-deterministic.
- **R2-PH rule** (fixed before computing; it does not look at validation numbers): a run counts as diverged if `diagnostics/loss_log.csv` has a non-finite total at any logged step. Diverged runs are left out; `effect()` drops their seed pairs, and their seed leaves the pooled comparison.
- **Code:** `rung2_ablation.py` adds `first_nonfinite_step` and `r2_posthoc`, and `value()` returns NaN for a run flagged `posthoc_excluded` (set only on copies inside `r2_posthoc`). Every pre-registered number is unchanged. `--mode long50k --selftest` (`results/rung2/smoke_m5/ablation_long50k_selftest/`): R2-PH equals R2 on all 144 compared fields (max |d| 0), and all 210 R3 effects are 0.
- **Results** (`results/long50k/summary/`, re-run 13:46; *measured*):
  - **Diverged:** `detach`@50k 1 of 12 (buu seed 0, first non-finite logged step 30,200). `rung2`@50k and `rung2id`@50k 0 of 12 each. All three 10k partner arms 0 of 12.
  - **Checks met:** `rung2` − `detach` at 50k 11 of 12, `rung2id` − `detach` 11 of 12. Bike's bm PSNR fails in both, as in R2.

  | R2-PH at 50k | bm PSNR | raw PSNR | SSIM | LPIPS | n |
  |---|---|---|---|---|---|
  | buu, `rung2` − `detach` | +0.51 (+2.3×) * | +0.48 (+3.6×) * | +0.0024 (+1.5×) | −0.0361 (−9.1×) * | 2 |
  | buu, `rung2id` − `detach` | +0.54 (+2.4×) * | +0.45 (+2.6×) * | +0.0027 (+1.4×) | −0.0334 (−20.7×) * | 2 |
  | pooled, `rung2` − `detach` | +0.29 (+1.6×) | +0.95 (+7.0×) * | +0.0084 (+3.4×) * | −0.0205 (−8.0×) * | 2 |
  | pooled, `rung2id` − `detach` | +0.20 (+0.9×) | +0.93 (+7.8×) * | +0.0128 (+5.3×) * | −0.0178 (−18.1×) * | 2 |

- **Takeaway:** with the diverged run left out, Rung 2 is level with `detach` on pooled bm PSNR at 50k and better on raw PSNR, SSIM and LPIPS beyond 2×. buu turns positive on 2 seeds. Two-seed noise is itself uncertain, so these are reported, not read as verdicts (*inferred*). The divergence is a finding in itself: 1 of 12 official-network runs against 0 of 24 Rung 2 runs at 50k, too few runs for a rate.
- **Repo:** `.gitignore` line 28 (`Luminance-GS/results/long50k/`) keeps E8's summary, `runs.csv` and per-run tables out of git. The generic results rules (lines 15–25, and `*.pt`) already exclude the checkpoints, renders and videos. Without line 28, about 6 MB in 857 CSV/JSON files would be committed. Bart's call.
- **E7 launched 13:44** (plan 4.5): `run_rung0.py --root ../results/rung2 --variants rung2idmix --seeds 0 1 2`, then the same with `--data_root ../data/LOM_vexp --root ../results/vexp`, then both re-scores (`--ref_root ../results/rung0`). The launcher logs to `results/rung2/batch_console_e7.log`, with the stay-awake helper watching it.
  - Pre-flight: commit `205235c`, clean `examples/` at launch; GPU idle; 3.8 TB free; dry runs list 15 + 15 runs; smokes in `smoke_e7/`.
  - Estimate: about 2.2 h (median 3.9–4.4 min per run for `rung2id` and `rung2idlum`), finishing about 16:00.
- **Reproduce:** commit `205235c` plus the uncommitted `rung2_ablation.py` change; `python rung2_ablation.py --mode long50k` from `examples/`.
- **Next:** after E7, `rung2_ablation.py --mode mix` and the H1 run (plan 4.5), logged; then V1a again with `rung2idmix`, and V1c. Then E9 and E8 tier 3 overnight (Bart's OK); R2-PH is recomputed with shrub after tier 3.

### 2026-12-04: E7 results (`rung2idmix`, the fixed colour half-blend): "mixed"; bike's hue "fixes"; mechanism "as predicted"

- **Rung / type:** Rung 2 (pre-freeze extras, E7) · experiment. Readings as pre-registered 2026-12-03 (plan 4.4; preview predictions and sha256 in "step 3, part 1"). Exploratory; no default or verdict changes.
- **Runs:** 30 of 30 ok (5 scenes × seeds 0–2 on LOM in `results/rung2/` and on the varying set in `results/vexp/`), 3.58–6.41 min each. LOM 13:44–14:49, varying set to 15:55, re-scores to 15:59. All four launcher steps exited 0. No traceback or NaN loss in any run log.
- **Analysis:** `rung2_ablation.py --mode mix` → `results/rung2/summary_e7/`; `--mode h1 --a rung2idmix ... --out ../results/rung2/summary_e7_h1`. All numbers *measured*.
- **Built-in check passes:** F, s_final and γ are identical to `rung2id`'s at the same seed (max |Δ| 0).
- **Verdict: mixed** (pooled = five scenes, as pre-registered).
  - **Help:** LOM pooled bm PSNR +0.65 dB (+7.9×) and LPIPS −0.0113 (−4.3×); varying-set pooled bm PSNR +0.52 (+2.2×) and LPIPS −0.0109 (−5.0×).
  - **Harm 1:** none.
  - **Harm 2:** pooled SSIM −0.0034 (−3.5×) on LOM and −0.0040 (−3.8×) on the varying set.
- **Check against pooled without shrub (reported, decides nothing):** this check and the verdict disagree. On the four decision scenes the SSIM harm is not beyond 2× (LOM −0.0009, −0.8×; varying −0.0021, −1.6×). The LOM help remains (bm PSNR +0.68, +6.6×); the varying-set help is not beyond 2× (+0.51, +1.8×). Shrub alone loses SSIM −0.0134 (−12.9×) and −0.0115 (−7.0×). So the four-scene reading would be "improves". By plan 4.4, `rung2idmix` is reported as an ablation next to E5.

| `rung2idmix` − `rung2id`, bm PSNR | buu | chair | sofa | bike | shrub |
|---|---|---|---|---|---|
| LOM | +0.13 (+0.5×) | +1.10 (+4.1×) * | +0.33 (+0.8×) | +1.16 (+6.4×) * | +0.52 (+24.4×) * |
| varying | +0.47 (+0.9×) | +1.04 (+3.2×) * | −0.53 (−0.9×) | +1.08 (+4.6×) * | +0.54 (+31.3×) * |

- **Bike's hue: fixes.** LOM −16.64° (−7.2×), varying −11.72° (−2.6×). Bike's bm PSNR rises on both sets.
- **Mechanism check: as predicted, 4 of 4.** LOM saturation ratio, `rung2id` / mix / `rung2idlum`: buu 0.866 / 1.078 / 1.260, chair 0.465 / 0.625 / 0.764, sofa 0.856 / 1.106 / 1.344, bike 0.522 / 0.699 / 0.882.
- **Preview predictions:** signs agree in 6 of 8. Both buu cells disagree: the preview had −0.04 (LOM) and −0.61 (varying); validation has +0.13 and +0.47, neither beyond 2×.
- **Reported:**
  - mix − `rung2idlum`, pooled bm PSNR: +0.52 (+3.0×) on LOM, +0.55 (+2.6×) on the varying set. Mix beats both pure modes on pooled bm PSNR.
  - Clipped share +0.049 pooled (LOM).
  - Gaussians −12k pooled (shrub −49k).
  - H1 rule `rung2idmix` − `detach` (LOM, exploratory): 12 of 12.
- **Takeaway (*inferred*):** the half-blend keeps most of the luminance mode's hue fix without its buu and sofa losses. It also gains bm PSNR and LPIPS on both sets; the LOM gain (+0.65 dB) is about the size of H1b's head start at 10k (Δ10 +0.54). Its one cost is pooled SSIM, which comes from shrub. Unlike E5's "fixes at a cost", this is the most positive colour result so far, but it stays exploratory: the blend weight 0.5 was fixed, not tuned.
- **Reproduce:** commit `205235c` (the batch's code; `rung2_ablation.py` has an uncommitted R2-PH change that `--mode mix` does not use). Commands as above, from `examples/`.
- **Next:** V1a re-run (adds `rung2idmix` to the appendix); V1c; E9 and E8 tier 3 overnight (Bart's OK); `E7_results.md` on Sat; protect `summary_e7/` and `summary_e7_h1/` then.

### 2026-12-04: V1a with `rung2idmix`; V1c rendered; `.gitignore` fixed for `long50k/`; overnight batch (E9, then E8 tier 3) launched

- **Rung / type:** Rung 2 (pre-freeze extras) · figures, repo setup and experiment launch. Nothing decided.
- **V1a re-run** (`python final_figures.py`): `rung2idmix` joins the appendix (8 models). PNG check passes on 168 panels (max |d| 1.5e-6 dB); 26 figures in `results/final_figures/v1a/`.
- **V1c** (`python render_3d.py --v1c buu chair sofa bike shrub`, exit 0, about 6 min of GPU):
  - **Output:** 38 videos in `results/final_figures/videos/<scene>/` (git-ignored). 38 keyframe sheets and `paths.json` in `results/final_figures/v1c/`. Console in `results/final_figures/v1c_console.log`.
  - **Videos:**
    - per scene, the four main models on P1 (dark ×gain | enhanced | depth);
    - `<scene>_compare_P1.mp4` (2×2 enhanced: official, detach, rung2, rung2id);
    - `<scene>_rung2id_P2.mp4` (beyond the captured views);
    - for buu and bike, also `rung2idlum`, `rung3`, `rung3b` and `rung2idmix` on P1.
  - **Measured per scene:**

    | scene | P1 frames | cameras | azimuth span | max keyframe step (× scale) | P2 range | dark gain |
    |---|---|---|---|---|---|---|
    | buu | 288 | 25 | 44° | 0.22 | −36° to +38° | ×6.28 |
    | chair | 282 | 48 | 50° | 0.19 | −43° to +37° | ×11.19 |
    | sofa | 288 | 33 | 42° | 0.15 | −39° to +33° | ×8.36 |
    | bike | 312 | 40 | 37° | 0.23 | −31° to +36° | ×22.22 |
    | shrub | 306 | 35 | 59° | 0.28 | −41° to +48° | ×15.62 |

  - Checked by eye on `buu_compare_P1_keyframes.png`: the four models are aligned frame by frame, and the path is smooth. The last keyframe shows edge floaters where coverage ends.
- **`.gitignore`:** removed `Luminance-GS/results/long50k/` (Bart's OK; the earlier advice to ignore it was wrong). The generic results rules already exclude checkpoints, renders, videos, logs, `.npz` and `.pt`. Git now sees 857 files in `long50k/` (cfg, stats, diagnostics and re-score CSV/JSON, `ckpt_scores/`, `summary/`, `runs.csv`), none of them heavy.
- **Overnight launch 16:56** (scratchpad launcher; console `results/vexp2/batch_console_e9_e8t3.log`, stay-awake helper watching):
  1. E9: `run_rung0.py --data_root ../data/LOM_vexp2 --root ../results/vexp2 --variants detach rung2 rung2id --seeds 0 1 2` from `examples/`, then `rescore_runs.py --root ../results/vexp2 --ref_root ../results/rung0`.
  2. E8 tier 3, unless `results/long50k/STOP` exists: `run_rung0.py --root ../results/long50k --variants rung2id rung2 detach --scenes shrub --seeds 0 1 2 --max_steps 50000 --extra_eval_steps 10000 25000` from `examples_e8/`, then its re-score.
  3. `render_3d.py --score_root ../results/long50k --steps 9999 24999` from `examples/`.
  - **Pre-flight:**
    - All 30 `.py` files in `examples_e8/` match `SHA256SUMS_e8.txt`, with no extra files.
    - The dry runs list 45 runs (E9) and 9 runs (tier 3), none done.
    - No STOP files.
    - shrub's 10k partners have step-1 snapshots, so C0 can check them.
    - The batch's code is at commit `205235c`; the uncommitted change is in `rung2_ablation.py`, which the batch does not import.
  - **Estimate (*inferred* from medians):** E9 about 4.1 h. Tier 3 about 5.0 h: shrub's 10k/bike ratio applied to the 50k bike runs gives about 29 min for `rung2id` and `rung2`, and 42 min for `detach`. Finish about 02:30–03:00 on 5 Dec.
- **Next:** write `--mode dose` and its selftest during E9. In the morning: `--mode dose`; `--mode long50k --scenes buu chair sofa bike shrub` (C0 for shrub, R2/R2-PH/R3 with shrub); results docs.

### 2026-12-05: E9 results (H2 dose-response at ±2 stops): "grows", as predicted; H2 replicates at ±2. E8 tier 3 (shrub) in: C0 passes, R1/R2 unchanged

- **Rung / type:** Rung 2 (pre-freeze extras, E9 and E8 tier 3) · experiment and analysis code. Readings as pre-registered 2026-12-03 ("E7/E8/E9/V1 step 1"; plan 5.4 and 3.4). No default or verdict changes.
- **Overnight batch** (console `results/vexp2/batch_console_e9_e8t3.log`): every step exited 0, launcher done 02:54.
  - **E9:** 45/45 ok, 16:56–21:02 (mean minutes: `detach` 7.2, `rung2` 4.6, `rung2id` 4.6); re-score done 21:08.
  - **Tier 3:** 9/9 ok, 21:08–02:52. `rung2id` and `rung2` took 34.1–34.4 min, `detach` 45.4–46.5 min. That is 5.7 h, against the 5.0 h estimate. Re-score and `render_3d.py --score` (steps 9999 and 24999) followed.
  - **Divergence:** no new run has a non-finite training loss. The only one is still `long50k/buu_detach_seed0` (step 30200).
- **Code:** `rung2_ablation.py --mode dose` → `results/vexp2/summary/` (tables, numbers, three figures).
  - `check_run` reads the data root from a set map (`lom`, `vexp`, `vexp2`); `as_selftest` takes an optional set; `guard_out` allows `results/vexp2/summary*`.
  - **Selftest** (the ±2 arms read from the ±1 runs and gains): I, every ±2 − ±1 effect and the mechanism are exactly 0. 5/5 checks pass.
  - **Built-in checks** (real run, 3/3 pass): u_k(±2) = 2·u_k(±1) for every view (max |Δ| 0). The ±1 pairs reproduce M3's `rung2` − `detach` (+2.087747) and M5's `rung2id` − `detach` (+2.685998) within 1e-9.
- **E9 results** (pooled bm PSNR, five scenes, mean ± seed sd; source `results/vexp2/summary/`):

  | arm | LOM | ±1 | ±2 |
  |---|---|---|---|
  | `detach` | 23.25 ± 0.07 | 21.03 ± 0.72 | 18.52 ± 0.35 |
  | `rung2` | 23.23 ± 0.07 | 23.11 ± 0.11 | 22.59 ± 0.45 |
  | `rung2id` | 23.67 ± 0.07 | 23.71 ± 0.14 | 23.28 ± 0.20 |

  - **Primary:** I = (`rung2` − `detach`)@±2 − (`rung2` − `detach`)@±1 = **+1.98 dB (+3.0×, noise 0.655) → "grows"** (predicted: grows). Per seed +1.80, +2.81, +1.34. Without shrub: +2.44 (+3.0×), also grows. Raw PSNR I: +1.42 (+1.7×), not real. SSIM +0.0283 (+2.3×); LPIPS −0.0580 (−2.6×).
  - **Per scene, I on bm PSNR:** buu +3.33 (+2.8×), sofa +4.35 (+2.6×), chair +1.53 (+1.9×), bike +0.55 (+0.8×), shrub +0.16 (+1.3×). Driven by buu and sofa, where `detach` collapses at ±2 (sofa 23.84 → 17.81). Raw-PSNR I is negative in bike (−2.85×) and shrub (−4.8×).
  - **H2 at ±2: replicates.** `rung2` − `detach` is +4.07 dB (+10.1×) with LPIPS −0.0887 (−4.9×); without shrub, +4.63 (+9.1×).
  - **Reported:** `rung2id` − `detach` at ±2 is +4.75 (+16.5×); I[`rung2id`] = +2.07 (+3.5×). Over the whole range, `rung2` loses 0.64 dB from LOM to ±2 and `detach` loses 4.73 dB (unpaired cell means).
  - **Mechanism (pooled):** at ±2, s_k slope on u_k is −1.002 (`rung2`) and −1.007 (`rung2id`), r −0.995. Paired RMSE is 0.035 and 0.021 stops against the nominal u_k, and 0.031 and 0.010 against the measured log2 ratio. The paired pseudo leak is 0.013 and 0.010, against `detach` 0.483 (±1: 0.012, 0.009, 0.512).
- **E8 with shrub** (`--mode long50k --scenes buu chair sofa bike shrub --out ../results/long50k/summary_5scenes`, a new folder so that the logged four-scene `summary/` stays):
  - **Unchanged:** C0 passes on all 45 runs (shrub included); C1 passes; R1 −0.064 → closes; R1b −0.189; R2 11/12 for both arms.
  - **R2-PH, five-scene pooled, 2 seeds:** `rung2` − `detach` +0.288 (+1.6×); `rung2id` − `detach` +0.200 (+0.9×); both 11/12.
  - **R3, shrub 50k − 10k:** bm −0.52 (`rung2id`), −0.50 (`rung2`), −0.72 (`detach`), each beyond 2×, with about 270k–304k more Gaussians.
  - **R3, five-scene pooled:** `rung2` +0.26 (+4.2×), `rung2id` −0.23 (−3.0×), `detach` −1.39 (−0.8×, includes the diverged run).
- **Reproduce:** branch `main`, commit `05b5fae` plus the uncommitted `rung2_ablation.py` (`--mode dose`). From `examples/`: `python rung2_ablation.py --mode dose --selftest`; `python rung2_ablation.py --mode dose`; `python rung2_ablation.py --mode long50k --scenes buu chair sofa bike shrub --out ../results/long50k/summary_5scenes`.
- **Takeaway:** E9 is a new positive result. Doubling the exposure spread roughly doubles Rung 2's advantage over `detach` (+2.09 → +4.07 dB), and s_k keeps tracking the gains within about 0.03 stops. *Inferred:* `detach`'s per-view curves pass about half the exposure into the pseudo-targets (leak 0.48–0.51), so its loss grows with the spread. Caveats (plan 5.5): one draw of synthetic gains, near-black darkest views at ±2, and raw PSNR does not show the interaction.
- **Next:** `E9_results.md`, `E8_results.md`, `E7_results.md`. Then protect `results/vexp2/summary/`, `results/long50k/summary/` and `summary_5scenes/`, `summary_e7/` and `summary_e7_h1/` (rule 6, `protected.FINISHED`, the `ask` list). Update CLAUDE.md, then send Wei an update.

### 2026-12-05: results docs for E9, E8 and E7

- **Rung / type:** Rung 2 (pre-freeze extras) · reports. No new run or analysis. Every number is copied from the summaries named in each doc (`results/vexp2/summary/`, `results/long50k/summary/` and `summary_5scenes/`, `results/rung2/summary_e7/` and `summary_e7_h1/`) or from this log's entries of 2026-12-04 and 2026-12-05.
- **Written** (in `Luminance-GS/Implementation_guides/`, the M6b format: verdicts at a glance, scope, sections per reading, can/cannot show, "What the final report says"):
  - `E9_results.md`: dose-response "grows" (+1.98 dB, +3.0×); H2 replicates at ±2 (+4.07 dB, +10.1×); mechanism, three-point curve, `rung2id`. States that the raw-PSNR interaction is not real (+1.42, +1.7×).
  - `E8_results.md`: C0/C1 pass; R1 "closes" (−0.064 dB); R1b; R2 with the vacuous buu row; R2-PH (post hoc); R3 per arm and shrub.
  - `E7_results.md`: "mixed" (help on both sets, pooled-SSIM harm from shrub; the four-scene check would read "improves"); bike's hue "fixes"; mechanism "as predicted"; preview 6 of 8; context against `rung2idlum` and `detach`.
- **Checked while writing:** C0 is max |Δ| 0 for shrub's nine runs too (`summary_5scenes/tables.md`). `sat_ratio` is mean render saturation over mean GT saturation (`diagnostics.color_metrics`).
- **Next:** Bart reviews the three docs. Then protect them with their outputs (rule 6, `protected.FINISHED`, the `ask` list); CLAUDE.md (goal lines, Rung 2 row, docs index); Wei update.

### 2026-12-05: E7–E9 outputs protected; CLAUDE.md updated; correction to R2-PH's five-scene values

- **Rung / type:** Rung 2 (pre-freeze extras) · setup and correction. No run, no new analysis.
- **Protected** after Bart committed the docs (`ac95f92`):
  - **Result folders** (rule 6, `protected.FINISHED`, the `ask` list): `results/vexp2/summary/` (E9); `results/long50k/summary/`, `summary_5scenes/` and `ckpt_scores/` (E8); `results/rung2/summary_e7/` and `summary_e7_h1/` (E7).
  - **Docs** (rule 6 and the `ask` list): `E9_results.md`, `E8_results.md`, `E7_results.md`.
  - **Not protected:** `results/final_figures/` (V1 may still change for the report); `results/vexp2/dataset/` (like M1's `vexp/dataset/`).
- **Checked:**
  - `python protected.py` lists the six new folders, all existing.
  - `.claude/settings.json` parses (74 ask rules).
  - Each command that wrote these folders now refuses before writing (exit 1): `rung2_ablation.py --mode dose`, `--mode long50k`, `--mode long50k --scenes buu chair sofa bike shrub --out ../results/long50k/summary_5scenes`, `--mode mix`; and `render_3d.guard_out` on `long50k/ckpt_scores/<run>`.
- **Correction (rule 4), found while writing CLAUDE.md:**
  - **The error:** the entry "2026-12-05: E9 results … E8 tier 3 (shrub) in" gives "R2-PH, five-scene pooled, 2 seeds: `rung2` − `detach` +0.288 (+1.6×); `rung2id` − `detach` +0.200 (+0.9×)". Those are the four-scene (`pooled_no_shrub`) values.
  - **The five-scene values** (`results/long50k/summary_5scenes/tables.md`, R2-PH table, row "pooled"): bm PSNR +0.30 (+2.1×) for `rung2` − `detach` and +0.23 (+1.4×) for `rung2id` − `detach`, on 2 seeds. Shrub adds +0.38 dB bm in both arms but is worse on SSIM (−0.0061, −0.0068) and LPIPS (+0.077).
  - **Effect on the reading:** none. Shrub never decides, and the four-scene R2-PH reading stands.
  - `E8_results.md` section 5 repeated the mislabel. That one line was corrected in place, with a dated note, as the doc was being protected. Every other five-scene number in that entry and the doc (C0, R3) matches `summary_5scenes/`.
- **CLAUDE.md:**
  - goal list: the E8, E9, E7 and V1 results;
  - Rung 2 row: pre-freeze extras done;
  - repo map: `--mode dose`, `summary_5scenes/`, `ckpt_scores/`, `summary_e7*/`;
  - rule 6: the new folders and docs. Its list of scripts that import `protected.py` now also names `oracle_budget`, `e7_preview`, `render_3d` and `final_figures` (the doc lagged the code; rule 8). `protected.py`'s docstring has the same list;
  - docs index: a row for the three results docs.
- **Reproduce:** branch `main`, commit `ac95f92` plus the uncommitted edits to `CLAUDE.md`, `.claude/settings.json`, `examples/protected.py`, `E8_results.md` and this log. Check with `python protected.py` from `examples/`.
- **Next:** Wei update (a draft in `wei_drafts/` on request). Freeze Mon 7 Dec. Optional before then: V1d and the Gaussian-centre figure.

### 2026-12-06: V1 finished except V1d: the Gaussian-centre scatter, `V1_figures.md`, V1's outputs protected

- **Rung / type:** Rung 2 (pre-freeze extras, V1) · figures, code (no training code) and setup. Nothing decided.
- **Wei update** drafted: `wei_drafts/wei_update_2026-12-06.md` (git-ignored; covers M6b, A3, E9, E8, E7 and V1). Bart sends it.
- **Correction to the previous entry:** it called the Gaussian-centre figure optional. Plan 2.3 lists it as part of V1c, so it was made now.
- **Scatter** (`render_3d.py --scatter`, a new CPU mode; plan 2.3):
  - **Rules, fixed in code before the first figure:** `rung2id` (the P2 model), seed 0, last checkpoint. Opacity > 0.5. Colour clip(max(C0·sh0 + 0.5, 0), 0, 1), the rasteriser's DC mapping. Plot box = the 1st–99th percentile of the opaque centres, extended to every camera. At most 60k points (seed 0). Views oblique (20°, 45°) and top (89°). Training and test cameras drawn as frusta from each camera's K and size.
  - **Display only, changed after the first buu smoke** (git-ignored `smoke_scatter/`, deleted): point size 0.35 → 2; a dark panel (light colours vanished on white); a fixed drawing order, so test frusta are on top; the zoom.
  - **Output:** `results/final_figures/v1c/`: five `<scene>_rung2id_gaussians.png`, `gaussians_all_scenes.png`, `gaussians.json`.
  - **Gaussians / opacity > 0.5 / drawn:** buu 83,748 / 10,521 (12.6%) / 10,094; chair 48,133 / 4,976 (10.3%) / 4,736; sofa 38,393 / 6,601 (17.2%) / 6,323; bike 188,160 / 26,557 (14.1%) / 25,306; shrub 888,772 / 142,536 (16.0%) / 60,000 (subsampled).
  - **Check:** every camera faces the scene centre in all five scenes (min cos 0.96–0.98). The existing modes still work: `--check_png` on `rung2/bike_rung2id_seed0` gives max |Δ| 0 levels.
- **V1c test 3** (sha256 of the source runs before and after) was not run on 12-04 as specified, and cannot be run after the fact. The weaker check, run now: of 1,732 files under `stats/`, `rescore/`, `diagnostics/` and `renders/` in the 40 source runs (5 scenes × 8 models, seed 0), none was modified after 2026-12-04 16:38, the earliest current V1 output. The latest is 15:57, from E7's re-score.
- **`V1_figures.md`** (new, the plan's step-6 note): files, fixed choices, checks, the limits captions should carry, and suggested report figures.
- **Protected:** `results/final_figures/v1a/`, `v1c/` and `videos/` (`protected.FINISHED`, rule 6, the `ask` list); `v1c_console.log` and `V1_figures.md` (rule 6, the `ask` list).
  - These are the subfolders, not the folder: `final_figures.py` writes only under `results/final_figures/`, so protecting the folder would lock it out.
  - **Code fix found this way:** `render_3d.py --v1c` and `--scatter` checked only the `--out` root, then wrote into `<root>/v1c/` and `<root>/videos/`. They now check each folder they write.
  - **Tested:** the default `--scatter`, `--v1c` and `final_figures.py` refuse (exit 1, the rule-6 message). `--scatter buu --out ../results/final_figures/smoke_guard` writes (deleted after).
  - The figures were made with `render_3d.py` sha256 prefix `b8f25163cd8eaecb` (recorded in `gaussians.json`). The guard fix came after and changed no plotting code (now `a40e37e165bd34a7`).
- **Docs:** CLAUDE.md (V1 goal line, Rung 2 row, repo map, rule 6, docs index). `E7_E8_V1_plan.md` status: done except V1d.
- **Reproduce:** branch `main`, commit `76e6b81` plus the uncommitted changes listed above. From `examples/`: `python render_3d.py --scatter buu chair sofa bike shrub` (now refused by default; `--out` takes a new root).
- **Next:** V1d (the interactive viewer, with Bart). Then this plan is closed. Freeze Mon 7 Dec; then M7 (final tables and figures) and the report (18 Dec).

### 2026-12-06: V1d done (the interactive viewer on bike `rung2id`); the E7/E8/E9/V1 plan is closed

- **Rung / type:** Rung 2 (pre-freeze extras, V1d) · setup. No training, no code change. Nothing decided.
- **Why:** plan 2.4, an optional interactive look at one finished model. Bart chose bike `rung2id`.
- **What was done:** the trainer's `--ckpt` path with its built-in viewer (viser, nerfview 0.0.2). It loads the checkpoint's splats, runs `eval` and `render_traj` into a scratch folder, then serves on port 8080 until stopped.
  - **Checked before launch (read-only):**
    - nerfview's status starts at "training", not "preparing", so it renders although the `--ckpt` path never calls `update()` or `complete()`;
    - the run's rendering settings are all defaults, so the default curve flags render the same splats;
    - the GPU was idle, the port was free, and `results/smoke_viewer/` is git-ignored (`.gitignore:15`).
  - **Stopped after Bart's look:** port 8080 is free and no Python process is left on the GPU. The run folder was only read.
- **Reproduce:** branch `main`, commit `6eae86b` (no code changes). From `examples/`: `python simple_trainer_ours.py --data_dir ../data/LOM_full/bike --exp_name low --ckpt ../results/rung2/bike_rung2id_seed0/ckpts/ckpt_9999.pt --result_dir ../results/smoke_viewer/bike_rung2id --no-disable-viewer`, then http://localhost:8080.
- **Results:**
  - *Measured:* the viewer's eval equals the run's `stats/val_step9999.json` exactly (difference 0): PSNR 16.2316, SSIM 0.7892, LPIPS 0.2996, 188,160 Gaussians. The viewer serves the model the tables score. It was ready in under a minute.
  - *Seen by eye* (Bart's three screenshots):
    - near the captured views, the bike, its colour checker and the wall render sharply;
    - zoomed out, the reconstruction is a bounded patch, black beyond, with spiky edges;
    - far off the captured arc, needle-like floaters and a smeared rear wheel appear, as P2 showed.
  - The viewer's render function leaves out Gaussians under 3 px (`radius_clip=3.0`) and streams JPEG, so it gives a look, not a figure.
- **Kept:** nothing. The scratch folder (20 files, 2.5 MB: eval renders, stats and the old zigzag `traj_9999.mp4`) is git-ignored. No screenshot is in the repo.
- **Docs:**
  - `V1_figures.md`: V1d row, section and Reproduce line. The file is protected; edited at Bart's request.
  - CLAUDE.md: V1 goal line and Rung 2 row.
  - `E7_E8_V1_plan.md` status: closed.
- **Takeaway:** V1 is complete, and the plan (E7, E8, E9, V1) is closed. V1a and V1c remain the figure sources.
- **Next:** freeze Mon 7 Dec; then M7 (final tables and figures) and the report (18 Dec).

### 2026-12-06: A4/E10 step 0 and predictions (pre-registered before any A4 or E10 code or run)

- **Rung / type:** Rung 2 (post hoc, future work) · decision and setup. Exploratory: decides nothing about H1–H4 and changes no default.
- **Why:** A3 found that the HE + γ target costs 2.29 dB pooled bm PSNR (O-R2 − `rung2id`), and that LOM's 2D outputs already beat our pseudo-targets as they are: Zero-DCE 25.18 and MBLLEN 25.30, against 24.31 (`results/oracle/summary/tables.md`).
  - A4 (CPU) asks whether that lead survives fitting through one shared curve plus exposures.
  - E10 (GPU, gated on A4) asks whether the renders follow.
  - Plan: `Implementation_guides/A4_enhancer_target_plan.md` (sha256 prefix `53d723c2651dc3f3`). Bart chose "A4 plus the overnight GPU pilot" at 15:14 and approved the readings at 17:14.
- **Step 0** (the plan checked against the code, read-only; plan section 9). Nine findings were folded in; the main ones:
  - **Brightness:** Zero-DCE's output is too dark, not too bright as the first draft said. Training-view means are 0.17–0.38, against the GT's 0.36–0.54.
  - **O-WB:** `oracle_budget.fit_class` and `optimise` cannot fit an O-WB subclass as they are, so A4 gets its own subclass and fit loop.
  - **Target files:** float32 `.npy` targets would be committed (about 1.1 GB), so they become per-level lookup tables plus `raw.npz`.
  - **Re-score:** `rescore_runs.py` would score the unused curve, so E10 becomes a wrapper with its own runner and re-score.
  - **Readings:** Q2a is not a consistency test, so it was relabelled, and a drift index and `rel_l1_pseudo` were added. Q1's "ceiling" was not strict.
- **Decisions (Bart, 2026-12-06):**
  1. **Anchor:** T_a = T^γ per scene and enhancer, with mean(T_a) = m, where m is the mean of `rung2id`'s final pseudo-targets (seeds 0–2). No GT is used.
  2. E10 is built from new files only; the main code stays byte-identical.
  3. A control arm, `r2idfix`: `rung2id`'s final 10k target of the same seed, frozen from step 0.
  4. The drift index and the targets' inconsistency are reported.
- **Anchor values** (*measured*). m comes from `results/rung2/<scene>_rung2id_seed{0,1,2}/rescore/pseudo_targets.csv`. γ is a preview from the raw files before undistortion; A4 computes the exact values.

  | | buu | chair | sofa | bike | shrub |
  |---|---|---|---|---|---|
  | m | 0.566 | 0.596 | 0.587 | 0.610 | 0.580 |
  | γ Zero-DCE | 0.57 | 0.41 | 0.50 | 0.30 | 0.26 |
  | γ SCI | 9.00 | 0.83 | 4.42 | 0.37 | 0.35 |
  | γ MBLLEN | 0.96 | 0.76 | 0.96 | 0.45 | 0.59 |
- **A4 readings.** Score: bm PSNR of the pseudo-targets against the training-view GT, on anchored Zero-DCE; d = 0.5 dB; pooled over five scenes, checked without shrub; shrub never decides.
  - **Q1:** O-R2(T_a) − actual. ≥ +d reads "beats", ≤ −d reads "worse", else "level". **Guess: beats.**
  - **Q2a** (net projection): O-R2(T_a) − raw T_a. **Guess: level.**
  - **Q2b** (drift): O-R2(T_a) − O-view(T_a). **Guess: level.**
  - **Q3:** O-RGB(T_a) − O-R2(T_a) ≥ +d in chair reads "carries". **Guess: carries.**
  - Q4 (the white-balance share in chair and buu; "n/a" if the denominator is below 0.1 dB) and Q5 (gray-world on `rung2id`) are reported only.
  - Also reported: D(T_a) against D(GT) (1.00–1.05 from A3's fits), γ, and the unanchored raw and O-R2 scores.
- **Gate:** `enhraw`, `enhfit` and `r2idfix` run only if Q1 reads "beats" and every A4 check passes. `enhfitrgb` also needs Q3 to read "carries". Otherwise no E10 run.
- **E10 readings.** E7's verdict form, on LOM, paired by seed, real beyond 2× noise. Help: pooled bm PSNR up or LPIPS down. Harm: any decision scene's bm PSNR below −2× noise, or pooled bm PSNR, SSIM or LPIPS worse.
  - **R0** `r2idfix` − `rung2id`. **Guess: no effect.**
  - **R1** `enhfit` − `rung2id`. **Guess: improves.**
  - **R1b** `enhfit` − `r2idfix`. **Guess: improves.**
  - **R2** `enhfit` − `enhraw`. **Guess: improves.**
  - **R3** `enhfitrgb` − `enhfit`. **Guess: mixed.**
  - Reported: per-arm `rel_l1_pseudo` against the GT's and `rung2id`'s; render brightness against m; the H1 rule for `enhfit` − `detach`.
- **Main code sha256** (16-character prefixes; checked unchanged after the analysis):
  - `simple_trainer_ours.py` `02fab0a518bb355d`, `diagnostics.py` `c5932f9af6d0f78e`, `rung2.py` `4cca4ca091e19d59`, `rung3.py` `d8d973674f20d78e`;
  - `run_rung0.py` `fd73b56ab1e3c81d`, `rescore_runs.py` `6fe42aea5183b435`, `rung2_ablation.py` `4aea715aa5778417`, `rung2_analyze.py` `a9abb6fca70e814d`;
  - `rung2_preview.py` `160c4a67e8c2909b`, `oracle_budget.py` `da444d1cc746d463`;
  - `protected.py` `9712e92dc71daafd`. This one will gain new folders as outputs finish.
- **Reproduce:** branch `main`, commit `1d16a0a`, `examples/` clean. The plan is a new, uncommitted file. The γ preview was a read-only bisection on the raw enhancer files, with no GT.
- **Next:** A4 (`examples/enhancer_fit.py`): code, buu smoke, checks, the full run, readings, gate.

### 2026-12-06: A4: anchor made linear (after the buu smoke, before the full run)

- **Rung / type:** Rung 2 (post hoc, future work) · decision and code. This entry corrects the anchor rule in "A4/E10 step 0 and predictions" (same day). The readings, the gate and E10 are otherwise unchanged.
- **Why:** the first buu smoke passed every reproduction check, but the power anchor T^γ flattened Zero-DCE's contrast.
  - **The smoke:** `python enhancer_fit.py --scenes buu --out ../results/enhfit/smoke_a4` (git-ignored).
  - **Checks, max |Δ|:** 0.0000 dB for the GT fits against A3, the raw enhancers against A3, and `rung2id` against its re-score and A3. m against the CSVs: 2.9e-8. Anchor: 3.9e-6. Targets' round trip: 0.0000 dB.
  - **The cost in buu (γ 0.573):** raw Zero-DCE fell from 26.97 to 20.93 dB bm. O-R2 reached 20.93, against 27.96 unanchored and `rung2id`'s 27.57.
  - **Independent check** (same loaders, `diagnostics.psnr_gt_mean`): γ 1.0 gives 26.97, γ 0.8 gives 24.20, γ 0.573 gives 20.93. A linear gain of ×1.48 to the same mean gives 26.97, with nothing clipped.
  - **Preview of the clipped share under a linear anchor** (raw files, no GT; buu / chair / sofa / bike / shrub):
    - Zero-DCE 0.000 / 0.002 / 0.000 / 0.042 / 0.169;
    - SCI 0 / 0 / 0 / 0.061 / 0.198;
    - MBLLEN 0 / 0.003 / 0 / 0.037 / 0.030.
- **Decision (Bart, 2026-12-06, asked with these numbers):** T_a = min(1, a·T), with one gain a per scene and enhancer such that mean(T_a) = m. a is exact with clipping, from the 8-bit level histogram, and uses no GT.
  - *Disclosed:* buu's bm numbers under both anchors were seen before the decision. The linear anchor clips nothing in buu, so buu's Q1 equals its unanchored value, +0.39 dB. No other scene's GT-based number was computed.
- **Code fixes from the same smoke** (plan section 9, finding 11):
  - A failed check now blocks only the readings it touches; the gate still needs every check. The first code had marked every reading "not testable" because one reported fit (MBLLEN, anchored O-R2) missed convergence (6.6e-6 against 1e-6).
  - `polish`: a fit that misses convergence gets up to 3 more L-BFGS passes. Converged fits, such as every GT fit, are untouched.
- **Second smoke** (`--out ../results/enhfit/smoke_a4_linear`, git-ignored, 137 s): every check passes, with one extra L-BFGS pass (MBLLEN).
  - buu, Zero-DCE: gain 1.483, nothing clipped. bm: raw 26.97, O-R2 27.96, O-view 27.96, O-WB 27.77, O-RGB 27.79; actual 27.57.
  - The five target files are written: tables of 68 KB each, `raw.npz` 7.1 MB.
- **Also seen in buu:** gray-world on `rung2id` costs 7.22 dB (Q5, reported). buu's GT is warm (training-view channel means R 0.587, G 0.501, B 0.381), and the gains were 0.859 / 0.963 / 1.253.
- **E10 code written, not run:** `e10_train.py` (the wrapper) and `e10_runs.py` (batch and re-score). Nothing runs before the gate.
- **Plan updated:** sections 1.1, 1.5, 2, 3, 4, 7.1 and 7.5, findings 10 and 11, and the status line (sha256 prefix `adc142a6e94e0484`).
- **Reproduce:** branch `main`, commit `1d16a0a`, plus new uncommitted files:
  - `enhancer_fit.py` `f3925e7fa2f0f91c`, `e10_train.py` `f58add4d0bb4c7ba`, `e10_runs.py` `b86382f44f08865d`;
  - main code unchanged (`oracle_budget.py` `da444d1cc746d463`, `simple_trainer_ours.py` `02fab0a518bb355d`).
- **Next:** the full A4 run (`python enhancer_fit.py`; about 12–15 min of CPU), then the readings and the gate.

### 2026-12-06: A4 results (2D-enhancer targets through the shared curve); the E10 gate opens

- **Rung / type:** Rung 2 (post hoc, future work) · analysis (CPU). It decides nothing; it gates E10. Readings as logged in "A4/E10 step 0 and predictions", with the anchor of "A4: anchor made linear".
- **What was done:** `enhancer_fit.py`, all five scenes, 816 s on 4 threads. Every built-in check passes:
  - the GT fits against A3, raw T against A3, and `rung2id` against its re-score and A3: max |Δ| 0.0000 dB in every scene;
  - m against the CSVs: at most 3.6e-8; anchor at most 2.4e-6; shapes, nesting and convergence all pass;
  - 9 extra L-BFGS passes in all; the targets' round trip 0.0000 dB;
  - `oracle_budget.py` unchanged.
- **Reproduce:** branch `main`, commit `1d16a0a`, plus the uncommitted new files (`enhancer_fit.py` `f3925e7fa2f0f91c`). From `examples/`: `python enhancer_fit.py`.
  - Outputs: `results/enhfit/summary/` (`tables.md`, `numbers.json`, `per_view.csv`, `figures/enhfit_bm_psnr.png`) and `results/enhfit/targets/` (`manifest.json`; per scene `fit.npy`, `fitrgb.npy`, `r2idfix_seed{0,1,2}.npy` and the git-ignored `raw.npz`).
- **Anchor:** Zero-DCE's gain is 1.483 / 2.003 / 1.645 / 3.127 / 3.714 (buu / chair / sofa / bike / shrub), clipping 0 / 0.14 / 0 / 4.4 / 21.7% of channel values. m: 0.566 / 0.596 / 0.587 / 0.610 / 0.580.
- **Results** (bm PSNR of the pseudo-targets against the training-view GT, anchored Zero-DCE; source `results/enhfit/summary/tables.md`):

  | scene | actual | raw T_a | O-R2 | O-view | O-WB | O-RGB | O-R2(T) unanchored | O-R2(GT) |
  |---|---|---|---|---|---|---|---|---|
  | buu | 27.57 | 26.97 | 27.96 | 27.96 | 27.77 | 27.79 | 27.96 | 30.66 |
  | chair | 23.76 | 25.63 | 24.60 | 24.61 | 25.92 | 25.81 | 24.60 | 25.35 |
  | sofa | 29.65 | 29.39 | 31.12 | 31.07 | 30.60 | 30.48 | 31.12 | 31.82 |
  | bike | 22.83 | 23.05 | 22.39 | 22.40 | 22.43 | 22.42 | 22.80 | 24.11 |
  | shrub | 17.73 | 19.03 | 19.07 | 19.07 | 19.19 | 19.19 | 20.63 | 21.03 |
  | pooled | 24.31 | 24.81 | 25.03 | 25.02 | 25.18 | 25.14 | 25.42 | 26.59 |
- **Readings** (d = 0.5 dB):
  - **Q1** O-R2(T_a) − actual: +0.72 pooled, +0.56 without shrub → **beats**, as guessed. Per scene: buu +0.39, chair +0.84, sofa +1.47, bike −0.44, shrub +1.34.
  - **Q2a** O-R2(T_a) − raw T_a: +0.21 → **level**, as guessed. Per scene +1.00, −1.03, +1.72, −0.66, +0.03.
  - **Q2b** O-R2(T_a) − O-view(T_a): +0.01 → **level**, as guessed.
  - **Q3** O-RGB(T_a) − O-R2(T_a) in chair: +1.22 → **carries**, as guessed.
  - **Q4** (reported): chair 1.09, since O-WB adds +1.33 against O-RGB's +1.22. buu n/a.
  - **Q5** (reported), gray-world on `rung2id`: buu −7.22, chair −3.33, sofa −1.82, bike −0.32, shrub −2.99; pooled −3.14.
- **Also reported:**
  - **Drift index D:** Zero-DCE 1.000–1.027, against the GT's 1.002–1.049. SCI 1.000–1.041; MBLLEN 1.004–1.116.
  - **Anchored − unanchored, O-R2:** bike −0.41, shrub −1.57, 0.00 elsewhere; pooled −0.40, −0.10 without shrub.
  - **SCI:** Q1 −4.00 (worse), Q3 chair −1.19 (does not).
  - **MBLLEN:** Q1 +0.53 (beats), Q3 chair +0.84 (carries).
- **Gate:** **open**, for `enhraw`, `enhfit`, `r2idfix` and `enhfitrgb`.
- **Takeaway** (*inferred*):
  - Zero-DCE fitted through one shared curve plus per-view exposures makes better pseudo-targets than our HE + γ target, by +0.72 dB pooled. The margin is thin without shrub (+0.56), and bike goes the other way.
  - The shared model removes no useful per-view information: Q2b is level, and D is close to the GT's. But LOM's exposures vary little, so this is a weak test of the consistency claim.
  - Against the raw outputs the fit is level overall, with large swings by scene.
  - Chair's colour gain is white balance.
  - Gray-world is wrong for LOM's GT in every scene.
  - The anchor's clipping costs shrub 1.6 dB. Unanchored, Q1 would be +1.11.
- **Protected:** `results/enhfit/summary/` and `results/enhfit/targets/` (`protected.FINISHED`, rule 6, the `ask` list; `protected.py` is now `656d3f2e9292fbf7`, as the step-0 entry said it would change). CLAUDE.md: the goal list, the repo map, rule 6 and the docs index.
- **Next:** E10 checks (passthrough smoke, then a 300-step smoke per arm with its re-score), then Bart launches the 60 runs with `/run-batch` (about 4.5 h).

### 2026-12-06: E10 built and checked (wrapper, runner, analysis); ready to launch

- **Rung / type:** Rung 2 (post hoc, future work) · code and setup. Smokes only; no E10 run yet.
- **What was done** (plan section 7; new files only):
  - **`e10_train.py`:** a `Runner` subclass whose `rung2_forward` swaps in the fixed target.
    - *Found while testing:* the official trainer parses `sys.argv` with `tyro` when it is imported (`simple_trainer_ours.py:243`). So the wrapper hands it only the trainer's own arguments; the trainer is unchanged.
  - **`e10_runs.py`:** the batch, with a re-score through the wrapper after each run.
  - **`e10_analyze.py`:** the 7.4 readings, with checks 4–7 built in.
- **Checks:**
  - **Main code:** byte-identical to the step-0 sha256 (10/10).
  - **Passthrough** (check 2, corrected in the plan; the first text asked for bit-for-bit stats and checkpoints, which GPU nondeterminism rules out):
    - The curve side is identical across two plain-trainer smokes and the passthrough smoke: `rung2_state.json`, the curve-loss columns and the pseudo-target columns.
    - The 3DGS side diverges from step 1 in all three. Validation ΔPSNR / ΔSSIM / ΔLPIPS: passthrough − plain −0.0008 / −0.0001 / +0.0002; plain − plain2 −0.0004 / −0.0001 / +0.0002.
  - **Smoke per arm** (buu, seed 0, 300 steps; git-ignored `results/enhfit/smoke_e10/`):
    - All four arms train and re-score (about 0.3 min plus 7 s each).
    - Re-scored and in-run pseudo-targets against A4: max |Δ| 5.7e-6 dB. Provenance passes.
    - Validation bm at 300 steps: `enhfit` 17.72, `enhraw` 17.58, `r2idfix` 17.23, `enhfitrgb` 17.65 (smoke only).
  - **`e10_analyze.py --selftest`:** every effect 0. The exploratory H1 rule reads 12/12 for `rung2id` − `detach`, the known H1b result.
  - **Dry run:** 60 runs (5 scenes × 4 arms × seeds 0–2) in `results/enhfit/`.
- **Reproduce:** branch `main`, commit `6abc55c`, plus uncommitted changes:
  - new files: `enhancer_fit.py` `f3925e7fa2f0f91c`, `e10_train.py` `472655fdb50f2dbe`, `e10_runs.py` `b86382f44f08865d`, `e10_analyze.py` `422c1f7006a0af5d`, and the plan;
  - modified: `protected.py`, `.claude/settings.json`.
- **Next:** Bart launches `python e10_runs.py --variants enhfit enhraw r2idfix enhfitrgb` from `examples/` (about 4.5 h; `rung2id` runs average 4.5 min). Then `python e10_analyze.py` → `results/enhfit/summary_e10/`.

### 2026-12-07: E10 results (Zero-DCE targets trained into 3DGS); A4/E10 done

- **Rung / type:** Rung 2 (post hoc, future work) · experiment. It decides nothing, and no default changes. Readings and guesses as logged in "A4/E10 step 0 and predictions" (2026-12-06).
- **What was done:** 60 runs (5 scenes × `enhfit`, `enhraw`, `r2idfix`, `enhfitrgb` × seeds 0–2), 10k steps, LOM. The `rung2id` reference was read from `results/rung2/`.
  - All runs `ok`, 3.28–6.59 min each (254 min in all), 2026-12-06 18:34–22:56. Each was re-scored through the wrapper. No traceback or NaN in the 120 logs.
- **Checks (plan 7.3): all pass.**
  - Main code sha256 unchanged (10 of 10, as in the step-0 entry).
  - Re-scored targets against A4: max |Δ| 5.7e-6 dB (60 of 60). Provenance and config: 60 of 60. Fixed-target `rel_l1_pseudo` spread across seeds: 0.0.
  - Mean render within 0.01 of m in every arm.
- **Reproduce:** branch `main`, commit `43b8b0e` (`examples/` clean during the batch). From `examples/`: `python e10_runs.py --variants enhfit enhraw r2idfix enhfitrgb`, then `python e10_analyze.py` (`422c1f7006a0af5d`).
- **Results** (pooled over five scenes, paired by seed; `results/enhfit/summary_e10/tables.md`):

  | Reading | bm PSNR | raw PSNR | SSIM | LPIPS | Verdict (guess) |
  |---|---|---|---|---|---|
  | R0 `r2idfix` − `rung2id` | +0.04 (+0.8×) | +0.02 (+0.2×) | +0.0009 (+2.3×) * | −0.0029 (−1.7×) | **hurts**: bike −0.05 dB, −4.1× (no effect) |
  | R1 `enhfit` − `rung2id` | +1.02 (+13.4×) * | −0.21 (−2.0×) * | −0.0032 (−3.4×) * | −0.0315 (−10.8×) * | **mixed** (improves) |
  | R1b `enhfit` − `r2idfix` | +0.97 (+16.1×) * | −0.23 (−2.5×) * | −0.0040 (−4.2×) * | −0.0285 (−9.9×) * | **mixed** (improves) |
  | R2 `enhfit` − `enhraw` | −0.06 (−0.3×) | −0.02 (−0.2×) | +0.0044 (+4.4×) * | +0.0036 (+1.3×) | **hurts**: chair −1.11, bike −0.74 (improves) |
  | R3 `enhfitrgb` − `enhfit` | +0.02 (+0.1×) | +0.07 (+0.6×) | +0.0001 (+0.1×) | +0.0042 (+1.2×) | **no effect**; chair +1.03 * (mixed) |

  - **Pooled validation bm PSNR:** `rung2id` 23.67, `r2idfix` 23.71, `enhraw` 24.74, `enhfit` 24.68, `enhfitrgb` 24.71.
  - **R1 by seed:** +1.03 / +1.14 / +0.87. R1's SSIM harm comes from bike (−0.031, −9.7×). Its raw-PSNR loss (chair −0.91, bike −0.41) is already in A4's targets.
  - **Bike's hue:** 33.6° (`rung2id`) → 8.1° (`enhfit`), 9.3° (`enhraw`), 9.1° (`enhfitrgb`). `r2idfix` 36.0°.
  - **Exploratory:** the H1 rule for `enhfit` − `detach` meets 12 of 12.
- **Takeaway** (*inferred* where marked):
  - A better 2D target, anchored without the GT, lifts the renders by about 1 dB pooled bm on every seed. The gain is the target's content, not freezing it (R1b, R0).
  - On LOM, fitting it through one shared curve plus exposures keeps the gain (54–75 parameters) but is level with the raw output pooled and loses chair (white balance) and bike. *Inferred:* multi-view training already averages out the raw target's per-view errors (validation − pseudo bm: `enhraw` −0.08, `enhfit` −0.35).
  - The same per-channel application with Zero-DCE's curve shape does not flip bike's hue. *Inferred:* E5's flip needs our target's curve shape as well.
  - LOM barely varies exposure (D 1.000–1.027), so the shared curve's consistency case is untested. None of the five guesses matched exactly.
- **Protected:** `results/enhfit/summary_e10/` and `Implementation_guides/E10_results.md` (`protected.FINISHED`, rule 6, the `ask` list; `protected.py` is now `48e15b16b3af23f3`). CLAUDE.md: the goal list, rule 6 and the docs index. The plan's status line is updated.
- **Next:** none before the freeze (today). The report's future-work section uses `E10_results.md` section 6. The follow-up is Zero-DCE on the varying-exposure set, `enhraw` against `enhfit`.

### 2026-12-07: A4+ step 1: readings and guesses (LOM's untested enhancers through A4)

- **Rung / type:** Rung 2 (post hoc, future work) · decision. Logged before any code or run. It decides nothing, changes no default and starts no GPU run.
- **Why:** Bart asked whether the enhancer's age (Zero-DCE, 2020) limited E10, and whether a 2025/2026 enhancer would do better. Step 1 of the plan discussed today is the free test of that question on files already on disk.
  - LOM ships outputs from six enhancers; A4 fitted three. This step fits the other three through A4's pipeline, unchanged: IAT (BMVC 2022), LLVE (CVPR 2021, trained for temporal consistency) and RetinexNet (BMVC 2018).
  - Bart deferred steps 2–6 (a new model in a separate env, E10 arms, the varying-exposure arm) to a later time.
- **What will be done:** a new file, `examples/enhancer_fit_more.py`.
  - It imports `enhancer_fit.py` (`f3925e7fa2f0f91c`) and `oracle_budget.py` (`da444d1cc746d463`) unchanged, checks both sha256 before and after, and calls `enhancer_fit.scene_a4` with the enhancer list set to Zero-DCE plus the three, and with no targets folder.
  - Output: `results/enhfit/summary_more/`. It writes nothing in `targets/`, `summary/` or `summary_e10/`, and no main file changes.
  - SCI and MBLLEN are read from A4's summary, not refitted. The `enh_SCI_fake` (chair only) and `enh_MBLLEN_fake` (sofa only) folders are not complete enhancer sets and are left out.
- **Readings** (A4's form: the anchor T_a = min(1, aT) with mean m; ±0.5 dB pooled bm PSNR; decision scenes buu, chair, sofa, bike; shrub reported):
  - Q1, Q2a, Q2b, Q3 and Q4 per new enhancer, as in A4 plan section 3.
  - **S1 (new):** O-R2(T_a, e) − O-R2(T_a, Zero-DCE), pooled. "Beats Zero-DCE" at ≥ +0.5, "worse" at ≤ −0.5, otherwise "level". This would be the gate for a later E10 arm (plan step 4); no run follows now.
  - **S2 (descriptive):** the six enhancers' pooled Q1 against publication year. No test, since there are six points.
  - **S3 (reported):** the drift index D for each enhancer.
- **Checks:**
  - A4's built-in checks in every scene. The raw-T check against A3 now also covers the three new enhancers, which A3 scored raw.
  - C-rep: the GT fits, `actual`, gray-world and every Zero-DCE score equal A4's summary within 0.01 dB in every scene.
  - Both imported files unchanged. If a check fails, the readings are reported as not testable.
- **Guesses** (made after seeing A3's raw, unanchored scores of these outputs, before any fit). Pooled raw bm: IAT 21.79, LLVE 20.83, RetinexNet 18.54, against Zero-DCE 25.18 and `actual` 24.31.
  - Q1: all three **worse** (about IAT −2.0, LLVE −3.0, RetinexNet −5.5 dB).
  - S1: all three **worse** than Zero-DCE.
  - Q2a: IAT level, LLVE level, RetinexNet beats (the fit drops its artefacts). Q2b: level for all three.
  - Q3: does not, for all three (low confidence).
  - S2: no monotone relation with year. MBLLEN (2018) and Zero-DCE (2020) stay best; SCI, IAT (2022) and LLVE (2021) fall below them.
  - S3: LLVE has the smallest D of the six in at least 3 of the 5 scenes (low confidence).
- **Caveat for any reading:** the outputs come from whatever checkpoints LOM's authors used. A score reflects that checkpoint on LOM, not the method at its best, and LOM's newest enhancer is from 2022.
- **Reproduce:** branch `main`, commit `4193c63`. CPU only, about 20 min (A4 took 816 s for the GT plus three enhancers).

### 2026-12-07: A4+ step 1 results: the enhancer's age does not predict target quality on LOM

- **Rung / type:** Rung 2 (post hoc, future work) · experiment, CPU only. Readings and guesses as logged in "A4+ step 1: readings and guesses" (committed as `aa85a25` before the full run). It decides nothing and changes no default; H1–H4, A4 and E10 keep their verdicts.
- **What was done:** `enhancer_fit_more.py` (new, `9e16586d04bfcf9f`) on the five LOM scenes, 956 s.
  - It fitted IAT, LLVE and RetinexNet, with Zero-DCE refitted as the reproduction check.
  - A smoke run on buu (`results/enhfit/smoke_more/`, git-ignored) came first.
- **Checks: all pass.**
  - C-rep: the 13 Zero-DCE, GT, `actual` and gray-world scores per scene equal A4's summary, max Δ 0.0000 dB; gain and m identical.
  - GT fits and raw T against A3: 0.0000 dB. Every fit converged, and the nesting holds.
  - 15 main, A4 and E10 files are unchanged after the run (sha256), `enhancer_fit.py` and `oracle_budget.py` among them.
- **Reproduce:** from `examples/`, `python enhancer_fit_more.py` → `results/enhfit/summary_more/` (`tables.md`, `numbers.json`, `per_view.csv`; console in `results/enhfit/summary_more_console.log`).
- **Results** (pooled pseudo-target bm PSNR over five scenes; `actual` = `rung2id` 24.31; source `results/enhfit/summary_more/tables.md`, S2):

  | Enhancer (year, training) | raw T | O-R2(T_a) | Q1 vs `actual` | S1 vs Zero-DCE | Q2a fit − raw | Q2b R2 − view |
  |---|---|---|---|---|---|---|
  | MBLLEN (2018, paired synthetic; A4) | 25.30 | 24.84 | +0.53 | −0.19 | −0.28 | +0.07 |
  | RetinexNet (2018, paired LOL) | 18.54 | 20.18 | −4.13 **worse** | −4.85 **worse** | +1.66 **beats** | +0.11 level |
  | Zero-DCE (2020, zero-reference) | 25.18 | 25.03 | +0.72 | 0 | +0.21 | +0.01 |
  | LLVE (2021, paired + temporal) | 20.83 | 20.69 | −3.62 **worse** | −4.34 **worse** | −0.11 level | +0.00 level |
  | IAT (2022, paired) | 21.79 | 22.13 | −2.18 **worse** | −2.90 **worse** | +0.60 **beats** | +0.38 level |
  | SCI (2022, unsupervised; A4) | 20.09 | 20.31 | −4.00 | −4.72 | +0.40 | +0.01 |

  - Q3 (chair O-RGB − O-R2): does not, for all three (IAT −0.43, LLVE +0.07, RetinexNet +0.27). RetinexNet's Q4 in chair is 1.04.
  - Per scene, IAT is close to `actual` only in chair (+0.27) and bike (−0.03), and it beats `actual` in shrub (+1.45). It loses buu by −9.28; its anchor clips 22% of values there.
- **Guesses:** Q1 all worse ✓ (IAT −2.18 against the guessed −2.0; LLVE −3.62 against −3.0; RetinexNet −4.13 against −5.5); S1 all worse ✓; Q2a ✗ for IAT (guessed level, read beats; LLVE and RetinexNet ✓); Q2b ✓; Q3 ✓; S2 ✓; S3 ✗ (LLVE has the smallest D in no scene; its D is 1.000–1.033).
- **Post hoc, descriptive (not pre-registered):** IAT's outputs vary across views beyond one curve plus exposure (D 3.18 sofa, 1.64 chair, 1.32 bike).
  - The five cells with the largest D of all 30 (enhancer × scene; D 1.12–3.18: IAT in sofa, chair and bike, RetinexNet and MBLLEN in sofa) are exactly the five where the shared curve scores above per-view curves against the GT (Q2b +0.11 to +1.64).
  - In the other 25 cells, Q2b averages −0.01 (−0.18 to +0.05). Spearman(D, Q2b) is +0.54 (n = 30, not independent).
- **Takeaway** (*inferred*):
  - On LOM, publication year does not predict how good a target an enhancer makes. The three 2021–2022 outputs score 2.9–4.7 dB below Zero-DCE through our curve.
  - A one-view contact sheet (scratchpad, not kept) shows why: IAT's outputs have a warm cast and are dark, LLVE's are hazy, RetinexNet's carry artefacts. Each score reflects the checkpoint LOM's authors ran on these photos, not the method at its best.
  - The post hoc pattern is the shared curve's consistency case in miniature: where a 2D enhancer is inconsistent across views, one curve plus exposures is closer to the GT than per-view curves.
  - This supports making the varying-exposure arm (step 6) the test of a modern enhancer, rather than LOM alone.
- **Next:** protect `results/enhfit/summary_more/` (rule 6, `protected.FINISHED`, the `ask` list). Steps 2–6 (a 2025/2026 model in a separate env; E10 arms; the varying-exposure arm) are deferred by Bart to a later time.

### 2026-12-08: Experiments frozen (M7 steps 0–1): branch `final_archive` and tag `v2.0`; the M7 plan checked against the code

- **Rung / type:** M7 · decision and setup. Nothing new was run. From here, M7 adds tables, figures and docs only.
- **Why:** the experiments froze on 7 Dec; the last GPU batch, E10, ended on 2026-12-06 at 22:56, and the last research item, A4+ step 1 (7 Dec), ran on the CPU. The report (due 18 Dec) and the repo, which goes public, need one state they can cite. Bart also asked for an archive branch of the repo as it stood before M7's clean-up.
- **What was done:**
  - **The plan review.** Bart's M7 plan (Claude Desktop, 7 Dec; committed by Bart as `ca1bd09`) was checked read-only against the code, with 14 findings, among them:
    - T3's base was wrong for `rung2noprior` and `rung2att` (both `rung2_F_init: cdf`).
    - E8's metrics must come from the re-score at `ckpt_49999`, not from `val_step9999.json`.
    - A4+ step 1 was missing.
    - Every `cfg.json` records absolute paths, so the analysis scripts' config checks fail on any other machine.
  - **Approval.** Bart approved the revised plan (`M7_plan.md`: status line and section 7). His decisions:
    - the report is written in Word, then LaTeX;
    - the README opens with a rendered before/after GIF, with his OBS viewer clip lower down;
    - a git-ignored `archive/` holds deprecated files only;
    - the repo goes public, with a Release of the 20 seed-0 checkpoints;
    - he supplies the pipeline figures.
  - **Branch and tag.** Branch `final_archive` and annotated tag `v2.0` were created at `ca1bd09` without a checkout. `ca1bd09` is `c91a8e1`, the last research commit, plus the M7 draft. They mirror branch `archive` and tag `v1.0` at `970b1b1` (the pre-research reproduction). `.gitignore` gains `archive/` and `.vscode/`.
- **Reproduce:**
  - Branch `main`, commit `ca1bd09` (clean apart from the untracked `.vscode/`).
  - `git branch final_archive ca1bd09`, then `git tag -a v2.0 ca1bd09`.
  - Counts recomputed with a stdlib script over `Luminance-GS/results/*/runs.csv`.
- **Results (the freeze record, measured 2026-12-08):** 675 runs in 10 roots, all `ok`, 94.66 GPU-hours, plus the 9 seed-42 reproduction runs (2026-10-17 entry).

  | Root | Runs | GPU-h | Root | Runs | GPU-h |
  |---|---|---|---|---|---|
  | `rung0` | 60 | 22.31 | `rung2` | 90 | 6.61 |
  | `vexp` | 195 | 20.64 | `enhfit` | 60 | 4.23 |
  | `long50k` | 45 | 19.14 | `vexp2` | 45 | 4.09 |
  | `overexp` | 105 | 11.18 | `h1b` | 30 | 2.85 |
  | `rung3b` | 30 | 2.38 | `rung3` | 15 | 1.21 |

  **Verdicts at the freeze** (CLAUDE.md's goal list at `ca1bd09`):

  | Reading | Verdict |
  |---|---|
  | H1 | not supported (bike) |
  | H1b | supported |
  | H1-over | not supported |
  | H2 | supported; replicated at ±2 |
  | H2b(a), H2b(b) | confirmed, supported |
  | H3 (restated) | no effect |
  | H4 | hurts |
  | H4b | mixed |
  | H4c | explained |
  | E5 | fixes at a cost |
  | E7 | mixed |
  | E8 R1 | closes |
  | E9 | grows |
  | old H3 | not supported |
  | Future work, A4 Q1 | beats |
  | Future work, E10 | R1 and R1b mixed; R0 and R2 hurt; R3 no effect |

  Deferred by Bart: A4+ steps 2–6.
- **Takeaway:** the report cites `v2.0` for every run and summary. The final tables and figures M7 builds will be in the commit to be tagged `v3.0` at submission.
- **Next:** Bart pushes the branch and tag (`git push -u origin final_archive`, `git push origin v2.0`). Steps 2–3 are in the next entry.

### 2026-12-08: M7 steps 2–3: environment recorded; the reproduction JSONs restored (a doc discrepancy); deprecated files archived

- **Rung / type:** M7 · setup. No run, and no change under `examples/`.
- **Why:**
  - The repo goes public and must say what it ran on. The 2026-09-16 entry left the PyTorch and CUDA versions "pending".
  - `results/reproduction/average_results.md` names per-run files that were not in its folder (rule 8).
  - The `results/` root held 13 pre-research folders.
- **What was done:**
  - **Environment, in `environment/`:**
    - `luminancegs_windows.yml`: `conda env export --no-builds`, with the `prefix:` line removed;
    - `pip_freeze_windows.txt`: `pip list --format=freeze`;
    - `system.md`.
    - Neither export contains a user name, a drive path or a `file:///` URL (checked).
  - **Discrepancy (rule 8):** `average_results.md` says every run's raw `val_step9999.json` is in its folder, but only 4 other files were there; the 9 files sat in `results/<scene>_low{,_run2,_run3}/stats/`.
    - They were copied to `results/reproduction/run{1,2,3}_<scene>_val_step9999.json` (sha256 equal).
    - The doc's tables were recomputed from the copies: every cell matches, including the 3-scene mean (20.73 / 0.8851 / 0.2565).
    - A dated note was added to the doc's Notes.
  - **Archived** to the git-ignored `archive/` (this PC only, with a local `archive/README.md`): 341 files, 271 MB on disk. The tracked originals stay in `final_archive` and `v2.0`.
    - `docs/Luminance_GS_Research_Project_Explained.md`;
    - the 13 early folders at the `results/` root: 9 reproduction runs and 4 smoke tests, 300 tracked files;
    - the git-ignored V1d scratch folder `results/smoke_viewer/`.
  - **Pointers:** updated in CLAUDE.md's docs index and in `docs/curve_estimation.md`. Older log entries and plans keep theirs (rule 4).
  - **Protected folders:** none changed (`git status` checked against `protected.FINISHED`).
- **Reproduce:** branch `main`, commit `ca1bd09` plus the uncommitted M7 changes above.
- **Results** (measured 2026-12-08; source `environment/system.md`):
  - Windows 10 Pro 10.0.19045; RTX 3080 Ti 12 GB, driver 621.24.
  - Python 3.9.25; PyTorch 1.13.1 with CUDA 11.7 and cuDNN 8.5.0; numpy 1.24.3.
  - gsplat 1.0.0, built on 2026-09-16 from a clone at tag `v1.0.0`; nerfview 0.0.2; viser 0.2.1.
  - These settle the 2026-09-16 entry's "pending".
  - Two CUDA toolkits are present: the env's nvcc 11.7.64, and a system 11.3 that `CUDA_PATH` points to. Which one compiled gsplat was not recorded. The M7 review had assumed 11.3.
- **Takeaway:**
  - The `results/` root now holds only the 10 experiment roots plus `final_figures/`, `oracle/` and `reproduction/`.
  - The reproduction table is now backed by files in its own folder.
- **Next:** step 4, `final_tables.py` (Wed 9 Dec).

### 2026-12-09: Project named OneCurve-GS; brand and explainer files placed; LOM's terms checked

- **Rung / type:** M7 · decision and setup. No run, and no change under `examples/`.
- **Why:** Bart renamed the project for the public repo and the report, because it is a new method, not Luminance-GS. He supplied a logo set and his two pipeline explainers. The Release (step 8) needed LOM's terms checked.
- **What was done:**
  - **Decision (Bart):** the project is **OneCurve-GS**.
    - "Luminance-GS" now names only the upstream method, its code and the official baseline.
    - The code folder `Luminance-GS/` keeps its name: frozen `cfg.json` paths, `protected.py`, this log and the plans all use it.
  - **Brand files:** the 8 `onecurve-gs_*` files moved from `Luminance-GS/pics/` (commit `b8dfe79`) to `docs/assets/brand/`.
    - **Added `onecurve-gs_light_animated.svg`:** the dark animated SVG with the three colour swaps that turn the dark static logo into the light one: wordmark `#ff9a3d`→`#e8731f`, `#f2f5fb`→`#14213d`, tagline `#a7b2c8`→`#55617a`.
      - *Checked:* the same swaps turn the dark static file into the light one exactly.
      - Its ids were renamed (`ad_`→`al_`). The C2PA block was left out, because its signed hash would no longer match.
      - Rendered headless at two times: it animates and reads on white.
    - **Content Credentials:** the supplied files carry Anthropic's C2PA ("Claude provided this file at the request of a user"), with no personal data. Kept.
  - **Explainers:** `pipeline_{before_official,after_rung2}_explained.{png,pdf}` moved from `OneDrive_1_12-9-2026/` to `docs/explainers/`.
    - Made with matplotlib on 2026-11-23. Metadata checked: no personal data.
    - Its README marks them frozen at M3.
    - Bart's call: they stand alone and are not README figures.
  - **LOM's terms (read on the web 2026-12-09):**
    - **Aleth-NeRF:** the code is Apache-2.0, "Copyright 2024 Ziteng Cui". For LOM, the README and the project page state no terms, only "if you use our dataset or our code & paper help you, please consider cite our AAAI version".
    - **Luminance-GS:** the Apache-2.0 text is at `Luminance-GS/LICENSE`, with the copyright line unfilled. There is no NOTICE and no dataset terms.
    - **This repo:** `git diff --stat --diff-filter=M upstream/main` shows 2 upstream files modified (`simple_trainer_ours.py`, `losses.py`); the rest of our code is new files. `data/` is git-ignored, so no raw LOM image is redistributed. Derived renders and figures are.
  - **Viewer, read for the OBS clip:** nerfview 0.0.2 streams JPEG at quality 40, at reduced resolution, while the camera moves. When still, it streams quality 70 at up to "Max Img Res" (default 2048) (`_renderer.py`).
- **Reproduce:** branch `main`, commit `21fbeac` plus the uncommitted changes above.
- **Takeaway:**
  - **Proposed** (Bart to confirm): keep Apache-2.0 (a root `LICENSE` copy, plus a `NOTICE` naming the upstream code and the 2 modified files), cite Luminance-GS and Aleth-NeRF, and link LOM's official download without redistributing it.
  - *Inferred, not legal advice:* with no stated dataset terms, publishing the checkpoints and renders with these citations follows common practice.
- **Next:**
  - **Bart:** push `final_archive` and `v2.0` (not on `origin` yet); commit the explainer-doc deletion; record the OBS clip.
  - Then step 4.

### 2026-12-09: M7 step 6 (part): the viewer clip converted for the README; the licence approach agreed

- **Rung / type:** M7 · setup and decision. No run, and no change under `examples/`.
- **Why:** the README's "explore it interactively" section needs Bart's OBS recording of the web viewer (V1d's command, bike `rung2id` seed 0) in a form GitHub shows inline.
- **What was done:**
  - **Source:** `archive/media/2026-12-09 13-55-46.mkv` (git-ignored; sha256 starts `2b3c5f591385ebaa`).
    - 23.57 s, 1920×1080 at 60 fps, H.264.
    - Its audio track is silent (−91 dB) and was dropped.
    - Content: a wide view, an orbit and a push-in to the colour checker.
  - **Edit:** cropped to the left 1576 px, which removes the viser control panel ("Step: 0", "Pause", "Max Img Res"; at x ≥ 1583, y ≤ 325), then sped up 2×. Nothing else was changed. The cursor and the axis gizmo stay.
  - **GIF rejected:** at 2× the GIF was 20–30 MB at 720–800 px (12–15 fps), and still 10.9 MB at 640 px and 10 fps. GitHub's limit is 10 MB, and the plan's target was 8 MB.
  - **Animated WebP instead:** GitHub has supported it since 2025-08-28 (changelog).
  - **Outputs:**
    - `docs/assets/viewer_bike.webp`: 960×658, 15 fps, 11.8 s, loops; libwebp q82; 4.43 MB.
    - `docs/assets/viewer_bike.mp4`: 1280×878, 30 fps, H.264 CRF 24, faststart, no audio; 2.51 MB.
  - **Checked by eye:** four frames from the WebP.
  - **Commands, from the repo root:**
    - `ffmpeg -i <mkv> -an -vf "crop=1576:1080:0:0,setpts=PTS/2,fps=15,scale=960:-2:flags=lanczos" -c:v libwebp_anim -quality 82 -compression_level 6 -loop 0 docs/assets/viewer_bike.webp`
    - for the MP4, the same with `fps=30,scale=1280:-2:flags=lanczos,format=yuv420p` and `-c:v libx264 -preset slow -crf 24 -movflags +faststart`.
  - **Licence (Bart agreed to the 2026-12-09 proposal):** step 7a adds:
    - a root `LICENSE` (Apache-2.0);
    - a root `NOTICE` naming upstream Luminance-GS (and gsplat) and the 2 modified upstream files;
    - a one-line "modified" comment at the top of `simple_trainer_ours.py` and `losses.py`. It changes no behaviour, and `v2.0` keeps the frozen bytes;
    - in the README: "built on the official Luminance-GS code", citations for Luminance-GS, Aleth-NeRF/LOM, gsplat and 3DGS, and LOM's official download link. Our code is also Apache-2.0.
- **Reproduce:** branch `main`, commit `21fbeac` plus the uncommitted changes in this and the previous entry; ffmpeg 8.1.1.
- **Takeaway:** the clip is a demo, not a figure. Its caption says so: the viewer drops Gaussians under 3 px and streams JPEG, at quality 40 while moving. It is a screen capture played at 2×.
- **Next:**
  - Check after the push that the WebP animates on GitHub. If it does not, fall back to linking the MP4.
  - Step 4.

### 2026-12-09: M7 step 4: the final tables, the 42-reading scorecard and three figures (`final_tables.py`); every check passes

- **Rung / type:** M7 · analysis. CPU only, about 5 s. Read-only on every run and summary. No run, and no change to existing code.
- **Why:** plan 7.4, step 4. The report and the README need one checked source for every final number.
- **What was done:**
  - **Script:** a new file, `examples/final_tables.py` (sha256 starts `85565325f78add67`).
    - It imports `rung2_ablation`, `rung2_analyze`, `vexp_analyze`, `rung0_analyze` and `protected` unchanged, and reuses `load_arm` and `check_run` for the run checks.
    - It writes only `results/final_tables/`, a new folder.
  - **Tables**, each as `.md`, `.csv` (UTF-8 BOM), `.html` and `.tex` (booktabs), and all of them together in `tables.md` and `tables.html`:
    - **T1:** official, `detach`, `rung2`, `rung2id` × LOM, ±1, ±2, `over_exp`; seeds 0–2; pooled, pooled without shrub, and per scene. The ±2 official cells read "not run".
    - **T2:** 42 readings: 16 confirmatory, 23 pre-registered exploratory, 3 post hoc. Each through an explicit source map.
    - **T3:** T3a (`rung2` base), T3b (`rung2id` base), T3c (E8 at 50k).
    - **T4:** T4a (A3), T4b (A4 and A4+), T4c (E10), T4d (bike's hue).
    - **The experiment index.**
  - **Also written:** `readme_blocks.md` (3 marker blocks: scorecard, headline, index), `numbers.json`, `cross_checks.csv` and `inputs_sha256.csv`.
  - **Figures** (`figures/`, PNG at 300 dpi and PDF; the dataviz skill's reference palette, slots 1–2):
    - F_score: a forest plot of ×noise for the 27 readings that have a seed-noise test;
    - F_hue: bike's hue error for 9 models;
    - F_params: bm PSNR against curve parameters, the four core models, LOM next to ±1.
    - The palette validator was not run: Node is not installed. Slots 1–2 are the palette's documented validated pair.
- **Checks (measured):**
  1. **Coverage:** 360 runs loaded and checked (flags, data, exp_name, seed, steps, reference depth). That is 225 in T1's 15 cells, 120 in 8 extra arms and 15 `enhfit`.
  2. **Cross-summary:** 2,404 comparisons (diff and noise per scene and pooled, plus per-seed values) against 19 protected summaries. Max |Δ| = 0 exactly.
  3. **Source map:** each of the 42 readings' headline numbers, printed as its summary prints it, is found in that summary's decision text. Each verdict is found in its summary (old H3: in `Rung0.5_results.md`) and in CLAUDE.md.
  4. **`--selftest`:** moving one per-run value by 1e-6 puts 64 of the 2,404 comparisons above 1e-9, so check 2 fails, as designed.
  5. **`--check_readme`:** fails for now (0 of 3 blocks), because the README gets its blocks in step 7a.
  - **Rerun:** a second identical run is byte-identical (60 files; `run_info.json` holds the date).
- **Results** (source `results/final_tables/tables.md`):
  - **Index:** 675 runs, 94.66 GPU-h as logged, every `runs.csv` row assigned to exactly one experiment. The two sleep-interrupted runs (673 and 108 min) are left out of the per-experiment GPU-h.
  - **Logged predictions:** 15 of 22 matched.
    - Matched: E9 I, H4c, E8 R1 and R1b, the three mechanism checks, A3 P1–P3, A4 Q1–Q3 (4 readings), A4+ S1.
    - Not matched: A3 P4 and P5, and all five E10 guesses.
  - **F_params (pooled bm PSNR, LOM → ±1):**
    - `rung2id` 23.67 → 23.71, `rung2` 23.23 → 23.11;
    - official 22.00 → 19.31, `detach` 23.25 → 21.03;
    - curve parameters 55–76 against 255,343–255,448.
- **Discrepancy (rule 8):**
  - The `rung2id` head start (`summary_headstart_seeds012`) is +0.4349 dB, which its `tables.md` prints as +0.435. The 2026-11-16 entry and CLAUDE.md wrote "+0.44", which is the printed value rounded a second time; at two decimals it is +0.43.
  - CLAUDE.md now reads "+0.435". The old entry stays as written (rule 4).
- **Caveat for F_score's caption:** H1's dot is bike's check. E10 R0 and R2 read "hurts" from per-scene harm signals (bike; chair and bike), while their plotted pooled effect is within noise.
- **Reproduce:** branch `main`, commit `21fbeac` plus the uncommitted M7 changes. From `examples/`: `python final_tables.py`, then `--selftest` and `--check_readme`.
- **Takeaway:** every final number now has one source that has been checked against the protected summaries.
- **Next:**
  - Bart reviews the tables, especially T2's claim wording. Then `results/final_tables/` is protected: rule 6, the `ask` list and `protected.FINISHED`.
  - Step 5: the report figure set.

### 2026-12-09: `results/final_tables/` protected; M7 step 5: the proposed report figure set (`report_figures.py`)

- **Rung / type:** M7 · decision and setup. CPU only. No run, and no change to any figure.
- **Protection (Bart: "Tables look good, protect the folder"):**
  - **`--out` added first:** `final_tables.py` gained `--out`, which takes only a new `results/final_tables*/` folder, so a later check (such as 7b's fresh clone) can rebuild into a new folder. Its script sha256 is now `ee75aa92f39b81e9`.
    - The rebuild into `results/final_tables/` changed only `numbers.json` (the recorded script hash) and `run_info.json`. Every table and figure is byte-identical, and the checks pass as before (2,404 comparisons, max |Δ| 0).
  - **Then protected:** `final_tables` added to `protected.FINISHED`, to the `ask` list in `.claude/settings.json` and to CLAUDE.md rule 6.
    - *Checked:* `python final_tables.py` now refuses its default folder (exit 1, nothing written), and `settings.json` parses.
- **Step 5 (plan 7.4):** a new file, `examples/report_figures.py` (sha256 starts `71e49aa332bc89ac`). It copies the proposed figures; nothing is re-rendered.
  - **21 figures, F01–F21:**
    - motivation (Rung 0 curves, the Rung 0.5 factorial);
    - H1 (`fig1_H1_lom`, cdf and identity);
    - H2 (the 2×2, the leak, E9's dose response, s_k recovery);
    - the learned curves;
    - Rung 3 (M6b's 2×2, the lit/shadow ratio);
    - qualitative (V1a bike and buu, the Gaussian scatter, two P1 keyframe sheets);
    - future work (A3, A4);
    - step 4's F_score, F_hue and F_params, each also as PDF.
  - **Appendix:** 25 figures, listed (A01–A25), and copied only with `--appendix`.
  - **Where:** copies in `results/final_figures/report/` with a contact sheet; the tracked index in `results/final_figures/report_figures.md`.
  - **Checks (measured):** every source exists; no output is in a protected folder; every copy's sha256 equals its source's; the index's 64 relative links all resolve.
  - **Descriptions:** each "what it shows" was written from the figure (looked at on a contact sheet) and its results doc. The caption limits for V1 come from `V1_figures.md`.
  - **Changes from the plan:**
    - the copies are git-ignored, since the sources are tracked and the set weighs 12 MB (41 MB with the appendix). `.gitignore` gains `Luminance-GS/results/final_figures/report/`;
    - Bart's pipeline explainers are listed, not copied. The method figure comes from step 7a's diagram.
- **Reproduce:** branch `main`, commit `4ab9ce8` plus Bart's step-4 commit and the uncommitted changes above. From `examples/`: `python report_figures.py [--appendix]`.
- **Takeaway:** the report has one numbered figure set, each figure with its source, hash and caption limits. The suggested body and appendix split is in the index; the choice is Bart's.
- **Next:**
  - Step 9 (Thu): the Wei update and `docs/report_outline.md`. Writing starts.
  - Alongside the writing: step 6 (the rendered hero GIF; the viewer clip is done) and 7b (portability).

### 2026-12-09: M7 step 9: the Wei update, the report outline and the reference list

- **Rung / type:** M7 · setup (writing). No run, and no change under `examples/`.
- **Why:** plan 7.4, step 9. Writing starts on Thu 10 Dec. Wei has not yet seen the freeze, A4+ step 1 or the report plan.
- **What was done:**
  - **`wei_drafts/wei_update_2026-12-09.md`** (local, git-ignored; Bart sends it).
    - It covers the freeze, A4+ step 1, the final tables (2,404 exact cross-checks; 15 of 22 logged predictions matched), the name OneCurve-GS, the plan to make the repo public, and the report outline and timeline.
    - It does not repeat the 6–7 Dec emails. It says the outline follows the proposals made there.
    - Two questions: whether Wei or Prof. Chen want a draft (by Mon 14 Dec), and whether the repo may go public before the report is marked.
    - The repo link is left as a placeholder for Bart.
  - **`docs/report_outline.md`:** sections 0–9 plus the AI-use statement and appendices A–G. For each section it gives the claims, the numbers (copied from T1, T2 and the results docs), the tables and figures (T1–T4, F01–F21), the source docs and a page budget, plus a writing schedule from Thu 10 to Fri 18 Dec.
    - **Ground rules for the text:** H1 stays "not supported" and H1b is reported beside it; the three result classes are named; raw and bm PSNR go side by side.
    - **A draft AI-use statement**, to be checked against ECE 701's policy with Prof. Chen. Its one external claim, ChatGPT's compact-curve idea, was checked against the log (2026-10-17).
  - **`report/references.bib`:** 25 entries.
    - The 3 upstream entries are copied verbatim from the upstream README.
    - The other 22 were written from memory, with uncertain fields left out and "and others" for uncertain author lists. A header comment says to check every entry in Zotero.
    - The arXiv identifiers of the related works come from the upstream README.
- **Reproduce:** nothing to run. The numbers trace to `results/final_tables/` and the results docs, as the outline lists them.
- **Takeaway:** writing can start from M7's outputs alone, which is plan section 1's "done when", first half.
- **Next:**
  - Bart sends the Wei update (after adding the repo link) and starts writing sections 3–5.
  - Alongside the writing: step 6 (the rendered hero GIF), 7b (portability and a fresh-clone test), then 7a (README and docs) and 8 (Release and backup).

### 2026-12-09: M7 step 6: the README's hero media (`readme_media.py`)

- **Rung / type:** M7 · setup (figures). About 1 min of GPU, rendering only. No training, and no change to existing code.
- **Why:** plan 7.4, step 6. The README opens with the logo and then a rendered before/after clip. The comparison and viewer clips sit lower down.
- **What was done:** a new file, `examples/readme_media.py` (sha256 starts `54efce2b6e98f283`). It imports `render_3d.py` and `final_figures.py` unchanged; their sha256 are checked before and after, and both are unchanged.
  - **`--hero`:** bike `rung2id`, seed 0, `ckpt_9999.pt` (sha256 starts `ae7f0ea5f9430617`).
    - **Path:** V1's P1 path, 312 frames through the 40 captured cameras, 37° of azimuth. *Checked:* the camera order equals `v1c/paths.json`.
    - **Each frame:** the model's dark render at ×1, with no display gain, next to its enhanced render, exactly as `eval()` renders.
      - Mean brightness over the path: dark 0.027, enhanced 0.602. At ×1 the bike is faint but visible.
      - The dark side is labelled "low light, as captured (×1)". It is the model's dark branch, which fits the photos, not the photos themselves; the README caption must say so.
    - **Two layouts:**
      - side by side, with a header: `docs/assets/hero_bike_side.webp`, 960 px, 2.45 MB;
      - a divider that sweeps across and back once, with labels that follow it: `hero_bike_wipe.webp`, 499 px native (not upscaled), 1.55 MB.
      - Each also as an H.264 MP4 (0.68 and 0.46 MB).
      - The 30 fps masters are in the git-ignored `results/final_figures/readme/*.mp4`.
  - **`--compare`:** V1's `bike_compare_P1.mp4` (local) → `compare_bike.webp`, 720 px, 5.68 MB, plus a 1.42 MB MP4.
    - The official model's red front wheel (its colour flip) is visible next to the other three models.
  - **`--viewer`:** the 2026-12-09 OBS clip, with the commands logged then. It reproduces `viewer_bike.webp` and `.mp4` byte for byte (sha256 equal).
  - **Format:** animated WebP at 15 fps (q82) for the page, and MP4 as the fallback. The viewer clip showed that GIFs of this content are 2–7× too large.
  - `results/final_figures/readme/manifest.json` records every input's and output's sha256 and the settings, with no local paths (checked).
- **Checked by eye:** keyframe sheets of both hero layouts and one comparison frame.
  - First wipe version: the right-hand label sat over the dark side when the divider moved far right. Fixed: the labels now follow the divider and drop out when there is no room.
- **Reproduce:** from `examples/`: `python readme_media.py --hero --compare --viewer "../../archive/media/2026-12-09 13-55-46.mkv"` (ffmpeg 8.1.1 on PATH).
- **Takeaway:** all four README clips come from one script, from recorded inputs, and are hash-checked. Total size: 14.1 MB as WebP; 12.6 MB if the README uses only the side-by-side hero.
- **Next:**
  - Step 7a writes the README, choosing the hero layout (recommended: side by side). After Bart pushes, check that the WebPs animate on GitHub.
  - Step 7b: portability.

### 2026-12-09: M7 step 7b: the repository runs from a fresh clone (`paths.py`); behaviour unchanged on this PC

- **Rung / type:** M7 · code (portability). Bart approved the step, which edits frozen analysis scripts. Nothing is retrained, and no result changes. Before this step the code had no `paths.py`; the results were made by the code at `v2.0`.
- **Why:** M7 review finding 12. All 683 `cfg.json` files (`data_dir`, …) and 675 re-score summaries (`ref_depth_run`) store absolute Windows paths from this PC (`I:\Python\…\Luminance-GS\data\…`). The analysis scripts compare them with the running copy's own paths, and `render_3d`/`final_figures` open the data through them. On Linux, a backslash path is not even split into parts.
- **What was done:**
  - **`examples/paths.py`** (new, stdlib only).
    - `portable(p)` maps the part after the last `Luminance-GS/data/` or `Luminance-GS/results/` (either slash) onto the running clone. Any other path is resolved as before.
    - **Change from the plan:** it maps always, not only when the recorded path is missing. A clone on this PC would otherwise read back into the original repo.
  - **One-line uses:**
    - `vexp_analyze.as_path` (which serves `rung2_analyze`, `rung2_ablation` and `final_tables`);
    - `render_3d.Run`, `final_figures.load_parser`, `e7_preview` and `rescore_runs` (`--data_dir`);
    - `e10_runs` (scene name, `--data_dir`, `--pseudo_target_dir`);
    - `e10_analyze` (the targets check) and `rung2_headstart` (the reference check).
    - The last two were not in the plan; they read the same recorded paths.
  - **Found during the clone test:** `core.autocrlf=true` here, and git stores text with LF.
    - The three pinned preview hashes in `rung2_ablation` (M6, M6b, E7) are of the Windows CRLF bytes, so a Linux or macOS clone would refuse those modes.
    - Fix: `paths.sha256_matches()` accepts the logged hash with line endings as read, or normalised to LF or CRLF. Any other change fails (tested: raw ✓, LF ✓, one byte changed ✗, for all three).
    - `load_preview_predictions` uses it, and returns the logged hash.
  - **sha256, before → after (first 16 hex digits):**
    - `vexp_analyze` 05f38b0146ecb761 → 2c8d06bd83593d9b;
    - `render_3d` a40e37e165bd34a7 → 110920a4e1aefce5;
    - `final_figures` 4f71b9e889a2f522 → d072a5717effda40;
    - `e7_preview` 9b79973447f40db9 → 725b35a0fd519942;
    - `rescore_runs` 6fe42aea5183b435 → 4e6da75eb4dfe244;
    - `e10_runs` b86382f44f08865d → 137812eadf885f6c;
    - `e10_analyze` 422c1f7006a0af5d → 380af0a47f0515ce;
    - `rung2_headstart` 26038f2ae38fb8c8 → 33a6287d35692895;
    - `rung2_ablation` (HEAD) 4aea715aa5778417 → 8f27f5728b3b5e84;
    - `paths.py` (new) f439d3d34e7c82a8.
- **Checks (measured):**
  - **On this PC:**
    - `portable()` equals the old `as_path()` for all 4,189 recorded paths (`cfg.json`, re-score `cfg.json`, `val_summary.json`; 0 differ).
    - Of the 743 path strings passed to the trainer, 742 are unchanged. One run's relative `../data/LOM_full/buu` is now passed as the same folder's absolute path.
    - `final_tables.py --out` rebuilt all 60 files byte-identical to the protected `results/final_tables/`, with all checks passing.
    - `rung2_ablation` modes `h3`, `rung3b` and `mix` (smoke folders) equal their protected summaries in every key but `meta`.
    - `render_3d --check_png` passes on bike `rung2id` and buu official (0 levels).
  - **In a fresh clone** (`git clone` into the scratchpad, HEAD `0f890e7`, plus the edited files):
    - **Control, without the fix:** `final_tables` check 1 fails on every run ("data_dir … is not <clone>/…"). This reproduces finding 12.
    - **With the fix:**
      - `final_tables` passes, with 2,404 comparisons at max |Δ| 0. 59 of 60 files are byte-identical; `numbers.json` differs only in the recorded script hash, because the clone checks out with CRLF and the content is identical after normalisation.
      - `h3` equals the protected summary.
      - `rung3b`, with the clone's preview converted to LF as a Linux checkout would give it, passes its hash check and equals the protected summary, apart from `meta` and `lz_check.source` (the absolute path it read, now the clone's).
      - A 300-step `rung2id` smoke on buu (`--curve_model rung2 --rung2_F_init identity`, data copied into the clone) trained and evaluated in 36 s.
    - The clone and the smoke folders were deleted afterwards.
  - **My slip:** I deleted the first clone before seeing which `rung3b` key differed. I re-cloned to find it (`lz_check.source`), rather than assume an untracked `.npz` cause, which was wrong.
- **What a clone still cannot do:** anything that needs untracked files. That means the checkpoints (the Release, step 8), the `diagnostics/*.npz` curves and the renders, and the dataset (download it).
- **Reproduce:** branch `main`, HEAD `0f890e7` plus the uncommitted changes above.
- **Takeaway:** the repository's analysis runs from any clone, and on this PC it behaves exactly as before.
- **Next:**
  - Step 7a: the README and docs. The README says the results come from `v2.0`, and that `main` adds this path layer.
  - Step 8: the Release.

### 2026-12-09: M7 step 7a: the OneCurve-GS README, licence and attribution files, and the supporting docs

- **Rung / type:** M7 · setup (documentation). No run. The only code changes are a one-line comment in each of two upstream files, and a `--figures` mode in `readme_media.py`.
- **Why:** plan 7.4, step 7a. The repository goes public: a stranger must understand, install, run and check it from the README. Bart agreed the licence approach on 2026-12-09.
- **What was done:**
  - **`README.md`, rewritten** (the upstream text moved to `docs/upstream_README.md`, from `upstream/main` `f9b4b86`; only its logo path changed). It follows the plan's section 3:
    - the animated logo in a light/dark `<picture>`, then badges;
    - the side-by-side hero, with its caption saying the dark side is the model's dark branch at ×1;
    - a TL;DR with the model's formula;
    - the scorecard block and the forest plot;
    - the method, with two new figures;
    - results: the headline block, F_params, E9's dose response, the comparison clip and a table of results docs;
    - the viewer clip and its command;
    - a quick start (conda, gsplat v1.0.0, requirements; LOM data and `build_vexp.py`; train, batch, re-score; pre-trained models);
    - reproduce: the index block, how to re-run, and the note that the results come from `v2.0`;
    - repository map, research practice, AI use, limitations, citation, acknowledgements and licence.
  - **The three `final_tables` blocks** were filled from `readme_blocks.md` by script. `final_tables.py --check_readme`: 3 of 3 equal.
  - **New figures** (`readme_media.py --figures`, CPU, light and dark SVG with text as paths):
    - **`method_*.svg`:** one training step, official against OneCurve-GS, with the shared 3DGS block.
    - **`curves_bike_*.svg`:** bike on the ±1 set, seed 0, every view's curve at step 10k, coloured by the applied gain u_k (the dataviz diverging pair). Luminance-GS's per-view curves rise with the gain; OneCurve-GS's are F slid by s_k, which lifts the darkened views more.
    - Both were rendered headless and looked at. Fixed after the first look: overlapping panel titles, and math typesetting for L_k and the losses.
  - **Licence and attribution** (agreed 2026-12-09):
    - root `LICENSE`, a copy of upstream's Apache-2.0 (sha256 equal);
    - `NOTICE`: upstream credit, the modified upstream files (`simple_trainer_ours.py`, `losses.py`, the two READMEs) and the dataset note;
    - a one-line "Modified for OneCurve-GS (2026)" comment at the top of `simple_trainer_ours.py` and `losses.py`. Both compile. Line numbers quoted in older plans now sit one line lower; they still resolve at `v2.0`;
    - `CITATION.cff`, with Luminance-GS, Aleth-NeRF and gsplat as references. It was not validated locally (no PyYAML; nothing was installed into the env); GitHub validates it on push.
  - **New docs:**
    - `docs/ai_assisted_workflow.md`: who did what, the workflow, the guardrails, the audit table, and what went wrong and was caught. Each item was checked against its log entry; two were corrected while writing: the A4 review had 11 findings, and the `long50k/` advice was given and reversed on 12-04;
    - `Implementation_guides/README.md`: milestone → plan → results → pre-registration → verdict;
    - `results/README.md`: roots, a run's folder and what git tracks, protected outputs;
    - `A3_results.md` and `A4plus_results.md`, with tables printed from their protected summaries.
  - **Doc fixes:**
    - `experiment_protocol.md`: a table of the M5–M7 roots, variants and analyses;
    - `A4_enhancer_target_plan.md`: its status line now records A4+ step 1 and the deferral;
    - `environment/system.md`: "GIFs" → WebP/MP4;
    - `Luminance-GS/README.md`: a pointer to the top-level README.
- **Checks (measured):**
  - 209 relative links in 12 Markdown files resolve. GitHub routes (`../../releases`, `../../tree/v2.0`) were checked by folder depth.
  - `--check_readme` passes.
  - Both edited upstream files compile.
- **Reproduce:** branch `main`, HEAD `0f890e7` plus the uncommitted changes of steps 7b and 7a. Figures: `python readme_media.py --figures` (from `examples/`).
- **Takeaway:** the repository now has a front page, a licence trail, a citation file and an index to every plan, result and run.
- **Next:**
  - **Bart:**
    - confirm the names (author in `NOTICE`, `CITATION.cff` and the README; the supervisors' full names);
    - push, then look at the page on GitHub: WebP animation, maths, the light/dark pictures, `CITATION.cff` validity;
    - optionally rename the repository, set the About text and topics, and upload `docs/assets/brand/onecurve-gs_social_1280x640.png` as the social preview.
  - **Step 8:** the `v2.0` Release (its link 404s until then) and the backup.

### 2026-12-10: M7 step 8: the `v2.0` Release staged and checked from a fresh clone; the backup set hashed

- **Rung / type:** M7 · setup (release and backup). No training: about 1 min of GPU for re-scoring.
  - Two new stdlib scripts; no existing code changed.
  - Bart committed step 7a before this step (HEAD `a003979`).
- **Why:** plan 7.4, step 8. The repository goes public with the 20 seed-0 checkpoints, and what GitHub does not hold needs a second copy before the report.
- **Pre-checks (measured):**
  - **The 20 files:** `ckpt_9999.pt` of official (`rung0/<scene>_baseline_seed0`), `detach`, `rung2` and `rung2id` × 5 scenes. 1,311,202,876 bytes in all, 8.4–220.9 MiB each.
  - **Contents:** each holds only `step` (9999) and `splats`, 8 float32 tensors.
    - A regex over each `data.pkl` finds no path, drive or name strings.
    - Each Gaussian count equals the run's recorded `num_GS`.
    - `torch.load(..., weights_only=True)` loads them in torch 1.13.1.
  - **This PC:** no `gh` CLI. No external drive attached: all six drive letters are internal SATA or NVMe disks.
- **What was done:**
  - **`examples/download_pretrained.py`** (new; sha256 `7730a5e40afd8f4b`).
    - Its `CKPTS` table pins the 20 sizes and sha256s.
    - A download goes to `.part` and is moved to `<run>/ckpts/ckpt_9999.pt` only if both match. A different file in place is replaced only with `--force`.
    - Modes: `--list`, `--verify`, `--check_release` (into memory, writes nothing), `--base_url` and `--stage` (maintainer).
    - Source: `github.com/bartkw12/Research-Project-Luminance-GS/releases/download/v2.0/`. GitHub redirects the URL if the repository is renamed.
  - **Staged** with `--stage ../../release_assets/v2.0`: the 20 renamed copies `<scene>_<variant>_seed0.pt` and `SHA256SUMS.txt` (21 files, 1,311,204,630 bytes). The folder is git-ignored (new `.gitignore` line).
  - **`docs/release_notes_v2.0.md`:** the Release text, covering:
    - the models and where each goes;
    - download, by script and by hand, the check and the viewer;
    - seed-0 scores from each run's `rescore/val_summary.json`;
    - what a file holds and `weights_only`;
    - the LOM citation and the licence.
  - **`examples/backup_untracked.py`** (new; sha256 `7a9844efa493b765`).
    - **`--manifest`:** every file in `git ls-files --others`, except older checkpoints (the highest step per `ckpts/` folder is kept), caches and `release_assets/`.
    - **`--copy DEST`:** a `git bundle --all`, then the files under `DEST/files/`, hashed on the way. It stops if the listing no longer matches the manifest.
    - **`--verify DEST`:** re-reads every file and writes `verify_<time>.txt`.
  - **Manifest made:** `archive/backup_manifest.csv` and `.json` (local), at HEAD `a003979`, in 18.6 min (58 MB/s on `I:`).
    - **In it:** 34,191 files, 65.11 GB: final checkpoints 53.82 GB (751 files), videos 2.47 GB, the other run files (diagnostics, renders, logs), data 0.30 GB, `archive/`, `examples_e8/`, `wei_drafts/` and the proposal PDF.
    - **Left out:** 738 older checkpoints (51.94 GB), 47 cache files, and `release_assets/` (1.31 GB).
  - **Docs:** README Quick start 5 (the script and the check); the IMPORTANT note (`main` adds two stdlib utilities); the repository map; the `results/README.md` row; CLAUDE.md's repository map.
- **Checks (measured):**
  - **On this PC:** `--verify` gives 20 ok, so the table has no typing error. `--stage` re-hashed every copy.
  - **Fresh clone** (scratchpad, HEAD `a003979` plus the script, data linked), with `--base_url file:///…/release_assets/v2.0/`:
    - **Downloads:** 4 files, then all 20, placed. A repeat skips them, `--verify` passes, and no `.part` is left.
    - **`--check_release --all`:** `SHA256SUMS.txt` equals the table, and 20 of 20 files match.
    - **`render_3d.py --score` on all 20 runs:** PASS, with |Δ PSNR| = |Δ bm PSNR| = 0 against each run's tracked `rescore/val_summary.json`.
    - **Failure paths:**
      - a changed file in place: `--verify` says DIFFERENT (exit 1); a download is refused without `--force` and replaces the file with it;
      - a corrupted mirror: FAIL, and nothing placed;
      - an unreachable URL: three tries, exit 1, nothing left behind.
    - **My slip:** the first corrupted-mirror test wrote 0x5A at byte 1000, which was already `Z` (torch's zip padding). The file was unchanged, and the test passed. Redone with a bit flip, it fails as it should.
  - **Backup** (`--only Luminance-GS/data/LOM_vexp/`, into the scratchpad, system Python 3.14):
    - **Happy path:** the bundle is 296 MB with 15 refs and verifies; 403 files copied; `--verify` PASS; a re-copy skips all 403.
    - **Failures caught:** a flipped byte and a deleted file give FAIL with both named; a new untracked file makes `--copy` refuse; a destination inside the repository is refused.
    - **Restore:** `git clone` of the bundle gives HEAD `a003979`, tags `v1.0` and `v2.0`, and all four branches.
  - **Cleanup:** the test folders were deleted, the clone's data junction first. The real `data/` still holds 3,200 files.
- **Reproduce:** branch `main`, HEAD `a003979` plus the uncommitted changes above. From `examples/`: `python download_pretrained.py --stage ../../release_assets/v2.0`; `python backup_untracked.py --manifest`.
- **Takeaway:** the Release is ready, and checked end to end: its 20 files reproduce every recorded seed-0 score exactly in a fresh clone. The backup set is defined and hashed; the copy waits for a destination.
- **Next (Bart):**
  - **The Release:**
    - commit and push;
    - publish it on GitHub: tag `v2.0`, the notes' title, the text from line 3, and the 21 files;
    - then `python download_pretrained.py --check_release --all` (a 1.3 GB download).
  - **The backup:**
    - choose a destination, ideally an external drive (`G:` and `H:` are internal);
    - `--copy DEST` (with `--force` if it lists only the newly committed files as removed), then `--verify DEST`;
    - *estimated* 35–45 min in all (copy about 20 min at `I:`'s read speed, verify 15–20 min), so on Bart's go-ahead.

### 2026-12-11: M7 step 8 done: the `v2.0` Release is published and checked; the repository is renamed; the backup is skipped

- **Rung / type:** M7 · setup (release) and decisions (Bart). No run.
- **Bart, 2026-12-10/11:**
  - published the `v2.0` Release on GitHub (published 2026-12-10T17:51:53Z; 21 files) and committed step 8 (`0241613`, `c3eb84c`);
  - renamed the repository to `bartkw12/OneCurve-GS`. GitHub redirects the old URLs;
  - **skipped the backup.** GitHub holds everything the report needs, plus the 20 main checkpoints. The rest, about 52.5 GB of other checkpoints, the videos and the per-run renders, stays only on `I:`. `backup_untracked.py` and the local manifest of 2026-12-10 (`archive/backup_manifest.*`) are kept, should a copy be wanted later. A later copy needs `--manifest` again, or `--force`;
  - kept everything under Apache-2.0. A separate licence for the checkpoints was considered and not taken: no licence can require academic citation, and the weights are trained on LOM, which states no licence.
- **What was done:**
  - **`download_pretrained.py`:** `REPO = "bartkw12/OneCurve-GS"`, a one-line change; sha256 now `25cc7c73d2cb6bf3`. The 2026-12-10 entry above names the old URL, which redirects.
  - **`docs/release_notes_v2.0.md`:** the licence bullet now reads "the code and the checkpoints are released under Apache-2.0 … If you use them, please cite this repository (`CITATION.cff`), Luminance-GS and LOM." Bart pastes the same line into the published Release text.
- **The light check (measured; Bart chose it over downloading all 1.3 GB):**
  - **GitHub's REST API for the release:** 21 files, each in state `uploaded`, no extra and none missing. Every file's size and GitHub-computed sha256 digest equal `download_pretrained.py`'s table; `SHA256SUMS.txt` equals the staged file.
  - **`download_pretrained.py --check_release --scenes sofa --models rung2id`**, from the new repository name: `SHA256SUMS.txt` (20 entries) equals the table, and `sofa_rung2id_seed0.pt` (9,984,675 bytes) matches its sha256. 2 of 2 ok.
- **Takeaway:** the published files are byte-identical to the ones re-scored exactly in the fresh clone on 2026-12-10. Step 8 is done, and M7 has no open step.
- **Next (Bart):**
  - paste the licence line into the Release text on GitHub;
  - optionally run `git remote set-url origin https://github.com/bartkw12/OneCurve-GS.git`;
  - set the About text and topics;
  - at submission (18 Dec), tag `v3.0` with a Release carrying the report PDF.

### 2026-12-13: M8 step 0: the report figures and tables plan checked against the code; 27 findings, Bart's answers, 4 decisions

- **Rung / type:** M8 (report) · review and decision. Read-only; no run, no code change.
- **Why:** step 0 of `Implementation_guides/M8_figures_plan.md` (print-ready figures and tables for the report, made by new scripts into new folders). Every data source, loader and claim is checked before any code.
- **What was done:** read the plan's sources and code paths. Built the official curve modules on the CPU to count their parameters. Fetched arXiv 2504.01503v2 (HTML; the PDF is over the fetch limit) to check the plan's transcription of the paper's tables. The full list is in the plan's new section 12.
- **Reproduce:** branch `main`, commit `828593a` (clean `examples/`).
- **Results (measured):**
  - **Confirmed:**
    - T1's ± is the sd over the three per-seed five-scene means.
    - Official curve parameters: 255 + 143,743 (bias network) + 111,235 (shape network) = 255,233, plus 5 per view.
    - The loss is `L_low + 0.5·L_enh + L_spa + 10·L_curve` (`simple_trainer_ours.py:831`).
    - T2: 42 readings, 16 confirmatory; 15 of 22 predictions matched. 675 indexed runs.
    - The oracle and enhfit summaries hold every value F17 and F18 plot, so no refit.
    - PC1 99.27–99.77%, |r| 0.976–1.000.
    - All 24 rows of the plan's `paper_reported.csv` match arXiv v2. Page numbers are unconfirmed.
  - **Rule 8 discrepancies (the code wins):**
    - The exposure-aware dark branch belongs to the `*exp` variants only, not to the varying sets: every core run uses the shared branch.
    - The dark render is the per-Gaussian affine c·k + b of the SH colors (`repo_vs_paper.md` #1). Only 10·L_curve trains θ, s and ρ.
    - The test split is `transforms_test.json` (21 views). `transforms_val.json`, named in the plan, is never read.
    - Bike's Rung 0.5 example (view 29) is a training view, the middle one by Rung 0's fixed rule.
    - The pseudo-target hue metric ranks official (21.5°) below `detach` and `rung2id` on bike, and the protocol calls it unreliable on desaturated renders.
  - **Doc inconsistency:** `CLAUDE.md` and `Rung0.5_results.md` line 139 say detaching the curve explains "85–100%" of the detach gain where it is real. Sofa's share is 129% (`Rung0.5_results.md` Q3). The report will say "85–129% (90% pooled)". Old entries and protected docs are unchanged.
  - **GPU-hours:** the 94.7 h total includes two sleep-interrupted runs. Without them it is about 81.6 h.
- **Bart's answers (plan section 11):**
  - code names in legends;
  - all 24 body figures and every table;
  - bike as the teaser;
  - track every output in git;
  - `tables_word.html`, no `python-docx`.
- **Decisions (approved defaults):**
  - D1: `paper_reported.csv`'s `checked` cites the HTML check.
  - D2: both GPU-hour numbers, computed.
  - D3: `rung0_diag` drops the monotone-fit column (no row with quadratic knots).
  - D4: the I–XI section map goes in `report_style.py`. `docs/report_outline.md`'s 0–9 numbering is superseded.
- **Takeaway:** the plan's data sources hold. The training-step diagram (Fig. 9) and the `datasets` table needed corrections before drawing.
- **Next:** M8 step 1, the pilot: `report_style.py`, Fig. 16 `dose`, Table XII `main` and `report/paper_reported.csv`. Then Bart looks at the style.

### 2026-12-13: M8 step 1 pilot: the print style, Fig. 16 `dose`, Table XII `main` and `paper_reported.csv`; every check passes

- **Rung / type:** M8 (report) · new code and outputs. CPU only; no training; no existing script changed.
- **Why:** plan step 1. Fix the look on one figure and one table, with the full check machinery, before the batches.
- **What was done:**
  - **New scripts** in `Luminance-GS/examples/`:
    - `report_style.py`: sizes, the RC settings (Arial, mathtext in Arial, white, TrueType), the palette and `model_style()`, the glossary (with `frozenbasis` and `detachcurve`), the I–XI section map, the spelling map, the `Numbers` registry, and checks C1, C3–C5 and C8.
    - `report_captions.py`: the words, with no typed numbers.
    - `report_print_figures.py`: all 24 `FIGURES`; only `dose` is built.
    - `report_tables.py`: all 24 `TABLES` plus 13 appendix keys; only `main` is built.
    - The 40 existing scripts are byte-identical (sha256 before and after).
  - **`report/paper_reported.csv`:** the plan's 24 rows, plus [1]'s Table 1 means (12 rows), plus a `printed_as` column.
    - arXiv 2504.01503v2's PDF was downloaded to the scratchpad (13.9 MB) and its page text extracted with a stdlib parser. All 36 rows match it.
    - Pages confirmed: Table 1 on p. 6, Tables 6 and 7 on p. 14.
    - `checked` reads "Claude 2026-12-13 from arXiv v2 PDF text". This updates D1, which cited the HTML.
  - **Outputs:**
    - `results/final_figures/print/`: `body/16_dose.pdf` and `.png`, `parts/dose.json`, `captions.md`, `figures.tex`, `contact_sheet.pdf`, `manifest.json`, `checks.json`.
    - `results/report_tables/`: `body/12_main.{tex,html,csv,md}`, `parts/main.json`, `tables.tex`, `tables_preamble.tex`, `tables_word.html`, `table_captions.md`, `manifest.json`, `checks.json`.
- **Reproduce:** branch `main` at `828593a` plus the new, uncommitted files. From `Luminance-GS/examples` with the `luminancegs` env:
  - `python report_print_figures.py --only dose`
  - `python report_tables.py --only main`
  - `python report_tables.py --selftest`
  - Each takes a few seconds.
- **Results (measured):**
  - **C1:** pass. The 706 files in the protected folders are unchanged (size and mtime, before and after), and every input's sha256 is in the manifests.
  - **C2:** 138 comparisons with T1 and `vexp2/summary`, max |Δ| 0.
  - **C3:** every number in the words comes from a registered source.
  - **C4:** 6.5 × 2.7 in, smallest text 8 pt, nothing outside the figure.
  - **C5:** ArialMT and Arial-BoldMT embedded as TrueType, no Type 3.
  - **C6 and C15:** no British spelling.
  - **C7:** two builds are byte-identical, for both the figure and the table.
  - **C9 and C16:** pass.
  - **C11:** 304 comparisons, none differing: 210 numbers (max |Δ| 0) and 94 printed cells equal to `T1.csv`. `--selftest` moves one value by 1e-6, and C11 then fails, as it must.
  - **C12:** pass. 36 rows; the two five-scene means agree; Table 1's 12 means equal Table 6's.
  - **C14:** 423.9 pt with the 10% margin, against 468 pt (an estimate: no `pdflatex` here).
  - **C17:** pass.
  - Fig. 16's caption is 107 words. C10: Claude viewed the PNG at print size and widened the panel (b) dodge after looking.
  - **New talking-point number:** on LOM, `detach`, `rung2` and `rung2id` against the official code, pooled bm PSNR, paired: +1.24 to +1.67 dB, each at least 5.3× seed noise (`rung2_ablation.effect`).
- **Deviations from the plan:**
  1. **Palette:**
     - The non-model gray `#7f7f7f` is replaced by dark red `#b2182b`. Teal against gray failed the normal-vision floor (ΔE 12.5; deuteranopia 3.3).
     - With the core four as well, official against purple has CVD ΔE 3.5, and `rung2id` against dark red has normal-vision ΔE 13.2.
     - A search over 53 candidate colors found no set of four that clears the floors against all four core colors (best CVD 10.4, all near black).
     - So C8 is scoped: core pairs (min normal 18.7, CVD 17.2) and non-model pairs (19.3, 13.3) must pass, and cross pairs are reported. A per-figure check fails any legend that mixes the two groups.
     - Warnings:
       - contrast on white: `detach` 2.53 and `rung2` 2.06;
       - core grayscale ΔL as low as 6.8 (light blue against light orange).
       - Markers, line styles, legends and tables carry both.
  2. **C1** uses a size-and-mtime snapshot of the protected files instead of hashing all of them (817 MB on the HDD), plus the sha256 of every input read.
  3. **`paper_reported.csv`** adds `printed_as` and Table 1's rows, for the plan's "the means equal Table 1" check.
  4. **C3 method:** the digits left after removing the registered numbers, the structural strings (for example "seeds 0–2", "±2", "8-bit", "3DGS"), code spans, IDs and placeholders.
  5. **Sections IX and XI** read "pending (Bart)": the plan does not name them.
  6. **Not verified:** plan 7.2 says `\footnotesize` is 8 pt in an 11 pt IEEEtran document (there is no TeX here). C14 is estimated at 8 pt, as in Word.
- **Paper inconsistency (measured, from the PDF text):** in [1]'s own tables, some printed means differ from the average of their per-scene values:
  - Table 6: 3DGS + Z-DCE PSNR 13.64 against 13.68; 3DGS + SCI PSNR 15.22 against 16.43; NeRCo + 3DGS LPIPS 0.345 against 0.377.
  - Table 7: 3DGS + MSEC LPIPS 0.382 against 0.383; 3DGS + MSLT PSNR 20.39 against 20.47, and LPIPS 0.345 against 0.325.
  - The Luminance-GS rows are consistent.
  - This affects only the optional `related_reported` table, which prints means as reported; its note will say so.
- **Takeaway:** the pipeline works end to end on one figure and one table, with every automatic check passing. The look is ready for Bart's review.
- **Next:**
  - Bart looks at Fig. 16 (PNG and PDF), Table XII in Word (from `tables_word.html`) and the two captions files.
  - Then batch A with batch TA.

### 2026-12-13: M8 step 2: batch A (Figs. 13–22) and batch TA (Tables XIII–XXI); every check passes

- **Rung / type:** M8 (report) · new code and outputs. CPU only; no training. The 40 pre-existing `examples/` scripts are byte-identical (sha256 against the pre-M8 snapshot).
- **Why:** plan step 2, after Bart approved the pilot's look ("The look is fine, go ahead with batch A and TA").
- **What was done:**
  - **Figures** (`report_print_figures.py`): `params_quality`, `h1_lom`, `h2_2x2`, `dose`, `hue_bike`, `rung3_decomp`, `rung3_contrast`, `stills_bike`, `gaussians` and `scorecard`, each with its words in `report_captions.py`.
  - **Tables** (`report_tables.py`): `scorecard`, `h1_checks`, `budget50k`, `h2_scenes`, `ablations`, `color_variants`, `hue`, `rung3` and `overexp` (XIII–XXI), with their words in `report_captions.TABLE_TEXT`.
  - **New table machinery:** wrapped columns, inline code in group rows, and the decimals check ignoring "(…×)". C13 now checks every printed verdict against T2, and C17 every code name in the cells, group rows and notes.
- **Reproduce:** branch `main`, commit `0ebfba9` plus uncommitted changes to `report_captions.py`, `report_print_figures.py`, `report_style.py` and `report_tables.py`. From `Luminance-GS/examples`, run `python report_print_figures.py --batch A` (about 30–50 s; loads five checkpoints on the CPU), `python report_tables.py --batch TA` and `python report_tables.py --selftest`.
- **Results (measured):**
  - **Figures:** C2 made 2,972 comparisons with the summaries (2,318 numbers, max |Δ| 5.6e-17; 654 printed values), and none differ. C1, C3–C9 pass; the smallest text is 8 pt; captions run 75–110 words.
  - **Tables:** C11 made 959 comparisons (576 numbers, max |Δ| 5.6e-17; 383 printed cells against the protected CSVs), and none differ. C13 checked 28 verdicts, and none differ. C1, C3, C12, C14–C17 pass. `--selftest` makes C11 fail, as it must.
  - **C10 (Claude looked at every PNG):**
    - Legends with markers only get `handlelength` 1.0 (`MARKER_LEGEND`).
    - Fig. 19: the `rung2id` legend now sits right under the non-model legend.
    - Fig. 22 labels only ±2, ±10 and ±40; ±5 and ±20 keep their grid lines.
    - Fig. 21: the panel is light gray `#e3e3e3`. On white, the pale Gaussians (chair's and sofa's walls) vanished; a dark panel would hide the black cameras.
- **Deviations from the plan:**
  1. **Fig. 20** puts PSNR under the top row and bm PSNR under the bottom row.
  2. **`scorecard`** merges "Logged prediction" and "Matched" into one column, for width.
  3. **`h1_checks`** adds the optional post hoc panel (c) from `rung2/summary_headstart_seeds012`. That summary has no raw PSNR, which a footnote says.
  4. **`ablations` and `color_variants`** group rows by change, with the reading in the group row, for width. The E5 overexposure row is footnoted as exploratory.
  5. **`rung3`** uses four columns, with each verdict in its reading's label.
- **Code finding:** in matplotlib 3.9, `savefig` restores a figure's layout engine afterwards. Restoring `None` re-reads the RC, which turns constrained layout on, so the PNG save after the PDF save warned on the hand-laid photo figures. Those figures now pin a `PlaceHolderLayoutEngine` (`fixed_figure`).
- **Notes for the text (measured):**
  - `h2_scenes`' pooled ±1 value is the plain `rung2` − `detach` difference, +2.09 dB, not H2's 2×2 main effect, +2.11 dB; the table note says so.
  - One leak cell is negative: sofa `rung2` −0.003 (`R5a_leak.csv`, mean over seeds).
- **Takeaway:** batches A and TA are done, with every automatic check passing.
- **Next:**
  - Bart looks at Figs. 13–22 and Tables XIII–XXI.
  - The stills' "What to point at" bullet is still pending for Bart.
  - Then batches B and TB.

### 2026-12-13: M8 step 3: batch B (Figs. 9–12) and batch TB (Tables VI–XI)

- **Rung / type:** M8 (report) · new code and outputs. CPU only; no training. The 40 pre-existing `examples/` scripts are byte-identical (sha256 against the pre-M8 snapshot).
- **Why:** plan step 3; Bart: "go ahead with batch B and TB".
- **What was done:**
  - **Figures** (`report_print_figures.py`): `training_step` (Fig. 9, one training step: which loss trains what), `curves_bike` (Fig. 10, bike ±1: official per-view curves against `rung2id`'s one F plus s_k), `vexp_examples` (Fig. 11, six bike views on LOM, ±1 and ±2, by `build_vexp.save_preview`'s rule) and `roadmap` (Fig. 12, 19 nodes, every T2 reading and index row placed once, in time order).
  - **Tables** (`report_tables.py`): `params`, `variants`, `hypotheses`, `datasets`, `training` and `index` (VI–XI). Every value is parsed from the code (`Config` defaults, the loss line, `rung2` constants, modules built on the CPU), the data (transforms, manifests) or the summaries, and is checked against `cfg.json`, T1 and `rung2_state.json`. No number is typed in by hand.
  - `RTable.note_lines` now resolves placeholders in notes. So `13_scorecard` and `20_rung3` change by one line each (`[[tab:hypotheses]]` → "Table VIII", `[[tab:scorecard]]` → "Table XIII"). Nothing else changed.
- **Reproduce:** branch `main`, commit `c77cad6` plus uncommitted changes to `report_captions.py`, `report_print_figures.py` and `report_tables.py`. From `Luminance-GS/examples`: `python report_print_figures.py --batch B` (about 25 s), `python report_tables.py` and `python report_tables.py --selftest`.
- **Results (measured):**
  - **Figures:** C2 made 22 comparisons with the summaries (max |Δ| 5.6e-17), and none differ. C1 and C9 pass. The smallest text is 8 pt, except the roadmap's chips at 7.5 pt (C4's floor is 7). Captions run 85–101 words. 14 of 24 figures are assembled.
  - **Tables:** C11 made 1,012 comparisons (604 numbers, max |Δ| 5.6e-17), and none differ. C13 checked 28 verdicts, and none differ. C12 checked 36 rows and passes; C1 and C14–C17 pass. 16 of 37 tables are assembled. `--selftest` makes C11 fail, as it must.
  - **Fig. 10:** official 255,413 curve parameters against `rung2id`'s 69 on bike ±1, both checked against T1.
  - **Fig. 12:** the roadmap's totals are 675 runs in the index, 81.6 GPU-h (94.7 h as logged, with the two sleep-interrupted runs), plus 9 reproduction runs read from `results/reproduction/`.
- **C10 (Claude looked at every PNG):**
  - Fig. 9 was laid out again: the orange arrow is off the text, "trains" sits between the boxes, and "stop-gradient" moved in from the edge.
  - Fig. 10's legend is at center right, off the curves.
  - Fig. 12: the question column is at x 1.82 and wraps at 27 characters, with runs as bare numbers. The arrows are explicit elbow lines (matplotlib's "arc" arms overlapped), and M6's question is "Rung 3: two local zone curves". It fits in 8 in with a line height of 0.142.
- **Rule 8 / notes:**
  - The trainer writes `max_steps` as `10_000`, and `sh_degree` matches twice in the trainer, so it is not in the default check.
  - `over_exp`'s file names are `.jpg` where `low/` has `.JPG`; they are compared case-insensitively.
  - The `hypotheses` table gives no verdicts. Its decision rules are paraphrases: each must contain a phrase from its source, but **Bart should check the wording**. H1, H1b and H1-over show their metric as "bm PSNR, SSIM and LPIPS per decision scene" (`HYP_METRIC`), not T2's metric cell, which gives the outcome away. Old H3's date comes from the log (2026-10-23).
- **Takeaway:** batches B and TB are done, with every automatic check passing.
- **Next:**
  - Bart looks at Figs. 9–12 and Tables VI–XI, and checks the `hypotheses` rule wording.
  - The stills' "What to point at" bullet is still pending.
  - Then batches C and TC.

### 2026-12-13: M8 step 4: batch C (Figs. 3–8) and batch TC (Tables II–V)

- **Rung / type:** M8 (report) · new code and outputs. CPU only; no training. The 40 pre-existing `examples/` scripts are byte-identical (sha256 against the pre-M8 snapshot).
- **Why:** plan step 4; Bart: "go ahead with batch C and TC". Bart will write the stills' "What to point at" bullet himself at the end.
- **What was done:**
  - **Figures** (`report_print_figures.py`):
    - `method_overview` (Fig. 3): the README diagram redrawn; the counts are computed, from the modules built on the CPU and from T1.
    - `official_curves` (Fig. 4): F01, the five scenes at seed 0.
    - `pc1_brightness` (Fig. 5): `rung0_analyze`'s PCA, plus the sign and the RMS scaling.
    - `rung05_effects` (Fig. 6): the factorial effects, recomputed with `rung05_analyze.effects`, unchanged.
    - `hue_flip` (Fig. 7): all four Rung 0.5 cells on bike's training view 29.
    - `m1_varying` (Fig. 8).
  - **Tables** (`report_tables.py`): `diffs_key` (II, parsed from `docs/repo_vs_paper.md`), `reproduction` (III, `paper_reported.csv` against T1), `rung0_diag` (IV) and `rung05_shares` (V). The words for all of these are in `report_captions.py`.
- **Reproduce:** branch `main`, commit `5be8190` plus uncommitted changes to `report_captions.py`, `report_print_figures.py` and `report_tables.py`. From `Luminance-GS/examples`, run `python report_print_figures.py --batch C` (about 27 s), `python report_tables.py` and `python report_tables.py --selftest`.
- **Results (measured):**
  - **Figures:** C2 made 696 comparisons, and none differ. C1 and C9 pass; the smallest text is 8 pt; captions run 76–94 words. 20 of 24 figures are assembled.
  - **Tables:** C11 made 1,233 comparisons (762 numbers, max |Δ| 5.6e-17), and none differ. C13 checked 28 verdicts, and none differ. C12 passes; C1 and C14–C17 pass. 20 of 37 tables are assembled. `--selftest` makes C11 fail, as it must.
  - **Checks inside the builders:**
    - Fig. 5's stop check passes: PC1 share 99.3–99.8% and r from +0.98 to +1.00 over all 15 baseline runs, every r positive.
    - Fig. 7: view 29 is the middle training view; the input and GT columns are byte-identical across the four strips.
    - Table IV reproduces `rung0/summary/numbers.json` exactly.
- **Notes for the text (measured):**
  - **Table III, the official code:** low light, mean raw PSNR 18.47 dB against the paper's 18.34 (LPIPS 0.294 in both). Per scene, ours minus the paper's runs from −3.27 to +3.10 dB. Overexposure: 20.12 against 20.71.
  - **Fig. 8:** official loses −2.68 dB pooled bm PSNR from LOM to ±1 (−8.2×), `detach` −2.22 (−4.3×). Bike's official change is −0.21 (−1.5×), within noise.
  - **Table V:** sofa's LPIPS curve share is 210%. Bike's basis-first share rounds to 0 (printed "0", not "−0").
- **Rule 8 / corrections:**
  - **Fig. 3:** the README's `method_diagram` says "its target is detached" for both rows. In the official code the pseudo-target is attached (`repo_vs_paper.md` #13). The print version says so, and its caption notes the correction.
  - **Fig. 4:** the global curve on its own is not monotone in any scene at seed 0 (checked: it has decreasing steps in every scene). The monotonicity claims are about the per-view curves the code applies; the caption and limits say so.
  - **Fig. 6 and Table V:** bike's hue error rises by +10.3° with `detach` (curve effect +11.2°), although Fig. 7 shows the red-wheel flip removed. The caption explains this with plan finding 8: the metric is unreliable on desaturated renders.
- **C10 (Claude looked at every PNG):**
  - Fig. 3 was tightened to 2.72 in tall.
  - Fig. 4 draws the official curves in non-model colors, with the per-view curves in a light-blue tint `#9db4d4`, so no legend mixes the two color sets (C8).
  - Fig. 5's colorbar sits inside panel (a).
  - Fig. 8 offsets LOM and ±1 sideways, joined by a slanted line, so the error bars stay readable.
  - Table IV prints the negative mass to 2 decimals, so bike's single step (0.05/255) is not "0.0".
- **Takeaway:** batches C and TC are done, with every automatic check passing.
- **Next:**
  - Bart looks at Figs. 3–8 and Tables II–V.
  - Then batches D and TD (teaser, background, oracle and enhancer pilot; related work, oracle, enhancers, E10).

### 2026-12-13: M8 step 5: batch D (Figs. 1, 2, 23, 24) and batch TD (Tables I, XXII–XXIV)

- **Rung / type:** M8 (report figures and tables) · code. CPU only, no training.
- **Why:** Bart asked for batches D and TD: the teaser, the background sketch, the oracle and enhancer-pilot figures; [1]'s reported results, the oracle budget, the enhancer targets and E10.
- **What was done:** four figure builders in `report_print_figures.py` (`fig_teaser`, `fig_background`, `fig_oracle`, `fig_enhancer_pilot`, with the helpers `strip_panel` and `scene_legend`), four table builders in `report_tables.py` (`tab_related_reported`, `tab_oracle`, `tab_enhancers`, `tab_e10`), their words in `report_captions.py`. Figs. 23 and 24 are re-plotted from the protected `numbers.json` files; no refit.
- **Reproduce:** branch `main`, commit `92525c9` plus uncommitted changes to the three M8 scripts; from `Luminance-GS/examples`: `python report_print_figures.py --batch D`, `python report_tables.py`, `python report_tables.py --selftest`.
- **Results (measured):**
  - **Figures:** C2 made 556 comparisons (T4a, A3's gaps, A4's Q1–Q3 and S1 recomputed from the bm tables, `summary` against `summary_more`, T2's E10 effects), and none differ. C1 and C9 pass; the smallest text is 8 pt. All 24 body figures are now assembled.
  - **Tables:** C11 made 1,474 comparisons (867 numbers), and none differ; C13 checked 43 verdicts, and none differ; C12, C1, C14–C16 pass. 24 of 37 tables are assembled (every body table). `--selftest` makes C11 fail, as it must.
  - **The 40 original `examples/*.py`:** sha256 unchanged.
- **Notes for the text (measured):**
  - **Fig. 1 (bike, seed 0, first test view):** `official` PSNR 17.88 / bm 18.95 dB, `rung2id` 15.90 / 20.53; 255,413 curve parameters against 69 (both checked against T1).
  - **Fig. 2:** training view 29 (Rung 0's fixed rule), s_k = +0.14; panel (a) runs to 0.15, the level below which 99.9% of bike's training values lie. `curve_adj` equals F(min(1, 2^(s_k) x)) recomputed with `rung2.interp` to 4.5e-8.
  - **Fig. 23 (b):** among LOM's six enhancers, MBLLEN's raw output scores highest pooled (25.30 dB bm), above `rung2id`'s own targets (24.31), as Zero-DCE's does (25.18).
- **Corrections caught (rule 5):** my first draft of Table XXII's note called the `actual` row "seed 0". `oracle_budget.py` (and `enhancer_fit.py`) score `rung2id`'s final pseudo-targets as the mean over seeds 0–2; the note and both captions now say so.
- **Choices (C10, Claude looked at every PNG):**
  - Figs. 23 and 24 show scenes as gray markers, one shape each, and pooled values as black bars, with the values in a row along each panel's top. A legend never mixes core-model and non-model colors (C8), and no series needs more than the four non-model colors. The two panels share one y range.
  - Fig. 2 (a) stops at the 99.9% level, not at the highest level used (0.42), so the steep part is readable.
  - Table I's approach column follows [1]'s naming ("A + 3DGS" = photos first). AME-NeRF's asterisk is described only as [1]'s mark.
  - In Table XXIV the comparison column wraps, and the first column is headed "ID", to fit 468 pt.
- **Takeaway:** batches D and TD are done, and every automatic check passes. Every body figure and table is built.
- **Next:** Bart looks at Figs. 1, 2, 23, 24 and Tables I, XXII–XXIV. Then batch E/TE (appendix) and steps 7–8. Bart fills in the stills' "What to point at" bullet.

### 2026-12-14: M8 step 6: batch E (Figs. 25–36) and batch TE (appendix Tables XXV–XXXVII)

- **Rung / type:** M8 · code (CPU only, no training, no new experiment)
- **Why:** `M8_figures_plan.md` batch E (the appendix figures) and TE (the appendix tables), on Bart's go-ahead ("batch E and TE").
- **What was done:**
  - Figs. 25–36 (`appendix/`): Rung 0.5 on all 7 metrics, the paired leak per scene, s_k recovery at ±1/±2, sofa's curves, E9 per scene, per-scene stills (buu, chair, sofa, bike, shrub) and the two keyframe sheets. The optional Rung 3 zone-curves figure was not built (only if Bart wants it).
  - Tables XXV–XXXVII (`appendix/`): `diffs_full`, `variants_flags`, `main_scenes`, `main_no_shrub`, `scorecard_full_a`/`_b`, `t3t4_rest` (T3b in full), `dose_scenes`, `rung05_factorial`, `hyper_full`, `environment`, `release`, `prereg`. Long tables (`main_scenes`, both scorecards, `hyper_full`) are LaTeX `longtable`s (`RTable(long=True)`); `Col(ident=True)` exempts identifier columns from C17.
  - C10 look at all 12 PNGs. One fix: Fig. 25's long y labels now read "effect on" + a line break, as the others do.
- **Reproduce:** from `Luminance-GS/examples`, `report_print_figures.py` and `report_tables.py` (full runs); `--appendix` / `--batch TE` build only the new ones. Code uncommitted (`report_print_figures.py`, `report_tables.py`, `report_captions.py`) on top of `bf2f3dc`.
- **Results (source: `results/final_figures/print/checks.json`, `results/report_tables/checks.json`):**
  - Figures: C2 5,238 comparisons, max |Δ| 3.3e-16, 0 differ; C1 and C9 pass; min text 8 pt; 36 of 36 assembled.
  - Tables: C11 4,309 comparisons (1,675 numbers, max |Δ| 5.6e-17), 0 differ; C12 pass; C13 91 verdicts, 0 differ; C1 and C16 pass; 37 of 37 assembled. `--selftest` fails C11 as it must.
  - The 40 original `examples/*.py` are byte-identical (sha256).
  - `prereg` (git log -S, read-only): 14 of the 16 confirmatory rules were committed before their first run. **E5 and E5 adopt are the exception as T2 cites them** (log entry committed 2026-11-26 11:48, E5's first run started 2026-11-25 13:53), but the same rules are in `E5_luminance_plan.md` section 4, committed 2026-11-25 13:25 (`64aa846`), before that run. The table shows both and says so (footnote b). A commit dates the commit, not the writing.
  - `hyper_full`: 73 `Config` fields. The fields added after M3 (`rung2_color`, `rung3_*`) are absent from all four main models' saved configs; the table footnotes this.
- **Takeaway:** all figures and tables are built and check clean. *Inferred:* the E5 order is sound on the plan file; T2's pointer to the log entry is the later of the two commits, so the report should cite the plan.
- **Next:** Bart's review; the stills' "What to point at" bullet (his); step 7 onward. Proposed commit: "M8 step 6: batch E (Figs. 25–36) and batch TE (Tables XXV–XXXVII); every check passes".

### 2026-12-14: M8 step 7: Bart's E5 citation, the zone-curves figure (Fig. 30), Nomenclature, and the look at every table

- **Rung / type:** M8 · decision + code (CPU only, no training, no new experiment)
- **Why:** Bart's answers to step 6 (2026-12-14): cite the plan for E5, build the Rung 3 zone-curves figure, his reading of the bike stills; then step 7 (`M8_figures_plan.md` section 8: finish the words, run every check, look at every PNG and table).
- **Decision (Bart, 2026-12-14):** the report cites `E5_luminance_plan.md` section 4 (2026-11-25, commit `64aa846`) for E5 and E5 adopt, not the log entry T2 names (step 6 entry). T2 is protected and unchanged. In `report_tables.py` `PREREG_CITE` overrides only those two readings; `hypotheses`, `prereg` and `scorecard_full_b` footnote that T2 cites the later log entry; `prereg` checks the cited date against the plan commit's day.
- **What was done:**
  - Fig. 30 `zone_curves` (App. D, batch E): LOM, seed 0, step 10k, one row per scene. (a) `rung3`'s F_sh/F_lit against `rung2id`'s F; (b) `rung3b` and `rung3bt` (tied); (c) the middle training view's zone targets (M6's, anchored, and `rung2id`'s global target). Data from each run's `curves_step10000.npz`. C2 (stop if not): npz curves = `rung2_state.json` (max |Δ| 0); anchored targets = M6's raised to the stored β (≤ 3e-8); views, s_init and zone shares equal across arms; `rung3bt`'s two curves identical. (a)/(b) show gained levels ≤ 0.3, where the curves differ (above it they differ by at most the registered spread). The appendix figures after it moved up one (31–37).
  - Measured for the caption: largest F_lit − F_sh gap per scene `rung3` 0.17–0.39, `rung3b` 0.03–0.16; anchoring exponents β > 1 for every shadow zone and < 1 for every lit zone (every view, every scene). *Inferred:* anchoring pulls the two curves back toward one global curve.
  - Bart's "What to point at" text for the bike stills, edited, is in `fig_stills_bike`.
  - `table_captions.md`: the Nomenclature list (symbols, losses, abbreviations, each with its section; bm PSNR and sd say "pending (Bart)", since no figure or table fixes their section); the LaTeX note that the four `longtable`s need one-column mode.
  - Look at all 37 tables in `tables_word.html` (headless Edge, one page per table; no PDF renderer or TeX here, so `table_test.pdf` is skipped). Measured in the browser: every table ≤ 6.5 in, no clipped cells. Two fixes: body cells are top-aligned (tall rows had their ID at the bottom), and a code span never breaks inside a `--flag value` group (Table XXVI broke flags at hyphens).
  - `report_print_figures.py` now removes copies left by a renumbering once every figure is current (14 stale appendix files removed this time; sha256 equal to their renumbered copies).
- **Reproduce:** from `Luminance-GS/examples`, `report_print_figures.py --appendix`, `report_print_figures.py`, `report_tables.py`, `report_tables.py --selftest`. Code uncommitted (`report_print_figures.py`, `report_tables.py`, `report_captions.py`) on top of `e960506`.
- **Results (source: `results/final_figures/print/checks.json`, `results/report_tables/checks.json`):**
  - Figures: C2 5,348 comparisons (max |Δ| 3.3e-16), 0 differ; C1 and C9 pass; min text 8 pt; 37 of 37 assembled.
  - Tables: C11 4,309 comparisons (max |Δ| 5.6e-17), 0 differ; C12 pass; C13 91 verdicts, 0 differ; C1 and C16 pass; 37 of 37. `--selftest` fails C11 as it must.
  - The 40 original `examples/*.py` are byte-identical (sha256).
- **Takeaway:** every figure and table is built, current and checked; no unresolved placeholder is left. Still Bart's: sections IX and XI in `report_style.SECTIONS`, and the bm PSNR/sd sections in the Nomenclature.
- **Next:** Bart's review, then step 8 (wrap-up, CLAUDE.md status, protect the folders). Proposed commit: "M8 step 7: E5 cites its plan, zone-curves figure, Nomenclature, table layout fixes".

### 2026-12-14: M9 G1: table-note noise wording, Table XIV's buu SSIM, `brown2007panorama`, the guides' hand-off map

- **Rung / type:** M9 · code + decision (report tables and references; CPU only, no training, no new experiment)
- **Why:** Bart's answers to the G1 (Results VII-A to VII-D) guide's open questions (PDF, 2026-12-14): answer 1, "implement the suggested fix" (the noise wording); answer 9, Table XIV's buu SSIM "−2.0×" with no † (two decimals or a note, either); answer 16, add the Brown and Lowe citation.
- **What was done:**
  - **Note wording (answer 1; edited in the G1 thread, rebuilt here).** `report_captions.EFFECT_NOTE` and Table VIII's (`hypotheses`) note said the × noise is "the paired spread over the seeds". The code computes the square root of the mean of the two arms' seed variances (`vexp_analyze.paired`, used by `rung2_ablation.effect`); the effect itself is paired by seed. New wording: "the square root of the mean of the arms' seed variances, effects paired by seed". Example, H1 bike bm PSNR (`results/rung2/summary/numbers.json`, R1; per-seed cells `R1_H1_lom_cells.csv`): arm sds 0.048 (`detach`) and 0.033 (`rung2`) give noise 0.041 dB, so −0.155 dB is −3.8×; the paired sd (0.078) would give −2.0×. No number or verdict changes: only the definition was wrong.
  - **Table XIV, buu SSIM (answer 9).** Two decimals chosen: the cell becomes "−0.0071 (−1.96×)", x_noise −1.958 read from R1 (`real` false, so the check is met, as before). `report_tables.near_threshold` flags any H1-rule check on the worse side, within 2× noise, whose one-decimal × reads as 2.0, and `eff_near` prints it to two decimals; only buu's SSIM in panel (a) qualifies. Table XIV's note adds one sentence (shown only when such a cell exists). `tab_overexp` (Table XXI) uses the same panels and stops if one appears there, since its note lacks the sentence (none does).
  - **`report/references.bib`:** `brown2007panorama` (Brown and Lowe, "Automatic Panoramic Image Stitching using Invariant Features", IJCV 74(1):59–73, 2007, DOI 10.1007/s11263-006-0002-3), checked on Springer by the G1 thread, for VII-C's gain-compensation remark (answer 16).
  - **`docs/report_guides/handoffs.md`** (new, written by the G1 thread): the map of what each writing guide G1–G9 provides and needs, with Bart's cross-guide decisions D1–D15 of 2026-12-14. Not edited here.
- **Reproduce:** from `Luminance-GS/examples`, `report_tables.py`, then `report_tables.py --selftest`. Branch `main`, commit `eafc5bd` plus uncommitted `report_tables.py` and `report_captions.py`.
- **Results (source: `results/report_tables/checks.json`; the build's output):**
  - C11 4,309 comparisons (1,675 numbers, max |Δ| 5.6e-17), 0 differ; C12 pass; C13 91 verdicts, 0 differ; C1 (706 protected files) and C16 pass; every table's C3, C7, C14, C15 and C17 pass; 37 of 37 assembled. `--selftest` fails C11 as it must and writes nothing.
  - Against a copy of `results/report_tables/` taken before the build: 44 files differ (plus `manifest.json`'s hashes and date). The only number that changes is buu's × (−2.0 → −1.96); the rest is the note wording in Tables VIII, XIV–XVIII, XX, XXI, XXXI, XXXII, Table XIV's new sentence, and the `&#x27;` the new apostrophe adds in HTML. `checks.json` is unchanged.
- **Takeaway:** the table notes now define seed noise as the code computes it, and the one H1 check that printed as exactly −2.0× now shows it is within the threshold.
- **Next:** Bart's review; VI-D (G5) must use the same noise words (hand-off D3). Proposed commit: "M9 G1: correct the tables' noise definition, two-decimal × for buu's SSIM in Table XIV, brown2007panorama, guides' hand-off map".
