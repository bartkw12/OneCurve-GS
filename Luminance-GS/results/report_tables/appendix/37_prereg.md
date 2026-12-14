**TABLE XXXVII.** When Each Confirmatory Rule Was Fixed

| ID | Fixed in | First commit holding it | First run started | Commit vs first run |
|:---|:---|:---|:---|:---|
| *Rung 0.5* | | | | |
| old H3 | Rung0.5_diagnostics_plan.md | `3e724cd`, 2026-10-23 14:10 | 2026-10-23 14:41 | before |
| *M3* | | | | |
| H1 | M2_rung2_plan.md 6.5 (2026-11-11) | `8937c15`, 2026-11-11 14:00 | 2026-11-14 17:18 | before |
| H2 | M2_rung2_plan.md 6.5 (2026-11-11) | `8937c15`, 2026-11-11 14:00 | 2026-11-14 17:18 | before |
| *M5* | | | | |
| H1b | log 2026-11-24 (M5 readings) | `85478aa`, 2026-11-24 12:40 | 2026-11-24 19:18 | before |
| H1-over | log 2026-11-24 (M5 readings) | `85478aa`, 2026-11-24 12:40 | 2026-11-24 23:16 | before |
| H2b(a) | log 2026-11-24 (M5 readings) | `85478aa`, 2026-11-24 12:40 | 2026-11-24 13:09 | before |
| H2b(b) | log 2026-11-24 (M5 readings) | `85478aa`, 2026-11-24 12:40 | 2026-11-24 13:09 | before |
| H3 | log 2026-11-24 (M5 readings) | `85478aa`, 2026-11-24 12:40 | 2026-11-24 13:17 | before |
| *E5* | | | | |
| E5 | E5_luminance_plan.md 4 (2026-11-25)<sup>b</sup> | plan: `64aa846`, 2026-11-25 13:25; log: `8707df9`, 2026-11-26 11:48 | 2026-11-25 13:53 | before |
| E5 adopt | E5_luminance_plan.md 4 (2026-11-25)<sup>b</sup> | plan: `64aa846`, 2026-11-25 13:25; log: `8707df9`, 2026-11-26 11:48 | 2026-11-25 13:53 | before |
| *M6* | | | | |
| H4 | log 2026-11-26 (M6 step 1) | `31fb765`, 2026-11-26 19:29 | 2026-11-27 14:48 | before |
| *M6b* | | | | |
| H4b | log 2026-12-02 (M6b step 1) | `8928c33`, 2026-12-02 14:25 | 2026-12-02 15:47 | before |
| H4c | log 2026-12-02 (M6b step 1) | `8928c33`, 2026-12-02 14:25 | 2026-12-02 15:47 | before |
| *E8 and E9* | | | | |
| E8 R1 | log 2026-12-03 (E7/E8/E9/V1 step 1) | `c50549a`, 2026-12-03 12:54 | 2026-12-03 14:05 | before |
| H2 ±2 | log 2026-12-03 (E7/E8/E9/V1 step 1) | `c50549a`, 2026-12-03 12:54 | 2026-12-04 16:56 | before |
| E9 I | log 2026-12-03 (E7/E8/E9/V1 step 1) | `c50549a`, 2026-12-03 12:54 | 2026-12-04 16:56 | before |

Note: For each confirmatory reading: where its rule was fixed (as in Table VIII), the oldest commit whose change adds the rule's text (`git log -S`, local time), and when the first training run the reading uses started (each results root's `runs.csv`: finish time minus run time, every attempt counted). Runs reused from earlier experiments, such as the baselines, are not counted. ±2: the varying-exposure set with gains of up to ±2 stops.  
<sup>a</sup> The text reached a commit only after the first run started. A commit dates when the text was committed, not when it was written.  
<sup>b</sup> Cited from the plan. The final scorecard cites the research-log entry “log 2026-11-25 (E5 readings)”, which holds the same rules but was committed later; the order column uses the earlier of the two commits.  
