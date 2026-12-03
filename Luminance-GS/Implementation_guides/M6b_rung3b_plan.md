# M6b plan: Rung 3b, local curves that keep the global contrast

Written on the evening of 2026-12-01 in the project thread, for Claude Code on Bart's PC. It follows `M6_results.md` (H4 **hurts**; post hoc, the zone targets flatten the lit/shadow contrast) and A2 (log, 2026-11-28: the contrast loss is not a 10k-budget artefact). Revised the same evening at step 0 (Claude Code; log entry "M6b step 0").
- **A second plan** (another project thread: the final model with E5's luminance mode, novel-view videos, a 50k-step 3DGS run) runs only after M6b's batch (Bart, 2026-12-01; section 8.2).
- **Freeze:** Mon 7 Dec (Bart, 2026-12-01; D5).

**Status: done 2026-12-02** (log entry "M6b results"; `M6b_results.md`; `results/rung3b/summary/`, protected). H4c **explained** (R′ 1.10 LOM, 1.00 varying); H4b **mixed**; bike's hue no fix; 4.4 as predicted. 75 runs, all `ok`. The only deviation is cosmetic: the m6b saturation figure's x label was wrapped and the summary re-run (numbers unchanged).
- *Before the batch:* step 3 done 2026-12-02 (regression, smokes and preview pass; predictions logged and protected; log entry "M6b step 3"; preview sha256 `80a23e91…af0787`). Steps 0–2 done (design and readings pre-registered 2026-12-02, commit `8928c33`).
- Bart settled D1, D5, D7 and D8 on 2026-12-01, and confirmed section 4 and D2–D4 and D6 on 2026-12-02.

**Labels:** every number is *measured* unless marked *inferred*.
- Section 1.3's numbers are step 0's, on the low-light training photos only (no normal-light image read):
  - the targets, computed with the trainer's loader;
  - a faithful 10k curve replay with `rung2_replay.py`'s machinery.
- Step 3's preview must reproduce them (test 5).

---

## 0. At a glance

| | |
|---|---|
| **Question** | M6 let two curves separate, mixed per pixel, each fitted to its own zone's histogram equalisation, and lost 3.45 dB. Was the loss caused by what the zone targets ask the curves to do (each zone equalised to a mean near 0.45, so the lit/shadow contrast flattens), or by local curves as such? |
| **Why it is worth a week** | It turns M6's post hoc explanation into a pre-registered test. If the targets' brightness allocation caused the loss, the report can say "local curves are not the problem; zone-wise equalisation's allocation is", and Rung 3b may be a working local model. If not, "one global curve is enough here" becomes a much firmer conclusion. Either way M6's main limitation (`M6_results.md` sections 8 and 9) is answered. |
| **Design** | `rung3` with one change: each zone's HE target is raised to the power β that gives it the **global** target's mean brightness in that zone ("global allocation, local slopes"). `--rung3_target anchored` (the default `zone` is M6 exactly); variant `rung3b`. **Plus a control, `rung3bt`:** the same anchored targets with the two curves tied (`--rung3_curves tied`). It is needed because the anchored targets also shift the average target (1.2). No new parameter: `rung3b` has 2K + N + 1, `rung3bt` K + N + 1. |
| **Step-0 check** (1.3) | Zone-wise HE sets every zone's target mean near 0.45 (lit/shadow ratio 0.97–1.07), while the global target keeps 1.79–2.94; the anchored targets keep the global ratio by construction. In a faithful 10k replay, `rung3b`'s pseudo-target ratio is −0.042 to +0.054 from `rung2id`'s, so 87–118% of M6's contrast gap is restored. The curves still split by 0.05–0.16 in the decision scenes. One curve fitted to the anchored targets' average, with no locality, moves up to 0.08 from `rung2id`'s F. |
| **Readings** (section 4) | A 2×2: {tied, free curves} × {zone, anchored targets}; tied curves with zone targets are `rung2id` (1.2). **H4b:** does locality change quality when the targets keep the global allocation, `rung3b` − `rung3bt`? (H4's rule, no direction.) **H4c:** R′ = 1 − (`rung3b` − `rung3bt`)/(`rung3` − `rung2id`), the share of M6's locality loss that disappears (directional; predicted "explained"). Bike's hue and the colour mechanism check use H4b's contrast. |
| **Runs** | 60 (`rung3b` and `rung3bt` on LOM and the varying set, seeds 0–2), about 5 h, overnight. Optional `over_exp` (`rung3b` only), 15 runs, about 1.3 h. Every other arm exists (`rung2id`, `rung3`, `detach`). |
| **Schedule** | Step 1 Wed 2 Dec; code Wed–Thu; preview and batch Thu 3 Dec (overnight); readings Fri 4 Dec; write-up Sat 5 Dec; freeze Mon 7 Dec. |
| **Defaults** | None change before the freeze. |

---

## 1. Why Rung 3b, and why this design

### 1.1 What M6 found, and what it could not separate

- **H4 hurts** (`M6_results.md` section 1): pooled bm PSNR −3.45 dB on LOM (−45×) and −3.64 dB on the varying set (−31×). Every decision scene is worse beyond 2× noise on both sets. The loss is already in the pseudo-targets, and the trainer's curves equal the photo-only preview's.
- **Post hoc** (section 2 there): the zone-weighted lit/shadow brightness ratio of `rung3`'s pseudo-targets is 1.12–1.27, against `rung2id`'s 1.28–1.57 and the GT's 1.33–1.70. The scenes whose curves split most (buu, chair, sofa) lose most.
- **A2:** by 50k steps the ratio moves by at most +0.04, so the loss is not a budget artefact.
- **The limit M6 stated:** "locality and the zone-wise equalisation targets change together. A 'hurts' cannot be split between 'local curves' and 'zone-wise histogram targets'" (section 8). The report's limitation: "A local model with a contrast-preserving target (for example one global target with local slopes) was not tested" (section 9). Step 0 sharpens this limit (1.2).

### 1.2 Why zone-wise equalisation removes contrast

- **Each zone's target sets that zone near 0.45.** A histogram-equalisation target maps its own histogram to roughly uniform outputs. So each zone's target, applied to that zone's pixels, has a mean near 0.5 however bright or dark the zone is.
  - **At the target level the two zones end up equally bright** (*inferred* from the definition).
  - *Measured* in 1.3: zone means 0.41–0.48 in every zone and scene. With the one-bin shift the mean is (1 − Σ_b p_b²)/2, a little below 0.5.
- **The global target keeps the zones apart:** in buu, the shadow zone's mean is 0.267 and the lit zone's 0.711 (ratio 2.66).
- **The fitted ratio ends between the targets' and the prior's.** The shared γ prior pulls both curves toward the same x^γ: 1.12–1.27 for M6 (M6's preview).
- **New at step 0: M6's zone targets are an exact decomposition of the global target.**
  - With w_sh + w_lit = 1, the zone histograms add up to the global one, and the shares are their masses. So Σ_m π_k,m T_k,m = T_k (*measured*: max deviation 1.2e-7, float32 rounding, every LOM scene).
  - Hence M6's loss with the two curves tied equals `rung2id`'s loss plus a constant, with the same gradients. Σ_m π_m (L − T_m)² = (L − T)² + Σ_m π_m (T_m − T)², and the same holds for the prior's target term. M6's test "two equal curves with constant weights ½ are Rung 2" is a special case.
  - **So the flattening needs both:** the zone targets ask for it, and the free curves deliver it. With tied curves the same targets give `rung2id`. The planning thread's "the flattening is built into the zone targets and does not need locality" was wrong; this is the correction.
  - Rung 3b changes the request (each zone's brightness), not the freedom (two curves mixed per pixel).
- **New at step 0: the anchored targets do not decompose the global target.**
  - Σ_m π_k,m T*_k,m − T_k reaches +0.09 to +0.16 in the decision scenes. That is the median over views of each view's maximum; the per-view minima go down to −0.11 in chair.
  - One curve fitted to that average, with no locality, moves away from `rung2id`'s F (1.3).
  - So `rung3b` − `rung2id` would mix locality with a shifted average target. The control `rung3bt` (tied curves, anchored targets) holds that average fixed, and H4b and H4c are read against it (section 4).

### 1.3 Step-0 check (2026-12-01; trainer's loader; low-light training photos only)

**What was run.** Two read-only Python scripts, piped to the `luminancegs` env's interpreter from Claude Code; nothing was written. About 160 s and 120 s.
1. **Target level** (LOM, the varying set and `over_exp`):
   - `rung2_preview.load_set` → `rung3.build_zones` (s_init, 16-px guide);
   - the global target from `zone_histograms` with all-ones weights;
   - zone means μ_k,m on the zone-weighted histograms (float64);
   - β by bisection on ln β in [−6, 6], 80 halvings, as section 2.1 specifies.
2. **Replays on LOM**, 10k steps each, with `rung2_replay`'s machinery (seed 0; the trainer's optimisers, schedule and gauge):
   - `rung2id` (`rung2_preview.build` and `replay`);
   - `rung3b` (`replay_zones` on a `ZoneExposureCurve` whose targets are T*, cast to float32);
   - the tied control: one Rung 2 curve fitted to Σ_m π_m T*_m.
   - Lit/shadow ratios use `rung2_replay.zone_ratio` (M6's definition).

**Built-in check:** the `rung2id` replay reproduces M6's protected preview (`results/rung3/preview/numbers.json`) in every scene: the lit/shadow ratio to 3 decimals and F at levels 1–64.

**The targets** (LOM; the planning thread's approximate value in brackets where it differed by more than 0.02):

| Scene | target lit/shadow ratio: zone (M6) / global = anchored | zone means of the zone targets (sh, lit) | of the global target (sh, lit) | β_sh median (range over views) | β_lit median (range) |
|---|---|---|---|---|---|
| buu | 1.051 / 2.664 | 0.448, 0.471 | 0.267, 0.711 | 1.99 (1.72–2.81) | 0.37 (0.33–0.41) |
| chair | 0.973 / 2.941 | 0.453, 0.441 | 0.224, 0.659 | 3.00 (2.71–3.35) | 0.43 (0.40–0.46) |
| sofa | 1.068 / 2.879 | 0.447, 0.477 | 0.251, 0.721 | 2.40 (2.28–2.60) | 0.35 (0.32–0.40) |
| bike | 1.061 / 2.342 [2.30] | 0.415, 0.440 | 0.264, 0.618 | 1.93 (1.77–2.03) | 0.50 (0.48–0.52) |
| shrub | 1.040 / 1.789 [1.73] | 0.455, 0.473 | 0.334, 0.597 | 1.70 [1.66] (1.63–1.80) | 0.61 (0.57–0.64) |

- **Global target:** from the all-ones histogram it equals Rung 2's target bit for bit, in every view of every scene on all three sets.
- **β exists everywhere:** every view and zone has a root on all three sets (no failed root), and the anchoring is exact in float64 (|μ(T*) − goal| ≤ 3e-16).
  - β_sh ranges over 1.63–3.35 (LOM), 1.62–3.39 (varying) and 1.65–3.57 (`over_exp`).
  - β_lit ranges over 0.32–0.64, 0.32–0.64 and 0.35–0.62.
- **The varying set:** its ratios are within 0.03 of LOM's, and its β medians within 0.07 (buu β_sh 2.06).

**What the curves do after 10k steps** (replay, LOM; the planning thread's approximation in brackets):

| Scene | pseudo-target lit/shadow ratio: `rung2id` / `rung3` / **`rung3b`** / tied control | `rung3b` − `rung2id` | split `rung3` / **`rung3b`** | s RMS `rung3b` vs `rung2id` (stops) | γ `rung3b` / `rung2id` |
|---|---|---|---|---|---|
| buu | 1.544 / 1.231 / **1.504** / 1.550 | −0.040 [−0.015] | 0.386 / **0.161** [0.166] | 0.019 | 0.155 / 0.165 |
| chair | 1.568 / 1.267 / **1.622** / 1.678 | +0.054 [+0.072] | 0.344 / **0.107** [0.143] | 0.004 | 0.108 / 0.109 |
| sofa | 1.558 / 1.238 / **1.516** / 1.595 | −0.042 [+0.022] | 0.375 / **0.156** [0.161] | 0.010 | 0.125 / 0.137 |
| bike | 1.292 / 1.124 / **1.279** / 1.288 | −0.014 [+0.028] | 0.175 / **0.049** [0.106] | 0.001 | 0.071 / 0.075 |
| shrub | 1.280 / 1.132 / **1.276** / 1.283 | −0.004 [+0.001] | 0.171 / **0.033** [0.036] | 0.001 | 0.074 / 0.077 |

The `rung3` column is M6's preview, read only.

Curves at grid levels 1, 2, 4, 8, 16, 32, 64 (×255; replay, LOM):

| Scene | `rung3b` F_sh | `rung3b` F_lit | `rung2id` F | tied control F |
|---|---|---|---|---|
| buu | 42, 52, 64, 76, 123, 215, 231 | 44, 57, 75, 93, 118, 188, 232 | 42, 52, 66, 83, 119, 188, 230 | 43, 54, 69, 84, 121, 203, 231 |
| chair | 53, 66, 84, 118, 199, 230, 239 | 56, 69, 86, 109, 172, 230, 239 | 57, 72, 93, 121, 173, 229, 239 | 54, 68, 85, 113, 184, 230, 239 |
| sofa | 47, 58, 71, 95, 185, 226, 236 | 51, 63, 80, 101, 150, 214, 236 | 47, 58, 72, 96, 153, 210, 234 | 50, 61, 76, 98, 168, 221, 236 |
| bike | 65, 84, 117, 188, 231, 239, 245 | 71, 91, 124, 178, 227, 238, 245 | 66, 85, 117, 176, 226, 238, 244 | 68, 88, 121, 183, 229, 239, 245 |
| shrub | 71, 93, 128, 177, 224, 238, 244 | 76, 98, 130, 172, 218, 237, 244 | 74, 96, 129, 171, 218, 236, 244 | 74, 96, 129, 175, 221, 237, 244 |

Where each target first reaches 0.99 (grid level; median over views; LOM):

| Scene | T_sh → T*_sh | global T | T_lit → T*_lit |
|---|---|---|---|
| buu | 33 → 35 | 42 | 47 → 41 |
| chair | 18 → 20 | 22 | 23 → 22 |
| sofa | 24 → 25 | 38 | 39 → 38 |
| bike | 12 → 14 | 26 | 30 → 26 |
| shrub | 19 → 20 | 27 | 31 → 29 |

**Takeaways:**
- **The anchoring restores most of the contrast.** The fitted ratio comes back to within −0.042 to +0.054 of `rung2id`'s, so 87–118% of M6's gap is restored: buu and sofa 87%, bike 92%, chair 118%.
- **The curves do not collapse.** The split is 0.05–0.16 in the decision scenes, 28–42% of M6's; bike's is only 0.049.
- **But the average target moves.**
  - The tied control already moves F by up to 0.082 (sofa; buu 0.070, chair 0.042).
  - It raises chair's ratio to 1.678, so chair's higher contrast in `rung3b` comes from this shift, not from locality.
  - Hence the control arm (2.2) and section 4's readings.
- **Locality's own effect on contrast is much smaller than in M6.** Compare `rung3b` − tied control with M6's `rung3` − `rung2id`:

  | Scene | `rung3b` − tied control | M6's `rung3` − `rung2id` | smaller by |
  |---|---|---|---|
  | buu | −0.046 | −0.313 | 85% |
  | chair | −0.056 | −0.301 | 81% |
  | sofa | −0.079 | −0.320 | 75% |
  | bike | −0.009 | −0.168 | 95% |
  | shrub | −0.007 | −0.148 | 95% |

  This is the photo-only basis of H4c's prediction (4.2).
- **The power keeps each zone's target saturating where M6's did** (1^β = 1).
  - The shadow target reaches 0.99 at levels 14–35, against the global target's 22–42.
  - The curve loss weighs all 255 grid levels equally, so F_sh is pulled toward 1 where the shadow zone has few pixels: buu F_sh(32) 215 against 188, sofa F_sh(16) 185 against 153.
  - So part of the local shape is this saturation: each zone is still stretched over the full output range.
- **The local shape against `rung2id`'s F:**
  - The shadow curve is darker at levels 4–8 in buu (64, 76 against 66, 83) and much brighter at the zone's upper levels.
  - The lit curve lifts levels 2–8 more in buu, sofa and bike (bike level 4: 124 against 117), but not in chair, where both curves sit below `rung2id`'s F at levels 1–8.
  - So 3b is a test of contrast, not a fix for bike's hue (section 4.3).
- **γ moves** in buu and sofa (0.155 against 0.165; 0.125 against 0.137), unlike M6.
- **A note on M6's `over_exp` inference** (*measured* here at the target level; rule 8 style).
  - `M6_results.md` section 7 guessed that "in washed-out photos the zone targets add contrast rather than remove it".
  - At the target level they flatten the between-zone ratio on `over_exp` too: zone 0.94–1.00 against global 1.72–2.88.
  - So M6's +0.56 dB there must come from something else, perhaps contrast within the zones (*inferred*). The `over_exp` arm (exploratory) is where 3b can show this.

**History.** The planning thread's quick check was approximate:
- **Script:** `docs/M6/rung3b_quickcheck/r3b_quickcheck.py` in the Claude Desktop project files (sha256 `426bda85…21581a2`; not in this repository).
- **Approximations:** PIL decoding with no undistortion or crop, slicing and bilinear resizing instead of adaptive pooling, and a converged-curve model F ≈ (T̃ + x^γ)/2.
- **Accuracy:** its target-level numbers held within 0.02 except the three marked above. Its fitted numbers were off by up to 0.064 (sofa's ratio) and 0.057 (bike's split). The replay above replaces them.

### 1.4 The design, and the alternatives that were not chosen

**Primary: anchored zone targets, T*_k,m = T_k,m^β_k,m** (section 2).
- **Keeps:** locality exactly as M6 (same weights, same two curves, same prior); each zone's own equalisation shape, bent by one number.
- **Changes:**
  - how bright each zone's target is on average, set to the global target's value for that zone;
  - as a side effect, the share-weighted average target (1.2), which the tied control `rung3bt` holds fixed.
  - So `rung3b` − `rung3bt` is locality with the global allocation kept, and `rung3` − `rung2id` (M6) is locality with the zone-wise allocation.
- **Why a power:** it keeps T*(0) = 0 and T*(1) = 1 (which F's construction forces), keeps the target monotone, needs one number per zone and view, and has no free knob. β is found exactly by a one-dimensional root search. Powers are also the family of the project's shape prior (x^γ).

**Alternatives considered:**

| Alternative | Why not the primary |
|---|---|
| (a) One global HE target for both curves ("global target, local slopes" read literally), each weighted by its zone's pixels | At every level both zones occupy, both curves are pulled to the same target value, so they collapse to `rung2id` (the preview's collapse rule would stop the batch). Where one zone has no pixels its curve is set by the prior alone (M6 plan 2.2). It tests nothing. |
| (b) Zone curves tied to one global F (a penalty λ‖F_m − F‖²) | It keeps the zone targets that cause the flattening and only shrinks them, so it interpolates from M6 to `rung2id` and "hurts less" is predictable. λ is a free knob that the preview would have to pick (a forking path). It does not separate the two factors. (λ → ∞ is `rung2id`, 1.2; the control `rung3bt` is the λ → ∞ end with anchored targets.) |
| (c) A blend of the zone and global targets, (1 − α) T + α T_m | The same problem as (b): one knob shrinks both factors together. Choosing α to match the global zone means has only one exact solution, α = 0 (the global target itself). |
| (d) A CLAHE-style clip limit on the zone histograms | It limits the slope, not the zone means, so the zones are still pulled toward equal brightness. Heavy clipping drives the target toward the identity (no enhancement). Another knob. |
| (e) Anchoring by an input gain per zone, T_m(2^δ x) | For δ < 0 it maps 1 below 1, which F (F(1) = 1 by construction) cannot follow. |
| (f) Learned or attached zone weights | Curve chasing (Rung 0.5, H3), as M6's D1. |

---

## 2. Design: `--rung3_target {zone, anchored}` and `--rung3_curves {free, tied}` (the defaults reproduce M6 exactly)

### 2.1 The anchored targets

```
Per training view k (constants, computed once in build on the CPU in float64; weights fixed at s_init, M6 D6):
h_k,m(b)   M6's zone-weighted histograms of the 1/4-size grey, m = sh, lit        (rung3.zone_histograms)
h_k(b)     the all-ones histogram of the same grey (= torch.histc's counts)         (zone_histograms, weights = 1)
T_k        = hist_target(CDF(h_k))          the global target; bit-identical to Rung 2's target for view k
T_k,m      = hist_target(CDF(h_k,m))        M6's zone target
mu_k,m(f)  = sum_b h_k,m(b) f(b) / sum_b h_k,m(b)      zone mean of a curve on the 255-point grid
beta_k,m   = the beta > 0 with  mu_k,m( T_k,m ^ beta ) = mu_k,m( T_k )
T*_k,m     = T_k,m ^ beta_k,m               the anchored zone target (float64; cast once to float32, as M6's
                                            targets); it replaces T_k,m everywhere
```

- **Bin b ↔ grid point b:** the same pairing the curve loss already uses between the HE-CDF and the target.
- **The root:** μ(T^β) falls continuously and strictly as β grows, from the zone's share with T > 0 (about 1) toward its share with T = 1 (about 0). So a root exists for any goal in between.
  - Bisection on ln β in [−6, 6] (β from 0.0025 to 403), 80 halvings, float64. Deterministic.
  - If the sign test fails, build stops with a message (2.4). Step 0 found no such view on any set.
- **An empty zone** (share π_k,m < 1e-6 in a view): β = 1. Its loss weight is 0 anyway, and M6's target there is 0.
- **The loss is M6's, with T* in place of T:**
  `L_curve,k = Σ_m π_k,m [ w(t) mse(L_k,m, T*_k,m) + λ smooth(L_k,m) + 0.5 ( mse(p_γ, F_m) + 0.01 mse(p_γ, T*_k,m) ) ]`, times 10 in the trainer.

**Properties:**
- T*(0) = 0; T* is non-decreasing and in [0, 1]; T* = 1 wherever T_k,m = 1.
- Each zone's target mean equals the global target's for that zone (to the bisection's precision, before the cast), so the targets' lit/shadow ratio is the global target's.
- Within a zone the shape is the zone's own CDF bent by β:
  - shadow β ≈ 1.6–3.4: darker at the zone's darkest levels, steeper through its upper levels;
  - lit β ≈ 0.3–0.7: brighter at its dark end.
  - Each zone's target still reaches 1 just above that zone's own range (1.3).
- **Reduces to Rung 2 only with equal zones.** With equal zone histograms (for example w ≡ ½), T_k,m = T_k and β = 1, so the anchored model is Rung 2's (unit test).
- **The average target moves.** In general the anchored targets do not average to the global target (1.2), unlike M6's, so even with tied curves the anchored model fits a different target than Rung 2.
- **Nothing new depends on s:** β is computed on each photo's own levels, like the targets, and the weights are exposure-aligned as in M6.

### 2.2 The tied control: `--rung3_curves tied` (variant `rung3bt`)

- **The model:** both zone curves share one θ [1, K], so F_sh = F_lit = F. The zone loss, the fixed weights, the shares and the targets are unchanged.
  - The weights sum to 1, so the pseudo-target is F(min(1, 2^{s_k} x)) on R, G and B.
  - Parameters: K + N + 1 (55, 76, 62, 69 and 63 for buu, chair, sofa, bike and shrub), as `rung2id`.
- **With `zone` targets it is `rung2id`:** the loss differs from `rung2id`'s by a constant (1.2), so the gradients are the same to float32 rounding. This is a regression test (section 3), not a run.
- **With `anchored` targets (`rung3bt`)** it fits one curve to Σ_m π_k,m T*_k,m. That is the anchored targets' shift of the average target, without any locality. Section 1.3's "tied control" column is its photo-only replay.
- **Why a string flag, not a bool:** `rescore_runs.py` passes each `MODEL_FLAGS` entry on as `--flag value` (`rescore_runs.py:85-87`), which suits a tyro `Literal`. A tyro bool takes the `--flag` / `--no-flag` form instead.

### 2.3 Everything else is `rung3`'s

- **Zones and weights:** M = 2; the guide (16-px blocks of the s_init-gained grey, centres at the 25th/75th percentiles); weights, shares and targets fixed per view at s_init.
- **Curves:** on Rung 2's 32 quadratic knots, identity init; one s_k per view (mean 0) and one γ shared by both curves; detached; per-channel application.
- **Training:** lr 1e-2 (curves and ρ) and 1e-3 (s), ExponentialLR to 1% over 10k steps; the 3DGS side unchanged.
- **Parameters:** `rung3b` 87, 108, 94, 101 and 95 (buu, chair, sofa, bike, shrub), as `rung3`; `rung3bt` as 2.2.

### 2.4 Refusals

Added next to M6's, in `Runner.__init__` (before any result file) and in build:
- `--rung3_target anchored` or `--rung3_curves tied` without `--rung3_zones 2`;
- a failed root (build, with the view and zone named).
- Other values of either flag are refused by tyro (`Literal`).

M6's refusals all still apply (attach, colour, prior, knot spacing, F init, s init, dark branch).

### 2.5 State, diagnostics and re-scoring

- **No new persistent buffer.**
  - `zone_targets` (already persistent in `curve_state.pt`) holds T*, so M6's `curve_state.pt` files still load.
  - A tied run's θ is [1, K]; the re-score rebuilds the same shape from `rung3_curves`.
- **New fields:** `target`, `curves` and `zone_betas` [N][M] in `rung2_state.json` and in `curves_step*.npz`.
- **Re-score:**
  - `rescore_runs.MODEL_FLAGS` and `diagnostics.MODEL_DEFAULTS` gain `rung3_target` (default `zone`) and `rung3_curves` (default `free`).
  - The re-score's build recomputes T* and β from the photos. The existing 1e-6 check of the stored `zone_targets` (`diagnostics.py:591-594`) covers T*, and with it β wherever 0 < T < 1.
  - No separate β check is needed (`_load_run_state` does not read `rung2_state.json`).
- **Sample figure:** as M6 (bike's view 29, plus `example_29_wlit.png`); the four-panel figure is unchanged.

### 2.6 Runner variants and roots

```
"rung3b":  ["--curve_model", "rung2", "--rung2_F_init", "identity", "--rung3_zones", "2", "--rung3_target", "anchored"]
"rung3bt": ["--curve_model", "rung2", "--rung2_F_init", "identity", "--rung3_zones", "2", "--rung3_target", "anchored",
            "--rung3_curves", "tied"]
```

- Both are added to `NOT_IN_RUNG0`. Both names fit `rescore_runs.RUN_RE` (`[a-z0-9]+`).
- **LOM runs:** both go to a new root, `results/rung3b/` (D6). M6's `results/rung3/` holds protected outputs and its own `runs.csv`.
- **Other sets:** the varying set goes to `results/vexp/` and `over_exp` (`rung3b` only) to `results/overexp/`, the roots that hold every run of those sets.

---

## 3. Code and tests (after Bart's OK; about a day, *inferred*)

The change is small: one build function, two flags, two variants, a preview mode and an analysis mode that reuses `--mode rung3`.

| File | Change |
|---|---|
| `rung3.py` | `anchor_targets(images, weights, zone_targets)` → (T*, β), and `build_zones(..., target="zone")`. With `zone` it returns today's dict, bit for bit. With `anchored` the dict's `targets` are T* and it adds `betas` [N, M]. The global histogram comes from `zone_histograms` with all-ones weights (histc-exact). `ZoneExposureCurve(..., curves="free")`: with `tied`, θ is [1, K] and every zone uses it. `summary()` adds `target`, `curves` and `zone_betas`. `rung2.py` is not changed. |
| `simple_trainer_ours.py` | `Config.rung3_target = "zone"` and `Config.rung3_curves = "free"` (`Literal`s); the refusals; `build_rung3` passes them and prints the β ranges. With the defaults, no new code runs. |
| `diagnostics.py`, `rescore_runs.py` | `MODEL_DEFAULTS`, `MODEL_FLAGS`; the state and npz fields. |
| `run_rung0.py` | variants `rung3b` and `rung3bt`; `NOT_IN_RUNG0` (its message also names `results/rung3b`); a docstring example. |
| `test_rung3.py` | the tests below (CPU). |
| `rung2_replay.py` | `--mode rung3b`: the preview (test 5) → `results/rung3b/preview/`. It reads M6's preview `numbers.json` (protected, read only) for the contrast table. |
| `rung2_ablation.py` | `"rung3_target": "zone"` and `"rung3_curves": "free"` in `EXPECTED_ALL["rung3"]` and in `CFG_DEFAULTS_ALL` (older `cfg.json` files lack them); `EXPECTED_ALL["rung3b"]` and `["rung3bt"]`; `--mode rung3b` (section 7); `results/rung3b` in `guard_out`'s roots; the preview hash as a constant once logged. |
| `protected.py`, CLAUDE.md rule 6, `.claude/settings.json` | `results/rung3b/preview/` once the preview is logged; the summaries once the results are written. |
| `docs/curve_estimation.md`, `CLAUDE.md` | "Rung 3b as built"; H4b and H4c; the flags, variants, root and repo map. |

**Tests, all before the batch (rule 3):**

1. **Unit tests** (CPU). Every test in `test_rung2.py` and `test_rung3.py` still passes. New:
   - **Default unchanged:** `build_zones(..., target="zone")` equals today's output bit for bit (same keys, `torch.equal`), and `curves="free"` builds today's model.
   - **Global target:** from the all-ones histogram it equals Rung 2's target for the view bit for bit (synthetic levels and three real training photos).
   - **Decomposition:** Σ_m π_k,m T_k,m equals T_k within 1e-6 for M6's zone targets (step 0 measured 1.2e-7).
   - **Anchoring:**
     - on the float64 T* before the cast, |μ_k,m(T*) − μ_k,m(T_k)| < 1e-9 for every view and zone;
     - T*(0) = 0; T* non-decreasing and in [0, 1]; T* = 1 wherever T_k,m = 1;
     - the stored float32 buffer is checked to 1e-6.
   - **Equal zones:** weights ≡ ½ give β within 1e-6 of 1, and M6's "two equal curves with constant weights are Rung 2" test passes with anchored targets (to 1e-6).
   - **Tied is Rung 2:** with `zone` targets and `curves="tied"`, against `ExposureCurve`:
     - the loss differs from `ExposureCurve.loss` by a view-dependent constant;
     - the gradients of θ, s and ρ agree within 1e-6 (several views; steps 0 and 3000; `low` and `over_exp`);
     - the pseudo-target agrees within 1e-6;
     - the parameter count is K + N + 1.
   - **Edge cases:** an empty zone gets β = 1; a constructed no-root case raises; `anchored` and `tied` are refused with one zone.
   - **Deterministic:** two builds are bit-identical.
   - **Loss:** returns the parts keys `cdf`, `pseudo`, `smooth` and `w_cdf`; the gradients are as in M6.
2. **CUDA:** no new GPU op (anchoring runs in build, on the CPU; tying is indexing). Re-run M6's CUDA check once with anchored constants and once with tied curves, moved to the GPU (equal to the CPU result).
3. **Regression** (curve side bit-identical, max |Δ| 0, as E5 and M6):
   - a 300-step `rung3` smoke (buu, seed 0) on LOM and on the varying set, against `results/rung3/smoke_m6/buu_rung3_seed0` and `results/vexp/smoke_m6/buu_rung3_seed0` (both exist on Bart's PC): F_sh, F_lit, s, γ, `exposures_by_step.csv`, every pseudo-target column;
   - a `rung2id` smoke against `results/vexp/smoke_e5/buu_rung2id_seed0`.
4. **Smokes** (300 steps, buu, seed 0, each re-scored with `--ref_root ../results/rung0`):
   - `rung3b` and `rung3bt` on LOM (`results/rung3b/smoke_m6b/`) and on the varying set (`results/vexp/smoke_m6b/`);
   - `rung3b` on `over_exp` (`results/overexp/smoke_m6b/`), only if that arm stays in.
   - **Check:**
     - 87 curve parameters for `rung3b` and 55 for `rung3bt`;
     - the curves strictly increasing, and identical for `rung3bt`;
     - |mean s| < 1e-5;
     - β in the state and npz, finite, equal to the preview's;
     - the re-score's rebuild matches the state;
     - minutes per run against `rung3`'s.
5. **Curve-only preview** (`rung2_replay.py --mode rung3b`; CPU; training photos only; no normal-light image read).
   - `rung2id`, `rung3b`, `rung3bt` and tied `rung3` are replayed for 10k steps per scene with the trainer's loader, model, optimisers, schedule and gauge. LOM in full; the varying set for the exposure check. About 8 min (*inferred*).
   - **Built-in checks:**
     - the `rung2id`, `rung3b` and tied-control replays reproduce section 1.3's numbers (ratios, splits, F at levels 1–64) within 1e-6. Step 0 used the same machinery, so a mismatch means the code differs from section 2.1;
     - tied `rung3` matches the `rung2id` replay's F within 1e-4 (report the gap).
   - **Report:**
     - all curves at levels 1–64; the split; γ; β per zone (median and range); zone shares;
     - s RMS against the `rung2id` replay;
     - the pseudo-targets' lit/shadow ratio for the photo, `rung2id`, `rung3bt`, `rung3b`, and `rung3` (from M6's preview, read only), with the views whose lighting order is reversed;
     - on chromatic pixels, the mean saturation and hue drift for `rung3b` − `rung3bt` (the predictions of 4.4) and for `rung3b` − `rung2id` (reported);
     - the all-view objective.
   - **Stop rule** (ask Bart before the batch if any holds):
     1. a curve is not strictly increasing (a bug);
     2. **collapse:** max |F_sh − F_lit| < 0.01 in every decision scene (3b would equal its tied control);
     3. **exposure:** s differ from the `rung2id` replay by more than 0.05 stops RMS in any scene, on either set;
     4. **manipulation check:** in any decision scene, `rung3b`'s pseudo-target lit/shadow ratio is more than 0.05 below `rung2id`'s (LOM). Step 0 measured −0.042 (sofa) and −0.040 (buu), so this passes, with 0.008–0.010 to spare.
   - **Nothing in the design changes after the preview.** Its numbers go in the log either way.
   - **Protecting the predictions:** the preview's log entry records the sha256 of `results/rung3b/preview/numbers.json`. `--mode rung3b` checks it, and the folder is then protected (rule 6, `protected.FINISHED`, the `ask` list).
6. **`rung2_ablation.py --mode rung3b --selftest`:** `rung3b` and `rung3bt` are both read from `rung2id`'s runs (their own runs do not exist yet). So every effect involving them is exactly 0, L_a = 0 and R′ = 1.

---

## 4. Pre-registered readings (logged before any code, once Bart confirms)

**General rules, as in M5, E5 and M6:**
- pair by seed, seeds 0–2;
- noise = sqrt(mean of the two arms' seed variances); an effect is real above 2× noise;
- pooled = the five-scene mean per seed, checked against pooled without shrub (say so if they differ); shrub never decides;
- raw and bm PSNR side by side.

**The 2×2:**

| | tied curves | free curves (locality) |
|---|---|---|
| **zone targets** (M6's) | `rung2id` (same gradients; 1.2) | `rung3` |
| **anchored targets** | `rung3bt` (new) | `rung3b` (new) |

- **L_z** = `rung3` − `rung2id`: locality with the zone-wise allocation. This is M6's H4 effect: −3.45 dB on LOM, −3.64 dB on the varying set.
- **L_a** = `rung3b` − `rung3bt`: locality with the global allocation kept.
- **A** = `rung3bt` − `rung2id`: the anchored targets' shift of the average target, with no locality.
- **Identity:** `rung3b` − `rung3` = L_a + A − L_z. This is the planning thread's H4c quantity.

**Arms:**
- `rung3b`, `rung3bt`: LOM in `results/rung3b/`; varying set in `results/vexp/`.
- `rung2id`: LOM in `results/rung2/` (M3 head-start runs); varying set in `results/vexp/` (M5 E1).
- `rung3`: LOM in `results/rung3/`; varying set in `results/vexp/` (M6).
- `detach`: context only.
- The earlier arms come from earlier code versions; the regression check (test 3) makes the comparison valid, as for E5 and M6.

### 4.1 H4b: locality with the global allocation kept (L_a = `rung3b` − `rung3bt`)

**Statement:** "With each zone's histogram-equalisation target raised to the power that gives that zone the global target's mean brightness, letting the two curves separate (mixed per pixel by M6's fixed brightness-zone weights) changes quality relative to the same targets with the curves tied, on LOM or the varying set."

- **Help, harm signals and verdict: M6's 4.1, applied to L_a.**
  - **Helps:** on either set, pooled bm PSNR higher, or pooled LPIPS lower, beyond 2× noise, with no harm signal.
  - **Harm 1:** any decision scene's bm PSNR below −2× noise, on either set.
  - **Harm 2:** pooled bm PSNR lower, or pooled LPIPS higher, beyond 2× noise, on either set.
  - **Harm 3:** on LOM, the mean over buu, chair, sofa and bike of the per-scene relative change in `rel_l1_pseudo` (`rung3b` against `rung3bt`) above +20% (D5 of M6).
  - **Harm 4:** on the varying set, `rung3b`'s pooled leak above 0.1, or its pooled s_k slope outside −0.9 to −1.1. The leak pairs each `rung3b` varying run with the `rung3b` LOM run of the same seed.
  - **Verdict:** "helps" if a help criterion is met and no harm fires; "hurts" if a harm fires and there is no help; "mixed" if both; "no effect" otherwise.
- **Direction not predicted.** The global allocation is kept, but the within-zone shapes differ from the tied curve's, partly through saturation (1.3), and their effect on bm PSNR is unknown.
- **Bike's bar:** set by `rung3b`'s and `rung3bt`'s own seed sds, both unknown until the batch.
  - For scale: `rung2id`'s LOM sd is 0.002 dB, and M6's bike pair noise (`rung3` − `rung2id`) was 0.078 dB.
  - If both new arms are as stable as `rung2id`, harm 1 fires on almost any bike drop. The rule is kept for comparability with M5, E5, H1 and M6, and the results report the size of any drop.
- **Reported with it (not decided):** `rung3b` − `rung2id` with the same signals (the practical comparison against the base), and A.

### 4.2 H4c: the share of M6's locality loss that disappears (R′)

**Statement:** "M6's loss comes from the brightness allocation of its zone targets: when the targets give each zone the global target's mean brightness, letting the curves separate costs much less than it did in M6, on LOM and on the varying set."

- **Quantities, per set, on pooled bm PSNR, paired by seed:**
  - L_z and L_a, each the mean over seeds of the paired difference;
  - R′ = 1 − L_a / L_z, the share of M6's locality loss that disappears;
  - the interaction I = L_a − L_z, per seed `rung3b` − `rung3bt` − `rung3` + `rung2id`. Its noise is sqrt(half the sum of the four arms' seed variances), the M-series convention extended to four arms.
- **Readings:**
  - **Explained:** on both sets, I > 2× noise and R′ ≥ 0.75.
  - **Partly explained:** I > 2× noise on at least one set, and not "explained".
  - **Not explained:** I is not above 2× noise on either set (say "worse" if it is below −2× on both).
  - **Not testable:** the preview's manipulation check failed and the batch ran anyway on Bart's decision.
- **Prediction (logged with the readings, before any code): "explained."** Basis (*inferred* from photo-only numbers):
  - section 1.2;
  - 1.3's replay, where locality's own contrast effect under the anchored targets (`rung3b` − tied control) is 75–95% smaller than M6's (`rung3` − `rung2id`) in the decision scenes. Sofa's is the smallest margin (75%).
- **Why R′ ≥ 0.75** (D3): it allows locality under the anchored targets up to a quarter of M6's loss (about 0.9 dB pooled) while the allocation is still the main cause.
- **Reported with it:**
  - the planning thread's quantities: Δ_rec = `rung3b` − `rung3`, Δ_M6 = `rung2id` − `rung3`, and R = Δ_rec / Δ_M6;
  - the full 2×2, per scene and pooled, for every metric, with A;
  - per scene: L_a, L_z, R′, the split and the photo-only contrast effects (1.3). If the cause is right, recovery should be largest where M6 lost most: buu, chair, sofa (*inferred*; reported, not a reading).

### 4.3 Bike's hue (on H4b's contrast, L_a)

- **Fixes:** bike's LOM hue error falls (`rung3b` against `rung3bt`) by more than 2× noise, does not rise beyond 2× on the varying set, and bike's bm PSNR (L_a) does not fall beyond 2× on either set.
- **Fixes at a cost:** the hue falls as above, but bike's bm PSNR falls beyond 2× on either set.
- **No fix:** anything else.
- *Inferred, not a reading:* "no fix" is the likely outcome. In the 1.3 replay, bike's lit curve lifts levels 1–4 a little more than the tied curve (71, 91, 124 against 68, 88, 121), and its shadow curve a little less (65, 84, 117). 3b is not built to fix the hue. The preview's hue drift gives the logged direction (4.4).
- **Also reported:** `rung3b` − `rung2id`, and `rung3b` − `rung3` (M6 took bike from 33.6° to 23.4°).

### 4.4 Mechanism check (on H4b's contrast, L_a)

- **The rule is M6's,** with the preview's comparison `rung3b` − `rung3bt`.
  - A decision scene gets a saturation prediction if its preview change in mean pseudo-target saturation on chromatic pixels is at least 0.02 in size; the predicted direction is that change's sign.
  - The check is the LOM validation saturation ratio, `rung3b` − `rung3bt`.
- **Hue:** bike gets a hue prediction if its preview hue drift changes by at least 1°.
- **Readings:** as predicted, partly, not as predicted, no prediction (M6 4.3). With small curve differences, "no prediction" is possible (*inferred*).
- **The directions come from the preview** (no normal-light image read) and are logged with its sha256 before the batch. M6 read "as predicted"; this repeats the test on a second design.

### 4.5 Reported without a decision

- **Metrics:** every metric on both sets, per scene and pooled, for `rung3b`, `rung3bt`, `rung2id`, `rung3` and `detach`. Also hue error, angle error, saturation ratio, pseudo-target bm PSNR, dark fit, Gaussians and minutes per run.
- **Other contrasts:** A and `rung3b` − `rung2id`, with M6's help and harm signals, as context.
- **Curves:** all four models' curves at levels 1–64, γ, β (median and range per zone), the zone shares, and the split.
- **Exposure:** s against `rung2id`'s at the same seed (max |Δs| and the drift from s_init).
- **Contrast:** the pseudo-targets' lit/shadow ratio (preview) for the photo, `rung2id`, `rung3`, `rung3bt` and `rung3b`, next to the GT ratios already measured in M6 (1.33–1.70; no new GT read).
- **Curve loss** at 10k, from two sources as in M6 (different objectives, side by side).
- **Exploratory H1 rule,** `rung3b` − `detach` on LOM. It changes neither H1 nor H1b.
- **`over_exp`** (if run; exploratory): `rung3b` − `rung2id` and `rung3b` − `rung3`, and the H1 rule against `detach` there.
  - No direction is predicted, and there is no tied control on `over_exp`, so these effects are not attributed to locality.
  - M6 gained +0.56 dB there, so `rung3b` − `rung3` says whether that gain came from the flattened zone contrast (1.3's last bullet).
- **A3** (separate plan, `A3_oracle_budget_plan.md`, run after this plan's step-1 commit): the oracle error budget. Its O-R3 − O-R2 bounds what any two-zone model of this class could gain on LOM with perfect targets. It decides nothing here.

### 4.6 What happens after the verdicts

- **No default changes before the freeze.** The report's model stays Rung 2: H1 on `cdf` (not supported) and H1b on `rung2id` (supported), side by side.
- **H4c's verdict goes into the report's M6 section** as the test of its explanation.
  - **"Explained":** the report says M6's loss comes from the zone targets' brightness allocation (every zone equalised to a mean near 0.45), not from letting the curves separate as such.
  - **"Partly explained":** both parts are reported with their sizes.
  - **"Not explained":** M6's post hoc explanation is withdrawn. Two candidates remain (*inferred*):
    - locality itself;
    - the within-zone stretch the power keeps, since each zone's target still saturates just above that zone's own range (1.3).
- **If H4b "helps",** it is a finding about local tone with a contrast-keeping target, reported as such, not a new default chosen after seeing the results.

---

## 5. What M6b can and cannot show (state it in the results)

**Can show:**
- whether M6's loss comes from the zone targets' brightness allocation, with the average target held fixed by the 2×2 (H4c);
- whether letting the curves separate changes quality when the targets keep the global allocation, against a tied control with the same targets (H4b);
- whether it keeps Rung 2's exposure handling and the consistency limit.

**Cannot show:**
- **The power also bends the shape and keeps each zone's saturation.**
  - It anchors each zone's mean, changes the within-zone shape, and leaves each zone's target reaching 1 just above that zone's own range (1.3).
  - So H4c tests this anchoring, not every contrast-keeping target. Another anchoring family could behave differently.
- **Locality is weaker in 3b.**
  - Its curve split (0.05–0.16 in the decision scenes; bike 0.049) is 28–42% of M6's (0.34–0.39; bike 0.18).
  - So a "no effect" for H4b may mean a weaker local model, not that locality cannot matter. The results report the split next to the verdict.
  - A3 bounds what any two-zone model of this class could gain with perfect targets.
- **The tied control is not a candidate.** `rung3bt` isolates the average-target shift; it is not offered as an improvement, and its quality is reported, not interpreted.
- **One configuration.** M = 2, a 16-px block, the 25th/75th-percentile centres, one shared γ and the zone-mean anchor are fixed now and not tuned.
- **Not tested:** learned or attached weights, and the per-scene saturation mismatch (M6 1.3).
- **Two measures of contrast.** The anchor uses the grey histogram (the curve loss's own quantity), while M6's ratio is measured on the per-channel pseudo-targets. They are close (1.3), not the same.
- **Generality:** five LOM scenes; the varying set has the same scenes and GT.
- **Seeds** re-test mainly the 3DGS randomness (the weights and β do not depend on the seed).

**Detection limits:**
- **H4b:** the reference arm is now `rung3bt`, whose seed sd is unknown until the batch. For scale, `rung2id`'s LOM seed sd for bm PSNR is buu 0.197, chair 0.218, sofa 0.400, bike 0.002, shrub 0.010, and 0.071 dB pooled (M6 plan section 5).
- **H4c:**
  - The pooled pair noise of `rung3` − `rung2id` is 0.077 dB on LOM and 0.117 dB on the varying set (*measured*: M6's effects divided by their ×noise).
  - The four-arm interaction's noise should be about √2 times a two-arm noise (*inferred*). So H4c's 2× bar is about 0.2–0.35 dB, against up to 3.5 dB of possible recovery.

---

## 6. Runs, roots and commands

**Batch:** 60 runs, plus 15 optional.
- **Time:** about 5 h, or about 6.3 h with `over_exp` (*inferred*).
  - M6's 45 `rung3` runs took 3 h 52 min including re-scoring, at 4.0–5.2 min per run (shrub 6.4–8.9).
  - `rung3bt` evaluates both zone terms, so it should cost about the same.
  - The anchoring adds under a second per run, in build.
- **Launch:** Bart launches it with `/run-batch`, or Claude does on his explicit request, with M5's stay-awake helper (Rung 0 lost 11 h to sleep, M5 1 h 44 min). It runs overnight.

From `examples/`, in this order:

```
python run_rung0.py --root ../results/rung3b --variants rung3b rung3bt --seeds 0 1 2
python run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp --variants rung3b rung3bt --seeds 0 1 2
python run_rung0.py --exp_name over_exp --root ../results/overexp --variants rung3b --seeds 0 1 2      (optional)
```

**Re-score** (about 10 s per run; in the launcher, as M6 did):
```
python rescore_runs.py --root ../results/rung3b --ref_root ../results/rung0
python rescore_runs.py --root ../results/vexp --ref_root ../results/rung0
python rescore_runs.py --root ../results/overexp --ref_root ../results/rung0      (if run)
```

**Smokes** (step 3):
```
python run_rung0.py --root ../results/rung3b/smoke_m6b --variants rung3b rung3bt --scenes buu --seeds 0 --max_steps 300
python run_rung0.py --root ../results/rung3/smoke_m6b --variants rung3 --scenes buu --seeds 0 --max_steps 300
python run_rung0.py --data_root ../data/LOM_vexp --root ../results/vexp/smoke_m6b --variants rung2id rung3 rung3b rung3bt --scenes buu --seeds 0 --max_steps 300
python run_rung0.py --exp_name over_exp --root ../results/overexp/smoke_m6b --variants rung3b --scenes buu --seeds 0 --max_steps 300
```
- The `rung3` smokes are the regression runs against `smoke_m6`, and the `rung2id` smoke the one against `smoke_e5` (test 3).
- `smoke*` folders are git-ignored.

---

## 7. Analysis

**`rung2_ablation.py --mode rung3b`** → `results/rung3b/summary/`. It generalises `--mode rung3`.
- **Arms:** `rung3b`, `rung3bt`, `rung2id`, `rung3` and `detach` (context) per set; `rung3b`, `rung3`, `rung2id` and `detach` on `over_exp` if run.
- **Effects,** paired by seed, on every metric and extra:
  - L_a (H4b), L_z, A, `rung3b` − `rung2id` and `rung3b` − `rung3`;
  - the interaction I with its four-arm noise;
  - `rel_l1_pseudo`, with harm 3's per-scene changes (`rung3b` against `rung3bt`).
- **H4c's numbers:** R′ and I per set, and R as the planning thread defined it.
- **Mechanism:** leak, pooled s_k slope, s drift, max |Δs| against `rung2id`.
- **Curves:** `rung3b`'s two curves, `rung3bt`'s curve, `rung3`'s two curves and `rung2id`'s F at levels 1–64; γ; β; zone shares; split.
- **Readings:** those of section 4, printed as decisions. For 4.4 it reads the predicted directions from `results/rung3b/preview/numbers.json`, refuses to run if they are missing, and stops if its sha256 differs from the logged one (a constant in the script).
- **Selftest (test 6):** `rung3b` and `rung3bt` read from `rung2id`'s runs.
- **Figures:**
  - per scene, the curves of `rung3b`, `rung3bt`, `rung3` and `rung2id`;
  - the lit/shadow ratio per scene (photo, `rung2id`, `rung3`, `rung3bt`, `rung3b` from the previews; GT from M6 section 2);
  - bike's view 29 (input, w_lit, the pseudo-targets of `rung2id`, `rung3`, `rung3bt` and `rung3b`, GT);
  - the 2×2 bars per scene (L_z, L_a, A).

**Exploratory H1 rule** (the tested `h1` mode):
```
python rung2_ablation.py --mode h1 --a rung3b --a_roots ../results/rung3b ../results/rung2 --b detach --b_roots ../results/rung0 --official_roots ../results/rung0 --extra rung2id --title "M6b, exploratory" --out ../results/rung3b/summary_h1
```
On `over_exp` (if run): `--a_roots ../results/overexp --b_roots ../results/overexp --official_roots ../results/overexp --exp_name over_exp --out ../results/overexp/summary_m6b`.

**Write-up:** one log entry per step, and `Implementation_guides/M6b_results.md` with a "What the final report says" section.

---

## 8. Steps and schedule

### 8.1 Steps

**Step 0: check this plan against the code, then stop.** **Done 2026-12-01** (Claude Code on Bart's PC; log entry "M6b step 0").
- Read `CLAUDE.md`, this plan, the last log entries and `M6_results.md`.
- Checked every claim about the code: `build_zones`, `zone_histograms`, `hist_target`, the re-score's target check, `MODEL_FLAGS`/`MODEL_DEFAULTS`, the runner's guards, `--mode rung3`'s arms and selftest, test 3's smoke folders.
- Re-ran the quick check with the trainer's loader and added a faithful 10k replay (1.3).
- Found the decomposition and the average-target confound (1.2), the saturation effect (1.3) and smaller gaps. Bart chose the control arm, A3 and the freeze date (section 11).

**Step 1: log the decisions and readings, before any code.** **Done 2026-12-02** (log entry "M6b step 1"; section 4 confirmed by Bart as written).
- One `/log-experiment` decision entry: the design (section 2, with Bart's choices on section 11) and section 4 as Bart confirms it, including H4c's prediction.
- `CLAUDE.md`: H4b and H4c in the goal section; the Rung 3 row gets "3b planned".
- **Bart commits this plan with that entry before any 3b code,** so the pre-registration has a git timestamp. A3's predictions are logged only after this commit.

**Step 2: code and unit tests** (section 3, tests 1–2). **Done 2026-12-02** (log entry "M6b step 2"). As in M6, the preview mode (`rung2_replay.py --mode rung3b`) is written in step 3 and the analysis mode (`rung2_ablation.py --mode rung3b`) in step 4.

**Step 3: regression, smokes, preview** (tests 3–5). **Done 2026-12-02** (log entry "M6b step 3"). The step-0 built-in check ran at step 0's printed precision, because step 0 kept no unrounded values.
- Log the preview, its stop rule and 4.4's predicted directions with the sha256 in one entry.
- Protect `results/rung3b/preview/`.
- Ask Bart before the batch.

**Step 4: batch** (section 6), overnight. While it runs (CPU only; no edits to files the trainer imports): `--mode rung3b` and its selftest (test 6), and A3.

**Step 5: analyse and report.**
- Apply the readings as logged; log entries; `M6b_results.md`.
- `CLAUDE.md`: the rung table, repo map, H4b and H4c.
- Protect the outputs (`results/rung3b/summary/`, `summary_h1/`, `results/overexp/summary_m6b/`, `M6b_results.md`).
- Propose the commits; send Wei the headline.

### 8.2 The other plan

Bart runs the other plan only after M6b's batch (decided 2026-12-01). It is E7 (a colour-blend variant), E8 (50k-step runs, about 15 h) and V1 (novel-view videos); see `docs/M6/E7_E8_V1_plan.md` in the project files.
- **The GPU** is M6b's until the batch and its re-scoring finish (expected Fri 4 Dec morning). E8 can run from Fri night. The STOP-file interleaving of the planning draft is no longer needed.
- **E7** edits `rung2.py` and the trainer's colour choices. It starts after the 3b batch, so the two code changes are tested one at a time.
  - 3b does not touch `rung2.py`.
  - 3b does change `rung2_ablation.py`'s `EXPECTED_ALL` and `CFG_DEFAULTS_ALL`, `diagnostics.MODEL_DEFAULTS` and `rescore_runs.MODEL_FLAGS`, so E7 builds on 3b's versions of those files.
- **The other plan's names,** kept out of 3b: variant `rung2idmix` (E7), roots `results/long50k/` (E8) and `results/final_figures/` (V1).
- **Trainer files:** step 2 edits `simple_trainer_ours.py`, `rung3.py`, `diagnostics.py`, `rescore_runs.py` and `run_rung0.py`. No batch that runs from `examples/` may run while those are being edited, and none of them is edited while such a batch runs (M6 step 4's rule).

### 8.3 Schedule (*inferred*)

| When | What |
|---|---|
| Tue 1 Dec, evening | This plan; step 0 done (1.3) |
| Wed 2 Dec | Bart settles section 11 and approves section 4; step 1 (log, `CLAUDE.md`, commit); start step 2 |
| Thu 3 Dec | Finish step 2 (tests 1–2); step 3 (regression, smokes, preview, predictions logged); **3b batch overnight** (about 5 h, 6.3 h with `over_exp`) |
| During the batch | `--mode rung3b` and its selftest; A3 (its predictions logged first) |
| Fri 4 Dec | Analysis and readings (log); A3 results. The other plan gets the GPU from Fri night |
| Sat 5 Dec | `M6b_results.md`, `CLAUDE.md`; message Wei |
| Sun 6 Dec | Slack for a failed run or a fix |
| **Mon 7 Dec** | **Freeze** (D5) |
| 8–18 Dec | Report |

### 8.4 If time runs short, drop in this order

1. The `over_exp` arm (15 runs).
2. The figures beyond the curves and the 2×2 bars.
3. The varying-set arms (30 runs). H4b and H4c are then judged on LOM only (H4c can then read at most "partly explained"), and the results say so.
4. If the LOM arms cannot start by Sat 5 Dec, Rung 3b is reported as designed and previewed but not run. The preview's contrast numbers are still a photo-only test of the mechanism.

Never keep `rung3b` on a set without `rung3bt`: the readings need both. Seeds are never dropped.

---

## 9. Risks

1. **Bike's bar** (4.1): if the new arms are as stable as `rung2id` (sd 0.002 dB), harm 1 and 4.3's cost test fire on almost any bike drop, so H4b can read "mixed" or "hurts" on bike alone. The rule is kept for comparability; the results report the size.
2. **The bent shapes** (*inferred* costs; H4b and 4.3 measure them):
   - β_sh up to 3.35 lowers the shadow curve below the tied curve at the deepest levels (buu level 8: 76 against 84). Saturation then pulls it up at the zone's upper levels (buu level 32: 215 against 203).
   - β_lit of 0.3–0.7 lifts the lit zone's dark end in buu, sofa and bike, so dark lit objects may desaturate a little more.
   - Either could cost bm PSNR or hue.
3. **Weaker locality** (section 5): report the split with the verdict.
4. **Cross-view consistency** (harm 3): M6 reached +16.4% against the +20% limit. 3b's smaller split should give less (*inferred*); it is measured against `rung3bt`.
5. **The other plan** waits for M6b (8.2).
6. **Code on the critical path:** the change is small (one more flag than the planning draft), and the analysis reuses `--mode rung3`. If the analysis slips, the batch still runs and waits. No run is read before the selftest passes.
7. **Forking paths:** one configuration, fixed in this plan before any code: the zone-mean anchor, the power family, the tied control, the thresholds of section 4 and the stop rule. Nothing is retuned after the preview, the batch or A3.
8. **The pre-registration record:** the plan and the step-1 entry are committed before any code, the preview's predictions are hashed and protected, and A3 runs only after that commit.
9. **Sleep and GPU nondeterminism:** as before. Compare by seed, never single runs, and keep the PC awake overnight.
10. **The confound is handled by a control, not removed.** `rung3bt` is fitted to an average target no method would use. If it differs from `rung2id` a lot, the 2×2 still separates the parts, but the report must explain A.

---

## 10. For Wei (the next update)

- **M6's negative result had a post hoc explanation; Rung 3b tests it with a pre-registered causal prediction.** The local model stays the same, and only the zone targets change: each is anchored to the brightness the global target gives that zone.
- **M6's zone targets average exactly to the global target.** So M6 with its two curves tied is our base model, and M6's whole loss came from letting the curves separate. The anchored targets shift that average, so a tied control (the same targets, one shared curve) separates locality from that side effect: a 2×2 design.
- **A photo-only check already shows the mechanism.**
  - Zone-wise equalisation sets every zone's target mean near 0.45, however lit the zone is: lit/shadow ratio about 1.0, against 1.8–2.9 for the global target.
  - Anchoring restores 87–118% of the lost contrast and still leaves two distinct curves.
- **Two readings:**
  - H4c: how much of M6's locality loss disappears with anchored targets? Predicted "most".
  - H4b: does locality with the allocation kept help or hurt against the tied control? No direction predicted.
- **Timing:** results about Fri 4 Dec, with the experiment freeze moved to Mon 7 Dec.

---

## 11. Decisions for Bart

| # | Decision | Recommended | Alternatives | Why |
|---|---|---|---|---|
| D1 | The Rung 3b design (**decided by Bart 2026-12-01: anchored**) | Anchored zone targets: each zone's HE target raised to the power that gives it the global target's zone mean (section 2) | Tie the zone curves to a global F (λ); blend zone and global targets (α); CLAHE-style clip limit | The only option that holds locality fixed and changes the brightness allocation with no free knob. The others shrink both factors together and need a tuned knob (1.4) |
| D2 | The anchor statistic (**confirmed by Bart 2026-12-02**) | The zone mean on the curve loss's grey histogram | The zone median; mean and spread (two numbers, needs a two-parameter family) | One number, solved exactly; it is the quantity M6's ratio measures, up to per-channel application |
| D3 | H4c's "explained" threshold (**confirmed by Bart 2026-12-02**) | R′ ≥ 0.75 on both sets, with the interaction beyond 2× noise | R′ ≥ 0.5 | Allows locality under the anchored targets up to a quarter of M6's loss (about 0.9 dB) while the allocation is still the main cause |
| D4 | The `over_exp` arm (**confirmed by Bart 2026-12-02**) | Include `rung3b` last, exploratory (15 runs, about 1.3 h) | Leave it out | M6 helped there although its targets flatten `over_exp` too (1.3), so 3b says where that gain came from. First to drop |
| D5 | The freeze (**decided by Bart 2026-12-01: Mon 7 Dec**) | Mon 7 Dec | Keep Sat 5 Dec | Two extra days for two plans that share one GPU |
| D6 | The LOM root (**confirmed by Bart 2026-12-02**) | A new `results/rung3b/` for both new variants | `results/rung3/` | M6's root holds protected outputs and its own `runs.csv`; a new rung-level root keeps M6 untouched |
| D7 | The tied control (**decided by Bart 2026-12-01: `rung3bt` on LOM and the varying set**, with H4b on L_a and H4c on R′) | As decided | LOM only; no control | The anchored targets shift the average target (1.2). Without the control, H4b cannot attribute a change to locality |
| D8 | A3, the oracle error budget (**decided by Bart 2026-12-01: run after the step-1 commit**) | As decided | Before the commit; not at all | It bounds what any local or colour model could gain with perfect targets. Running it after the commit means M6b's readings cannot be shaped by GT |
