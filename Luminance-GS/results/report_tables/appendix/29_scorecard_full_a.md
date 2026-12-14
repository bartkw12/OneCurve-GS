**TABLE XXIX.** Every Reading: Results

| ID | Comparison | Metric | Effect | Noise | × | Verdict |
|:---|:---|:---|:---:|:---:|:---:|:---|
| *Confirmatory* | | | | | | |
| H1 | `rung2` − `detach`, LOM | bm PSNR, bike (the check that fails) | −0.15 | 0.04 | −3.8× | not supported |
| H2 | curve-model main effect, ±1 (2×2) | bm PSNR, pooled | +2.11 | 0.40 | +5.3× | supported |
| H1b | `rung2id` − `detach`, LOM, seeds 3–5 | bm PSNR, pooled | +0.37 | 0.10 | +3.7× | supported |
| H1-over | `rung2` − `detach`, over_exp | bm PSNR, pooled | −1.26 | 0.07 | −17.6× | not supported |
| H2b(a) | init main effect, ±1 (2×2) | bm PSNR, pooled | +0.61 | 0.12 | +5.1× | confirmed |
| H2b(b) | curve-model main effect with `rung2id`, ±1 (2×2) | bm PSNR, pooled | +2.72 | 0.40 | +6.8× | supported |
| H2 ±2 | `rung2` − `detach`, ±2 | bm PSNR, pooled | +4.07 | 0.40 | +10.1× | replicates |
| E9 I | (`rung2` − `detach`)@±2 − (`rung2` − `detach`)@±1 | bm PSNR, pooled (four-arm noise) | +1.98 | 0.66 | +3.0× | grows |
| H3 | `rung2att` − `rung2`, LOM | bm PSNR, pooled | +0.08 | 0.05 | +1.5× | no effect |
| E5 | `rung2idlum` − `rung2id` | hue error (°), bike, ±1 | −17.67 | 3.99 | −4.4× | fixes at a cost |
| E5 adopt | `rung2idlum` − `rung2id`, LOM | SSIM, pooled | −0.0131 | 0.0020 | −6.7× | not adopted |
| H4 | `rung3` − `rung2id`, LOM | bm PSNR, pooled | −3.45 | 0.08 | −45.1× | hurts |
| H4b | `rung3b` − `rung3bt`, LOM | bm PSNR, pooled | +0.35 | 0.09 | +3.8× | mixed |
| H4c | interaction (`rung3b` − `rung3bt`) − (`rung3` − `rung2id`), LOM | bm PSNR, pooled (four-arm noise) | +3.81 | 0.12 | +31.7× | explained |
| E8 R1 | `rung2id` − `rung2` at 50k (Δ50) | bm PSNR, pooled (four decision scenes) | −0.064 | 0.087 | −0.7× | closes |
| old H3 | Rung 0.5 2×2 (basis × curve detach), LOM | share of the bm detach gain, pooled | — | — | — | not supported |
| *Pre-registered exploratory* | | | | | | |
| E7 | `rung2idmix` − `rung2id`, LOM | bm PSNR, pooled | +0.65 | 0.08 | +7.9× | mixed |
| E8 R1b | `rung2id` − `rung2` at the 10k checkpoint of the 50k runs | bm PSNR, pooled (four decision scenes) | −0.189 | 0.149 | −1.3× | smaller than Δ10 |
| M6 4.2 | `rung3` − `rung2id`, LOM | hue error (°), bike | −10.16 | 1.45 | −7.0× | fixes at a cost |
| M6b 4.3 | `rung3b` − `rung3bt`, LOM | hue error (°), bike | −0.31 | 2.35 | −0.1× | no fix |
| E7 hue | `rung2idmix` − `rung2id`, LOM | hue error (°), bike | −16.64 | 2.31 | −7.2× | fixes |
| M6 4.3 | validation saturation ratio, decision scenes | scenes as predicted | — | — | — | as predicted |
| M6b 4.4 | validation saturation ratio, decision scenes | scenes as predicted | — | — | — | as predicted |
| E7 mech | validation saturation ratio, decision scenes | scenes as predicted | — | — | — | as predicted |
| A3 P1 | least-squares fits to the GT (deterministic) | bm PSNR gap | — | — | — | holds |
| A3 P2 | least-squares fits to the GT (deterministic) | bm PSNR gap | — | — | — | holds |
| A3 P3 | least-squares fits to the GT (deterministic) | bm PSNR gap | — | — | — | holds |
| A3 P4 | least-squares fits to the GT (deterministic) | bm PSNR gap | — | — | — | fails |
| A3 P5 | least-squares fits to the GT (deterministic) | bm PSNR gap | — | — | — | fails |
| A4 Q1 | Zero-DCE target, anchored (deterministic) | bm PSNR gap, pooled | — | — | — | beats |
| A4 Q2a | Zero-DCE target, anchored (deterministic) | bm PSNR gap, pooled | — | — | — | level |
| A4 Q2b | Zero-DCE target, anchored (deterministic) | bm PSNR gap, pooled | — | — | — | level |
| A4 Q3 | Zero-DCE target, anchored (deterministic) | bm PSNR gap, chair | — | — | — | carries |
| E10 R0 | `r2idfix` − `rung2id`, LOM | bm PSNR, pooled | +0.04 | 0.05 | +0.8× | hurts |
| E10 R1 | `enhfit` − `rung2id`, LOM | bm PSNR, pooled | +1.02 | 0.08 | +13.4× | mixed |
| E10 R1b | `enhfit` − `r2idfix`, LOM | bm PSNR, pooled | +0.97 | 0.06 | +16.1× | mixed |
| E10 R2 | `enhfit` − `enhraw`, LOM | bm PSNR, pooled | −0.06 | 0.19 | −0.3× | hurts |
| E10 R3 | `enhfitrgb` − `enhfit`, LOM | bm PSNR, pooled | +0.02 | 0.20 | +0.1× | no effect |
| A4+ S1 | O-R2(T_a, e) − O-R2(T_a, Zero-DCE), e = IAT, LLVE, RetinexNet | bm PSNR, pooled | — | — | — | worse (all three) |
| *Post hoc* | | | | | | |
| head start | `rung2id` − `rung2`, LOM, seeds 0–2 | bm PSNR, pooled | +0.435 | 0.070 | +6.2× | init effect confirmed |
| R2-PH | `rung2` − `detach` at 50k, buu on 2 seeds | bm PSNR, pooled (four decision scenes) | +0.288 | 0.186 | +1.6× | 11 of 12 |
| A4+ D | drift index D against Q2b, 5 enhancer × scene cells | — | — | — | — | observed (post hoc) |

Note: All 42 readings, by class: 16 confirmatory, 23 pre-registered exploratory and 3 post hoc. Effect: the reading's number (mostly a paired difference of seed means, in the metric's units); Noise: its seed noise; ×: Effect divided by Noise. The verdict follows the rule fixed before the runs (after them, for post hoc readings). bm PSNR: brightness-matched PSNR. ±1, ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views and ground truth are unchanged). Claims, predictions and sources: Table XXX.  
