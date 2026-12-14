**TABLE VII.** Model Variants

| Code name | Readable name | What it changes | Used in |
|:---|:---|:---|:---|
| *Luminance-GS and its cells* | | | |
| `official` | Luminance-GS (official code); its runs are named baseline | nothing: the reference | Rung 0, M1, M5 |
| `detach` | Luminance-GS with a detached pseudo-target | the pseudo-target is detached from the image loss | Rung 0, M1, M5, E8, E9 |
| `frozenbasis` | Luminance-GS with a frozen color basis (Rung 0.5) | the per-view color basis frozen at RGB | Rung 0.5 |
| `detachcurve` | Luminance-GS with the curve detached in the pseudo-target (Rung 0.5) | only the curve detached inside the pseudo-target | Rung 0.5 |
| `detachexp` | Luminance-GS with a detached pseudo-target and the exposure-aware dark branch | `detach`, with the dark render scaled by the measured exposure | M2 |
| *OneCurve-GS (Rung 2) and its ablations* | | | |
| `rung2` | OneCurve-GS, HE-CDF initialization | one shared curve F and one exposure per view; F starts at the HE-CDF | M3, M5, E8, E9 |
| `rung2exp` | OneCurve-GS (HE-CDF initialization) with the exposure-aware dark branch | `rung2`, with the dark render scaled by 2^(−s_k) | M3 |
| `rung2id` | OneCurve-GS, identity initialization | `rung2`, with F starting at the identity | M3 5.3, M5, E8, E9 |
| `rung2idexp` | OneCurve-GS (identity initialization) with the exposure-aware dark branch | `rung2id`, with the dark render scaled by 2^(−s_k) | M5 |
| `rung2att` | OneCurve-GS with attached exposures | `rung2`, with the image loss reaching the s_k | M5 |
| `rung2noprior` | OneCurve-GS without the shape prior | `rung2` without the γ shape prior | M5 |
| `rung2idlum` | OneCurve-GS, luminance color mode | `rung2id`, F on the gray level, RGB scaled by the ratio | E5 |
| `rung2idmix` | OneCurve-GS, half-blend color mode | `rung2id`, half RGB and half luminance | E7 |
| *Two-zone curves (Rung 3 and 3b)* | | | |
| `rung3` | two-zone curves (Rung 3) | `rung2id`, with two zone curves mixed per pixel | M6 |
| `rung3b` | two-zone curves with anchored targets, free (Rung 3b) | `rung3`, with anchored zone targets | M6b |
| `rung3bt` | two-zone curves with anchored targets, tied (Rung 3b) | `rung3b`, with the two curves tied (control) | M6b |
| *Future-work pilot (E10): fixed targets on `rung2id`* | | | |
| `enhraw` | E10's fixed target: raw Zero-DCE | `rung2id` trained on raw Zero-DCE outputs as fixed targets | E10 |
| `enhfit` | E10's fixed target: Zero-DCE through the shared curve | `rung2id` trained on Zero-DCE fitted through the shared curve | E10 |
| `enhfitrgb` | E10's fixed target: Zero-DCE through the shared curve, per channel | as `enhfit`, fitted per channel | E10 |
| `r2idfix` | E10's fixed target: rung2id's own target, frozen | `rung2id` trained on its own targets, frozen (control) | E10 |

Note: Every variant with runs, by its code name as in the figures and tables, with its readable name. "What it changes" is relative to the variant named in it, or to the official code. The exact flags are in Appendix A.  
