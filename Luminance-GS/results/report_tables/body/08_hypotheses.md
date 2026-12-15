**TABLE VIII.** Hypotheses and Pre-Registered Decision Rules

| ID | Claim | Comparison; metric | Decision rule | Logged prediction |
|:---|:---|:---|:---|:---|
| *Rung 0.5: fixed in `Rung0.5_diagnostics_plan.md`, 2026-10-23* | | | | |
| old H3 | A fixed RGB color basis removes the hue flips and explains most of the `detach` gain | Rung 0.5 2×2 (basis × curve detach), LOM; share of the bm `detach` gain, pooled | Supported if freezing the color basis explains about 75% or more of the bm detach gain where that gain is real, or removes the hue flips. | — |
| *M3: fixed in `M2_rung2_plan.md` 6.5, 2026-11-11* | | | | |
| H1 | On LOM, Rung 2 matches `detach` within the detectable effect | `rung2` − `detach`, LOM; bm PSNR, SSIM and LPIPS per decision scene | Supported if, in each of buu, chair, sofa and bike, bm PSNR is not below −2× noise and SSIM and LPIPS are not worse beyond 2× noise (12 checks). | — |
| H2 | On the varying set, Rung 2 beats `detach` | curve-model main effect, ±1 (2×2); bm PSNR, pooled | Supported if the pooled curve-model main effect on bm PSNR is real and positive, LPIPS is not worse beyond noise, and the effect is positive in most informative scenes; between 1× and 2× noise, more seeds before concluding. | — |
| *M5: fixed in log 2026-11-24, "M5 readings"* | | | | |
| H1b | The identity-init variant meets the H1 rule on fresh seeds 3–5 | `rung2id` − `detach`, LOM, seeds 3–5; bm PSNR, SSIM and LPIPS per decision scene | The H1 rule's 12 checks, with the noise of seeds 3–5 only; it does not change H1. | — |
| H1-over | The H1 rule holds on LOM's overexposure set | `rung2` − `detach`, over_exp; bm PSNR, SSIM and LPIPS per decision scene | The H1 rule for `rung2` − `detach` on the overexposed photos, reported next to the low-light verdict, never merged with it. | — |
| H2b(a) | The identity init helps on the varying set | init main effect, ±1 (2×2); bm PSNR, pooled | Confirmed if the init main effect (four-cell noise) on pooled bm PSNR is real and positive with LPIPS not worse; within 2×: not confirmed; real and negative: reversed. | — |
| H2b(b) | The H2 rule holds for the identity-init variant | curve-model main effect with `rung2id`, ±1 (2×2); bm PSNR, pooled | H2's rule with the identity-init cells; between 1× and 2× noise reads "inconclusive", with no extra seeds. | — |
| H3 | Sending the image loss into the exposures s_k changes quality | `rung2att` − `rung2`, LOM; bm PSNR, pooled | Helps: on either set, pooled bm PSNR higher or LPIPS lower beyond 2× noise. Harm signals: a decision scene's bm PSNR, bike's hue, the leak, the s_k slope. Verdict: helps, hurts, mixed or no effect. | — |
| *E5: fixed in `E5_luminance_plan.md` 4, 2026-11-25* | | | | |
| E5<sup>a</sup> | Applying F to luminance fixes bike's hue without a cost | `rung2idlum` − `rung2id`; hue error (°), bike, ±1 | Fixes: bike's hue error on the ±1 set falls beyond 2× noise and no decision scene loses bm PSNR beyond 2× on LOM or ±1; fixes at a cost: the hue falls but a scene loses; otherwise no fix. | — |
| E5 adopt<sup>a</sup> | E5's adoption rule: `rung2idlum` replaces `rung2id` as M6's base | `rung2idlum` − `rung2id`, LOM; SSIM, pooled | `rung2idlum` replaces `rung2id` as M6's base only if E5 fixes and pooled SSIM and LPIPS are not worse beyond 2× noise on either set. | — |
| *M6: fixed in log 2026-11-26, "M6 step 1"* | | | | |
| H4 | Rung 3 (two zone curves, mixed per pixel) changes quality | `rung3` − `rung2id`, LOM; bm PSNR, pooled | Help: on either set, pooled bm PSNR higher or LPIPS lower beyond 2× noise; four harm signals (a decision scene's bm PSNR, the pooled metrics, the pseudo-targets' error, the leak and s_k slope). Verdict as for H3. | — |
| *M6b: fixed in log 2026-12-02, "M6b step 1"* | | | | |
| H4b | With anchored targets, letting the two curves separate changes quality | `rung3b` − `rung3bt`, LOM; bm PSNR, pooled | H4's help rule and four harm signals, applied to L_a = `rung3b` − `rung3bt`. | — |
| H4c | M6's loss comes from its zone targets' brightness allocation | interaction (`rung3b` − `rung3bt`) − (`rung3` − `rung2id`), LOM; bm PSNR, pooled (four-arm noise) | Explained: on both sets, the interaction I = L_a − L_z exceeds 2× its four-arm noise and R′ = 1 − L_a/L_z is at least 0.75; partly: I beyond 2× on one set; not explained: on neither. | explained |
| *E8 and E9: fixed in log 2026-12-03, "E7/E8/E9/V1 step 1"* | | | | |
| E8 R1 | `rung2id`'s 10k gain over `rung2` closes with a 50k budget | `rung2id` − `rung2` at 50k (Δ50); bm PSNR, pooled (four decision scenes) | Δ50 against Δ10 = +0.540 dB: closes if Δ50 is within ±2× noise and smaller than 0.27 dB in size; otherwise inconclusive, shrinks, persists or reverses. | closes |
| H2 ±2 | H2's rule replicates at ±2 stops | `rung2` − `detach`, ±2; bm PSNR, pooled | H2's rule at ±2 stops, on the shared dark-branch column. | — |
| E9 I | Rung 2's advantage over `detach` grows with the exposure spread | (`rung2` − `detach`)@±2 − (`rung2` − `detach`)@±1; bm PSNR, pooled (four-arm noise) | Grows if I exceeds 2× its four-arm noise; shrinks if below −2×; otherwise no change. | grows |

Note: The confirmatory readings, each with the rule and any prediction fixed before its runs, grouped by the plan or log entry that fixed them. bm PSNR: brightness-matched PSNR. Noise: the square root of the mean of the arms' seed variances, effects paired by seed; "beyond 2×": larger than twice that noise. ±1, ±2: the varying-exposure sets (training-view gains up to ±1 and ±2 stops). The outcomes are in Table XIII; the exploratory readings are in Appendix C.  
<sup>a</sup> Cited from the plan. The final scorecard cites the research-log entry “log 2026-11-25 (E5 readings)”, which holds the same rules but was committed after E5's first run; the plan section was committed before it (Table XXXVII).  
