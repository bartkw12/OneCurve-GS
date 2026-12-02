# A3 plan: an oracle error budget for the curve models

Written 2026-12-01 by Claude Code at M6b's step 0 (log entry "M6b step 0"), for Bart. Bart chose to add it on 2026-12-01 (M6b plan D8).

**Status: draft, for Bart's OK.**
- It runs only after M6b's step-1 commit, so M6b's pre-registered readings cannot be shaped by it.
- Its predictions are logged before it runs.
- It decides nothing, and no parameter of any method is tuned on it.

**Labels:** every number in its results will be *measured*; this plan has none yet.

---

## 0. At a glance

| | |
|---|---|
| **Question** | Where do the remaining dB go? With perfect targets, how good can each curve-model class be, and how far is our unsupervised target from that? |
| **Why** | Without a ceiling, the report cannot say whether its remaining error lies in the target (HE + γ), in the model class (one curve plus exposure), in locality or in colour. M6 (local curves hurt) and E5 (luminance fixes bike's hue at a cost) need that context. It also tests the research question at the oracle level: does one curve plus one exposure per view describe the true low → normal mapping as well as per-view curves do? |
| **What** | Least-squares fits of five curve-model classes to the training views' normal-light images (LOM). They are scored as pseudo-targets with the re-score's PSNR and bm PSNR, next to `rung2id`'s actual curves and the 2D enhancers that LOM ships. |
| **GT used** | Training views only: the `high/` images the re-score already uses for its pseudo-target scores (`diagnostics.load_train_gt`). Never test views. |
| **Cost** | About half a day of code; about 25 min of CPU; no GPU. It can run during M6b's batch. |
| **Decides** | Nothing. It is an oracle diagnostic in the explainer's sense: "a measurement that uses ground truth the method never sees, to understand it, not to train it". It may guide which future work is prioritised (for example the other plan's E7). |

---

## 1. Model classes

All classes use Rung 2's monotone knots (K = 32, quadratic; F(0) = 0, F(1) = 1, strictly increasing), so they differ only in structure.

| Fit | Pseudo-target | Parameters | What it tells |
|---|---|---|---|
| **O-R2** | F(min(1, 2^{s_k} x)) on R, G and B | K + N | Rung 2's class with a perfect target |
| **O-view** | F_k(x) per view, on R, G and B | N·K | the per-view class (the official curve's, without its colour basis) |
| **O-R3** | Σ_m w_m F_m(min(1, 2^{s_k} x)), with M6's fixed weights | 2K + N | Rung 3's class (M6, M6b) |
| **O-RGB** | F_c(min(1, 2^{s_k} x_c)) per channel c | 3K + N | the headroom for per-channel colour curves |
| **O-lum** | E5's luminance mode with F and s_k | K + N | the colour-preserving class (E5, and the other plan's E7) |

**Also scored (no fit):**
- **`rung2id`'s trained curves:** F and s_final from `rung2_state.json`, seeds 0–2, so the actual method is scored the same way.
- **The 2D outputs LOM ships for every view,** undistorted and cropped as `load_train_gt` does:
  - `Low_light_enhance/enh_{IAT, LLVE, MBLLEN, RetiNexNet, SCI, zerodce}`;
  - `Exposure_correction/{HE, IAT, MSEC}`. Its `HE` is per-view histogram equalisation, the raw form of our target.
  - SCI and Zero-DCE are unsupervised; the others were trained on other paired data. The tables say so.

---

## 2. Method

- **Inputs:** for each of the five LOM scenes, `rung2_preview.load_set(scene, "lom")` (the trainer's loader) and `rung2_preview.load_gt`. Training views only.
- **Fitting:**
  - mean squared error against the GT, full batch, Adam, on a fixed nearest 1/4-size grid of every view (the HE target's grid);
  - F starts at the identity and s_k at s_init, with Rung 2's gauge (mean s = 0);
  - O-R3 and O-RGB start from O-R2's solution, so they can only improve on it;
  - the fits are deterministic, so they need no seeds.
  - **Convergence:** the loss changes by less than 1e-6 relative over the last 10% of steps; the value is reported.
- **Scoring:**
  - full-resolution views, with `diagnostics.psnr` and `psnr_gt_mean` (the re-score's raw and bm PSNR);
  - the mean over views per scene; pooled = the five-scene mean; shrub reported but never deciding, as elsewhere.
- **Code:** a new `examples/oracle_budget.py` (CPU; numpy and torch; imports `rung2`, `rung3`, `rung2_preview` and `diagnostics`; never imported by the trainer). It refuses finished folders through `protected.py`.
- **Output:** `results/oracle/` (a new root): `tables.md`, `numbers.json`, one figure (per-scene bars: actual → O-R2 → the other classes, with the 2D enhancers). Protected once finished.

---

## 3. What it reports (raw and bm PSNR, per scene and pooled)

| Gap | What it measures |
|---|---|
| O-view − O-R2 | What the core reduction to one curve plus exposure costs even with perfect targets |
| O-R2 − actual (`rung2id`) | What the unsupervised HE + γ target costs |
| O-R3 − O-R2 | Headroom for two-zone local curves: a ceiling for M6 and M6b |
| O-RGB − O-R2, O-lum − O-R2 | Headroom for colour handling |
| 2D enhancers − actual | Context: per-view 2D methods scored the same way (no 3D consistency is measured here) |

---

## 4. Predictions (Bart sets them; logged before the run, after M6b's step-1 commit)

Candidates:
- **P1:** O-view − O-R2 < 0.5 dB bm PSNR in every decision scene. One curve plus exposure loses little against per-view curves, even with perfect targets.
- **P2:** O-R3 − O-R2 < 0.5 dB bm PSNR pooled. Locality has little headroom on LOM.
- **P3:** O-R2 − actual > O-R3 − O-R2 in every decision scene. The unsupervised target costs more than locality could ever gain.

---

## 5. Built-in checks

- **The actual method:** `rung2id`'s curves, scored by A3, reproduce `rescore/pseudo_targets.csv` (`pseudo_psnr`, `pseudo_psnr_gtmean`) within 0.01 dB in every view. This checks loading, cropping and scoring.
- **O-R2's training MSE** is at most that of `rung2id`'s curves (same class, least squares).
- **Nested classes:** O-R3 and O-RGB never score below O-R2, which checks convergence.
- **O-view is only approximately nested:** per-view curves force F_k(1) = 1, and the knots do not align after a gain. So O-view may in rare cases score below O-R2; report it if so.

---

## 6. Limits (state them in the results)

- **Pseudo-target level, training views.** The 3DGS fit adds its own error and averaging; in Rung 0 the render beat its own targets by 0.1–0.9 dB. M6 showed that validation changes follow pseudo-target changes (same sign, similar size).
- **Least squares optimises raw MSE, not bm PSNR.** Both are reported.
- **One parameterisation** (K = 32); a finer one could fit more. One loss (MSE).
- **LOM only.** The varying set has the same GT images.
- **The 2D enhancers are scored per view only.** Their cross-view inconsistency, which 3DGS would have to absorb, is not measured here.

---

## 7. Steps

1. Bart approves this plan (it can be committed with M6b's step-1 entry). After that commit, Bart sets the predictions, and they are logged.
2. Code `oracle_budget.py`; a smoke on one scene, written to a git-ignored `results/oracle/smoke*/` folder.
3. Run it (about 25 min), log the results, and protect `results/oracle/` (rule 6, `protected.FINISHED`, the `ask` list).
4. **Report:**
   - an "error budget" section in the final report;
   - one line each in the M6b and E5 write-ups;
   - the colour headroom goes to the other plan's E7 thread.
