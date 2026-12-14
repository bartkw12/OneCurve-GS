**TABLE XXIII.** 2D Enhancers as Targets Through the Shared Curve (A4, A4+)

| Enhancer | Year | Q1 pooled | Q2a pooled | Q2b pooled | Q3 chair | S1 vs Zero-DCE |
|:---|:---:|:---|:---|:---|:---|:---|
| *(a) A4, pre-registered (Zero-DCE decides; SCI and MBLLEN reported the same way)* | | | | | | |
| Zero-DCE | 2020 | +0.72 beats | +0.21 level | +0.01 level | +1.22 carries | — |
| SCI | 2022 | −4.00 worse | +0.40 level | +0.01 level | −1.19 does not | — |
| MBLLEN | 2018 | +0.53 beats | −0.28 level | +0.07 level | +0.84 carries | — |
| *(b) A4+ step 1, LOM's other enhancers* | | | | | | |
| IAT | 2022 | −2.18 worse | +0.60 beats | +0.38 level | −0.43 does not | −2.90 worse |
| LLVE | 2021 | −3.62 worse | −0.11 level | +0.00 level | +0.07 does not | −4.34 worse |
| RetinexNet | 2018 | −4.13 worse | +1.66 beats | +0.11 level | +0.27 does not | −4.85 worse |

Note: Pseudo-target bm PSNR gaps (dB), pooled over the five LOM scenes unless marked chair; deterministic, so a gap of ±0.5 dB decides. bm PSNR: brightness-matched PSNR. T_a: the enhancer's output anchored to `rung2id`'s brightness without the ground truth. Q1: O-R2 fitted to T_a minus `rung2id`'s own targets. Q2a: O-R2 of T_a minus T_a as is. Q2b: O-R2 minus one curve per view (O-view), both of T_a. Q3: per-channel curves (O-RGB) minus O-R2, chair. S1: O-R2 of T_a minus Zero-DCE's. Year: the enhancer's publication year.  
