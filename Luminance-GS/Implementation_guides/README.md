# Implementation guides: every plan and results document

Each milestone has a plan, written and approved before any of its code or runs, and a results document written afterwards from the outputs. The readings and their decision rules were also logged in [`docs/RESEARCH_LOG.md`](../../docs/RESEARCH_LOG.md) before the runs. Each "Pre-registered" date below names that log entry.

**How to read these documents:**
- **Plans are kept as approved.** Where a plan and the code disagree, the code is what ran, and the log records the discrepancy.
- **Results documents state their verdicts by the pre-registered rules.** Most end with a section on what the final report should say.
- **Every final number** is also in [`results/final_tables/`](../results/final_tables/tables.md), recomputed from the runs and checked against these documents' summaries.

| Milestone | Question | Plan | Results | Pre-registered | Done | Verdict |
|---|---|---|---|---|---|---|
| Rung 0 | What does the official per-view curve learn? | [plan](Rung0_diagnostics_plan.md) | [Rung0_results](Rung0_results.md) | plan (diagnostics, no hypothesis) | 2026-10-21 | Monotone curves; the cross-view variation is one number that follows brightness |
| Rung 0.5 | Is the detach gain the curve or the colour basis? | [plan](Rung0.5_diagnostics_plan.md) | [Rung0.5_results](Rung0.5_results.md), [interpretation](Rung0.5_interpretation.md) | plan | 2026-10-23 | The curve (90% of the bm gain, pooled); old H3 **not supported** |
| M1 | How does the official code cope with varying exposure? | [plan](M1_vexp_plan.md) | [M1_vexp_results](M1_vexp_results.md) | plan | 2026-11-09 | Its curves do not compensate; this sets the H2 bar |
| M2, M3 | Rung 2: H1 (LOM) and H2 (varying exposure) | [plan](M2_rung2_plan.md) (6.5: the rules) | [Rung2_results](Rung2_results.md) | 2026-11-11 | 2026-11-15 | H1 **not supported** (bike); H2 **supported** |
| M5 | H1b, H2b, H3, no prior, a long replay, overexposure | [plan](M5_plan.md) | [M5_results](M5_results.md) | 2026-11-24 | 2026-11-25 | H1b **supported**; H2b(a) **confirmed**, (b) **supported**; H3 **no effect**; H1-over **not supported**; A1: early stopping |
| E5 | Apply F to luminance instead of per channel | [plan](E5_luminance_plan.md) | [E5_results](E5_results.md) | 2026-11-25 | 2026-11-25 | **Fixes at a cost**; not adopted |
| M6 | Rung 3: two zone curves (H4) | [plan](M6_rung3_plan.md) | [M6_results](M6_results.md) | 2026-11-26 | 2026-11-27 | H4 **hurts** |
| M6b | Rung 3b: why Rung 3 lost (H4b, H4c) | [plan](M6b_rung3b_plan.md) | [M6b_results](M6b_results.md) | 2026-12-02 | 2026-12-02 | H4c **explained**; H4b **mixed** |
| A3 | Oracle error budget (CPU) | [plan](A3_oracle_budget_plan.md) | [A3_results](A3_results.md) | 2026-12-02 | 2026-12-02 | P1–P3 **hold**; P4, P5 **fail** |
| E7, E8, E9, V1 | A colour half-blend; 50k steps; the ±2 dose response; figures | [plan](E7_E8_V1_plan.md) | [E7](E7_results.md), [E8](E8_results.md), [E9](E9_results.md), [V1](V1_figures.md) | 2026-12-03 | 2026-12-04 to 12-06 | E7 **mixed**; E8 R1 **closes**; E9 **grows**, H2 **replicates** at ±2 |
| A4, E10, A4+ | 2D-enhancer outputs as targets (future work, post hoc) | [plan](A4_enhancer_target_plan.md) | [E10_results](E10_results.md), [A4plus_results](A4plus_results.md) | 2026-12-06; A4+ 2026-12-07 | 2026-12-07 | A4 Q1 **beats**; E10 R1 **mixed**; A4+ S1 **worse** |
| M7 | Wrap-up: final tables, figures, README, Release | [plan](M7_plan.md) (section 7) | [final tables](../results/final_tables/tables.md), [report figures](../results/final_figures/report_figures.md) | — | 2026-12 | — |

Every verdict, with its effect and noise, is in the scorecard, T2 in [`results/final_tables/tables.md`](../results/final_tables/tables.md).
