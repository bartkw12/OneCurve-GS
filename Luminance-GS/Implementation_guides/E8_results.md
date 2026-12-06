# E8 results: the 50k-step budget check (`rung2id`, `rung2`, `detach`)

Written 2026-12-05 by Claude Code for Bart, and as source material for the final report and the next update to Wei.
- **Plan:** `E7_E8_V1_plan.md` section 3.
- **Pre-registration:** the readings (plan 3.4) were logged in `docs/RESEARCH_LOG.md` before the first 50k run ("E7/E8/E9/V1 step 1", 2026-12-03, commit `1c95b00`). R2-PH, the treatment of a diverged run, was added afterwards and is labelled post hoc (Bart, 2026-12-04).
- **Labels:** every number is *measured* unless marked *inferred* or *post hoc*.
- **Statistics:**
  - Pairs are matched by seed (0–2). Noise = sqrt(mean of the two arms' seed variances); an effect is real above 2× noise (*).
  - **Pooled = the four decision scenes** (buu, chair, sofa, bike) in every reading, as pre-registered. It is compared with the 10k "pooled without shrub" values. Shrub (tier 3) is reported in a five-scene pool and never decides.
- **bm PSNR** = brightness-matched PSNR. Raw and bm PSNR are reported side by side.
- **Results folders:**
  - `results/long50k/summary/`: the four-scene analysis behind the logged readings (2026-12-04);
  - `results/long50k/summary_5scenes/`: the same analysis with shrub (2026-12-05). The four-scene numbers are identical in both.
  - Each folder holds `tables.md` and `numbers.json`. `results/long50k/ckpt_scores/` holds the in-run 10k and 25k scores.

**What E8 asks:**
- **The question:** "With 5× the training steps for every arm, do the 10k comparisons between `rung2id`, `rung2` and `detach` hold?"
- **Why:**
  - At 10k, the identity-init variant `rung2id` beat the `cdf`-init `rung2` by +0.54 dB pooled bm PSNR (H1b's head start).
  - A1, a curve-only replay, found that this gain is early stopping of F: with a longer schedule both inits converge to the same F.
  - E8 tests whether a full 3DGS run follows that prediction, and whether H1's comparisons against `detach` depend on the budget.
- **Design:**
  - `--max_steps 50000` only. The means and curve learning rates decay to 1% over the run; densification still stops at 8k, so the 3DGS growth is unchanged.
  - Arms: `rung2id`, `rung2` and `detach`, LOM low light, seeds 0–2. The four decision scenes ran first (tiers 1 and 2), then shrub (tier 3).
  - Each run also evaluates, snapshots its curves and saves a checkpoint at 10k and 25k (`--extra_eval_steps 10000 25000`).
  - The 10k partners are the existing runs: `rung2id` and `rung2` in `results/rung2/`, `detach` in `results/rung0/`.

## Verdicts at a glance

| Question | Pre-registered verdict | Headline | Source |
|---|---|---|---|
| **C0** (identity check): each 50k run's step-1 curves equal its 10k partner's | **Pass**, 45 of 45 | max \|Δ\| 0 on every key, `detach` included | `summary_5scenes/` |
| **C1** (schedule check, seed 0, 10k): F gap within 0.005 of A1's replay | **Pass** | buu 0.0045, chair 0.0045, sofa 0.0052, bike 0.0073, against A1's 0.0043–0.0071 | same |
| **R1** (primary): `rung2id` − `rung2` at 50k | **Closes** (predicted: closes) | Δ50 = −0.064 dB (−0.7×), against Δ10 = +0.540 dB (+6.2×) | `summary/` |
| R1b (exploratory): the same at step 10k inside the 50k runs | smaller than Δ10, as predicted | −0.189 dB (−1.3×) | same |
| R2 (exploratory): the H1 rule against `detach` at 50k | `rung2` 11 of 12 (10k: 11); `rung2id` 11 of 12 (10k: 12) | bike's bm PSNR fails in both; buu's "meets" is vacuous (a diverged `detach` run) | same |
| R2-PH (post hoc): R2 with the diverged run left out | 11 of 12 for both arms | pooled bm PSNR level with `detach` (+0.29 and +0.20 dB, 2 seeds); raw PSNR, SSIM and LPIPS better beyond 2× | same |
| R3 (reported): 50k − 10k per arm | — | `rung2` +0.44 dB (+5.9×); `rung2id` −0.16 dB (−1.6×); `detach` not interpretable pooled | same |

**Scope:**
- **Runs:** 45 training runs at 50k (3 arms × 5 scenes × seeds 0–2), all `ok`, no retries, all re-scored against `results/rung0/<scene>_baseline_seed0`.
  - Tiers 1–2 (36 runs): 3 Dec 2026 to 03:33 on 4 Dec, about 13.5 h. Tier 3 (shrub, 9 runs): 21:08 on 4 Dec to 02:52 on 5 Dec, 5.7 h.
  - Minutes per run: `rung2id` and `rung2` 15.4–21.1 on the decision scenes and 34.1–34.4 on shrub; `detach` 29.2–36.2 and 45.4–46.5.
- **Code isolation:** every 50k run and its re-score ran from the frozen copy `examples_e8/`, made at the E8 commit. All 30 `.py` files matched `SHA256SUMS_e8.txt` before tier 1 and again before tier 3.
- **Analysis:** `render_3d.py --score_root ../results/long50k --steps 9999 24999` (the in-run checkpoints), then `rung2_ablation.py --mode long50k` (four scenes) and `--mode long50k --scenes buu chair sofa bike shrub --out ../results/long50k/summary_5scenes`.
- **Tests before the batch** (log, "E8 step 2"): a 600-step smoke from the copy (evals, snapshots and checkpoints at the extra steps; the STOP file stops and resumes); C0 exact on the smoke; `--mode long50k --selftest` with every 50k − 10k effect exactly 0.
- **Built-in checks:** the 10k partners loaded here reproduce Δ10 = +0.5402 (logged +0.540) and the 10k H1 counts (11 and 12 of 12). `render_3d.py --score` on a final checkpoint equals the re-score exactly.

---

## 1. C0 and C1: the 50k runs model what A1 replayed

**C0: pass, 45 of 45.** Every 50k run's step-1 curve snapshot equals its 10k partner's with max |Δ| 0 on every key. This holds for `detach` too, where the plan allowed 1e-4. So flags, data and seeds match, and the code has not drifted since Rung 0, whose `detach` runs are this arm's 10k partners.

**C1: pass.** The F gap, max over the 255-bin grid of |F_rung2id − F_rung2|, inside the 50k runs (`tables.md`, "C1"):

| Scene | gap 10k (seed 0) | A1 10k | gap 25k | A1 25k | gap 50k | A1 50k |
|---|---|---|---|---|---|---|
| buu | 0.0045 | 0.0043 | 0.0019 | 0.0019 | 0.0017 | 0.0017 |
| chair | 0.0045 | 0.0044 | 0.0005 | 0.0004 | 0.0004 | 0.0004 |
| sofa | 0.0052 | 0.0053 | 0.0009 | 0.0009 | 0.0009 | 0.0009 |
| bike | 0.0073 | 0.0071 | 0.0012 | 0.0014 | 0.0005 | 0.0006 |
| shrub (reported) | 0.0148 | 0.0145 | 0.0040 | 0.0040 | 0.0021 | 0.0021 |

- At 10k the decisive values differ from A1 by at most 0.0002. A run on a 10k schedule would sit at 0.031–0.051 there.
- Seeds 1–2 agree with seed 0 to within 0.0004 at every step.
- **So the curve side of a full run follows the photo-only replay:** by 50k, the two inits' F are within 0.002 of each other (0.0004–0.0017 in the decision scenes).

## 2. R1: the init effect closes at 50k

`rung2id` − `rung2`, paired by seed (`tables.md`, "Paired by seed"):

| Scene | Δ50 bm PSNR | Δ50 raw PSNR | Δ50 SSIM | Δ50 LPIPS | Δ10 bm PSNR (reference) |
|---|---|---|---|---|---|
| buu | +0.01 (+0.1×) | −0.10 (−0.6×) | +0.0003 (+0.2×) | +0.0013 (+0.4×) | +0.63 (+3.2×) * |
| chair | +0.02 (+0.1×) | +0.08 (+0.4×) | +0.0016 (+1.4×) | +0.0017 (+0.8×) | +0.01 (+0.1×) |
| sofa | −0.30 (−1.6×) | −0.09 (−0.4×) | +0.0032 (+2.3×) * | +0.0127 (+1.6×) | +1.26 (+3.7×) * |
| bike | +0.02 (+1.4×) | −0.01 (−0.2×) | +0.0042 (+0.4×) | −0.0044 (−0.5×) | +0.26 (+10.9×) * |
| **pooled (4 scenes)** | **−0.06 (−0.7×)** | **−0.03 (−0.6×)** | **+0.0024 (+1.0×)** | **+0.0028 (+1.2×)** | **+0.54 (+6.2×) *** |
| shrub (reported) | −0.00 (−0.0×) | +0.00 (+0.1×) | −0.0007 (−0.5×) | +0.0002 (+0.1×) | +0.01 (+0.6×) |

**Pre-registered verdict (plan 3.4): closes.** |Δ50| = 0.064 dB is within 2× noise and below 0.27 dB (half of Δ10). This was the logged prediction.

- **Every scene's 10k head start is gone at 50k:** buu +0.63 → +0.01, sofa +1.26 → −0.30, bike +0.26 → +0.02 (bm PSNR). No metric differs beyond 2× pooled.
- **The two arms' final F agree to about 0.5/255 at the dark end** (F at grid levels b = 1–64, ×255, mean over seeds; `tables.md`, "R3: F on the 255-bin grid"). For example at b = 1: buu 50.75 against 51.19, bike 80.94 against 81.12. At 10k they differed by up to 13 levels there (bike 65.88 against 78.92).
- **So H1b's +0.54 dB at 10k is a budget effect** (*inferred*, consistent with A1's "early stopping of F"). With enough steps, both inits reach the `cdf` curve and the same quality.

## 3. R1b: at step 10k inside the 50k runs

- **Δ(10k in 50k) = −0.189 dB (−1.3×)** pooled bm PSNR, against Δ10 = +0.540 dB (+6.2×) in the 10k runs.
- **Predicted: smaller than Δ10. It is.** Its sign is opposite to Δ10, but not beyond 2× noise.
- **Why this matters** (*inferred*): at step 10k both kinds of run have the same densification history. They differ in the learning-rate schedule: a 50k run is still at 40% of its starting rates at 10k, while a 10k run has annealed to 1%. Inside the 50k runs the two F are already within 0.0045–0.0073 at 10k, so the head start is absent. The 10k run's advantage therefore needs both a different F (the identity F has not converged yet) and the annealed schedule that locks the 3DGS onto it.

## 4. R2: the H1 rule at 50k (exploratory)

`rung2` − `detach` and `rung2id` − `detach` at 50k (`tables.md`, "R2"):

| Scene | Metric | `rung2` − `detach` | check | `rung2id` − `detach` | check |
|---|---|---|---|---|---|
| buu | bm PSNR | +7.36 (+0.9×) | meets (vacuous) | +7.37 (+0.9×) | meets (vacuous) |
| buu | SSIM | +0.2977 (+0.8×) | meets (vacuous) | +0.2980 (+0.8×) | meets (vacuous) |
| buu | LPIPS | −0.2948 (−0.9×) | meets (vacuous) | −0.2935 (−0.9×) | meets (vacuous) |
| chair | bm PSNR | +0.28 (+1.9×) | meets | +0.30 (+1.7×) | meets |
| chair | SSIM | +0.0059 (+6.8×) * | meets | +0.0076 (+6.1×) * | meets |
| chair | LPIPS | −0.0171 (−8.6×) * | meets | −0.0155 (−8.7×) * | meets |
| sofa | bm PSNR | +0.18 (+0.6×) | meets | −0.12 (−0.4×) | meets |
| sofa | SSIM | +0.0011 (+1.1×) | meets | +0.0044 (+2.8×) * | meets |
| sofa | LPIPS | −0.0194 (−1.9×) | meets | −0.0068 (−0.9×) | meets |
| bike | bm PSNR | −0.09 (−9.1×) * | **fails** | −0.07 (−4.3×) * | **fails** |
| bike | SSIM | +0.0232 (+2.3×) * | meets | +0.0275 (+2.1×) * | meets |
| bike | LPIPS | −0.0090 (−1.4×) | meets | −0.0134 (−1.7×) | meets |

- **Counts:** `rung2` 11 of 12 at 50k (11 at 10k); `rung2id` 11 of 12 at 50k (12 at 10k). Bike's bm PSNR fails in both, by less than 0.1 dB, because its noise is very small (0.01–0.02 dB).
- **buu's "meets" is vacuous.** One `detach` run diverged (section 5), which inflates `detach`'s buu seed sd to 11.9 dB. The pooled rows against `detach` at 50k are not interpretable for the same reason. R2-PH (section 5) reports them without that run.
- **What R2 says about H1** (*inferred*): `rung2` vs `detach` is unchanged by the budget (11 of 12, bike failing, as at 10k). `rung2id` loses its 12 of 12 because its own head start closes (section 2), not because `detach` gains. Neither H1 (`cdf`, not supported) nor H1b (supported at 10k) changes: both were judged at the paper's 10k protocol.

## 5. A diverged `detach` run, and R2-PH (post hoc)

**What happened** (*measured*; not foreseen by the pre-registration):
- `buu_detach_seed0` went NaN at about step 30,162. In `diagnostics/loss_log.csv` the last finite row is 30,100.
- From 30,200 on, the enhanced-branch, histogram and curve losses are NaN. The low branch stays finite but jumps from 0.005 to 0.28.
- At 50k its pseudo-targets are NaN and its enhanced render is black: PSNR 5.57, SSIM 0.002. The low render still fits its input at about 20.5 dB. At 25k the run was fine (bm 26.39).
- *Inferred:* the official curve networks' branch broke, not the geometry.
- **No other run diverged:** 0 of 30 Rung 2 runs at 50k (shrub included), and 0 of the 45 10k partners. Too few runs for a rate.

**Decision (Bart, 2026-12-04):** R2 reports the pre-registered numbers as computed, says buu's "meets" is vacuous, and adds R2-PH, labelled post hoc. The run is not re-run: a replacement would be a selected sample, and `detach` is not bit-deterministic.

**R2-PH rule** (fixed before computing; it does not look at validation numbers): a run counts as diverged if its `loss_log.csv` has a non-finite total at any logged step. Diverged runs are left out, and their seed leaves the paired comparison.

| R2-PH at 50k (four scenes) | bm PSNR | raw PSNR | SSIM | LPIPS | seed pairs |
|---|---|---|---|---|---|
| buu, `rung2` − `detach` | +0.51 (+2.3×) * | +0.48 (+3.6×) * | +0.0024 (+1.5×) | −0.0361 (−9.1×) * | 2 |
| buu, `rung2id` − `detach` | +0.54 (+2.4×) * | +0.45 (+2.6×) * | +0.0027 (+1.4×) | −0.0334 (−20.7×) * | 2 |
| pooled, `rung2` − `detach` | +0.29 (+1.6×) | +0.95 (+7.0×) * | +0.0084 (+3.4×) * | −0.0205 (−8.0×) * | 2 |
| pooled, `rung2id` − `detach` | +0.20 (+0.9×) | +0.93 (+7.8×) * | +0.0128 (+5.3×) * | −0.0178 (−18.1×) * | 2 |

- **Both arms meet 11 of 12**, bike's bm PSNR failing as in R2.
- **With shrub (five-scene pool, 2 seeds; `summary_5scenes/tables.md`, R2-PH, row "pooled"):** `rung2` − `detach` +0.30 dB (+2.1×) *, `rung2id` − `detach` +0.23 (+1.4×). Shrub adds +0.38 dB in both arms but is worse on SSIM and LPIPS. Shrub never decides; the four-scene rows above are the reading. *(Corrected 2026-12-05: this line first gave the four-scene values, +0.288 and +0.200, as the five-scene ones; log, "E7–E9 outputs protected".)*
- **Reading** (*inferred*): at 50k, Rung 2 is level with `detach` on pooled bm PSNR and better on raw PSNR, SSIM and LPIPS. With two seeds the noise estimate is itself uncertain, so these are reported, not verdicts.

## 6. R3: what 5× the budget does to each arm (reported)

50k − 10k per arm, paired by seed across roots, pooled over the four decision scenes (`tables.md`, "R3"):

| Arm | bm PSNR | raw PSNR | SSIM | LPIPS | pseudo bm PSNR | Gaussians |
|---|---|---|---|---|---|---|
| `rung2` | +0.44 (+5.9×) * | +0.46 (+2.9×) * | −0.0088 (−7.8×) * | −0.0214 (−7.3×) * | +0.06 * | +11.7k * |
| `rung2id` | −0.16 (−1.6×) | +0.16 (+1.4×) | −0.0206 (−9.6×) * | −0.0061 (−3.3×) * | −0.58 * | +11.8k * |
| `detach` | −1.55 (−0.8×) | −1.77 (−1.2×) | −0.0911 (−1.0×) | +0.0542 (+0.7×) | −0.05 * | +13.9k * |

`detach`'s pooled row includes the diverged run, so it is not interpretable.

Per scene, bm PSNR at 10k (10k run) → 50k, paired effect:

| Scene | `rung2` | `rung2id` | `detach` |
|---|---|---|---|
| buu | 26.25 → 26.74, +0.48 (+3.2×) * | 26.89 → 26.74, −0.15 (−0.9×) | 26.37 → 19.37, diverged run |
| chair | 23.49 → 23.77, +0.28 (+1.4×) | 23.51 → 23.79, +0.28 (+1.4×) | 23.09 → 23.49, +0.39 (+2.6×) * |
| sofa | 27.03 → 28.02, +0.99 (+5.0×) * | 28.28 → 27.72, −0.56 (−1.7×) | 27.41 → 27.84, +0.43 (+1.0×) |
| bike | 21.16 → 21.18, +0.03 (+1.1×) | 21.41 → 21.21, −0.21 (−14.4×) * | 21.31 → 21.28, −0.04 (−1.0×) |
| shrub | 18.22 → 17.72, −0.50 (−23.8×) * | 18.24 → 17.72, −0.52 (−52.8×) * | 18.06 → 17.34, −0.72 (−2.0×) * |

The learning curve inside the 50k runs (pooled bm PSNR, four scenes; 10k and 25k from `render_3d.py --score`, 50k from the re-score):

| Arm | at 10k | at 25k | at 50k | the 10k run |
|---|---|---|---|---|
| `rung2id` | 24.43 | 24.73 | 24.86 | 25.02 |
| `rung2` | 24.62 | 24.85 | 24.93 | 24.48 |
| `detach` | 24.49 | 24.61 | 22.99 (diverged run) | 24.55 |

- **`rung2` gains from the longer budget** (+0.44 dB, +5.9×), mostly in buu and sofa. Its F barely moves (pseudo bm +0.06 dB): the 3DGS side improves.
- **`rung2id` ends where `rung2` does** (24.86 against 24.93). Its pseudo-targets lose 0.58 dB as its F moves from the identity toward the `cdf` curve. Hue error rises in chair (+1.23°), sofa (+4.09°) and bike (+6.35°), and the saturation ratio rises in all four. Its 10k advantage was F not yet converged (*inferred*).
- **SSIM falls in every arm,** while LPIPS improves for the Rung 2 arms.
- **Shrub gets worse in all three arms** (−0.50 to −0.72 dB), with about 270k–304k more Gaussians (five-scene table). *Inferred:* shrub, the scene with the most Gaussians, overfits with the longer schedule.
- **Five-scene pool** (reported): `rung2` +0.26 (+4.2×), `rung2id` −0.23 (−3.0×), `detach` −1.39 (−0.8×, diverged run included).
- **Cost:** a 50k Rung 2 run takes 15–21 min (34 on shrub), against about 4–5 min at 10k.

## 7. What E8 can and cannot show (plan 3.5)

**Can show:**
- With 5× the optimisation and the same 3DGS growth, the identity init's 10k advantage closes, as A1's curve-only replay predicted.
- `rung2` against `detach` keeps its H1 profile at 50k (11 of 12, bike's bm PSNR failing).
- A full run's curves follow the photo-only replay (C1).

**Cannot show:**
- **One longer budget.** Densification stays fixed at 8k; longer growth (`--steps_scaler`) is not tested.
- **The official code at 50k** is not run. It stays in the tables at 10k, labelled.
- **Rung 3, `rung2idlum`, `rung2idmix` and the varying set** are not run at 50k.
- **Seeds** re-test mainly the 3DGS randomness. The `detach` comparison at 50k rests on 2 seeds in buu (R2-PH).
- **Protocol:** the paper trains LOM for 10k steps. The 50k results are a robustness check, not a new protocol.

## 8. What the final report says

- **H1b's head start is a budget effect (pre-registered: closes).**
  - At 10k, `rung2id` beat `rung2` by +0.54 dB. At 50k the difference is −0.06 dB (−0.7×), and every scene's head start is gone.
  - Both inits' curves converge to the same F, within 0.002 (C1), as A1's photo-only replay predicted.
  - The report keeps H1 (`cdf`, not supported) and H1b (identity init, supported at 10k) side by side, and states that H1b's advantage is early stopping of F at the paper's 10k budget.
- **The comparison against `detach` does not depend on the budget.**
  - `rung2` meets 11 of 12 H1 checks at 50k, as at 10k. Bike's bm PSNR fails by less than 0.1 dB.
  - With the diverged run left out (post hoc), Rung 2 is level with `detach` on pooled bm PSNR and better on raw PSNR, SSIM and LPIPS.
- **The longer budget helps `rung2`** (+0.44 dB) and leaves `rung2id` where `rung2` ends. It costs about 4× the training time. Shrub overfits at 50k in every arm.
- **One official-network run diverged at 50k** (1 of 15 `detach` runs; 0 of 30 Rung 2 runs). This is reported as an observation, not a rate.
- **No default or verdict changes.** The paper's 10k protocol stays the reported setting.

## 9. Next

- **Protect the E8 outputs** (`results/long50k/summary/`, `summary_5scenes/`, `ckpt_scores/`, this file): rule 6, the `ask` list and `protected.FINISHED`.
- **CLAUDE.md:** the H1 lines and the Rung 2 row gain E8's verdict.
- **Send Wei** the E8 headline with E9's (draft in the git-ignored `wei_drafts/` on request).
