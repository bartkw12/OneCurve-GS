# Explainers: one training step, before and after

Two one-page explainers in plain language: one training step of the official Luminance-GS, and one of OneCurve-GS's Rung 2.

They were made on 23 Nov 2026 to explain the project in an interview. Each comes as a PNG and as a vector PDF.

| File | What it shows |
|---|---|
| [`pipeline_before_official_explained.png`](pipeline_before_official_explained.png) ([PDF](pipeline_before_official_explained.pdf)) | **Before: the official Luminance-GS**, in six steps. A per-view tone curve comes from two small networks and a shared 255-value curve (about 255k parameters). The curve makes a pseudo-target. The Gaussians are drawn twice, once bright and once dark. Four losses are scored, and a table shows what each loss can change. |
| [`pipeline_after_rung2_explained.png`](pipeline_after_rung2_explained.png) ([PDF](pipeline_after_rung2_explained.pdf)) | **After: Rung 2**, the same six steps. Green marks what changed. One shared monotone curve F and one exposure s_k per view: L_k(x) = F(min(1, 2^{s_k} x)), with 55 to 76 parameters. The curve is detached from the image loss, and the colour basis is gone. |

> [!NOTE]
> **These figures are frozen at M3 (results as of 15 Nov 2026).** The numbers in them were correct then, and later work did not change them:
> - H1 was not supported by the pre-registered rule, because bike missed the bar;
> - H2 was supported (+2.1 dB, 5.3× noise);
> - the leak fell from 51% to 1%.
>
> The figures' "Next: H3" is out of date: H3 was run in M5 and had no effect. Later results also include:
> - the identity-initialised variant (H1b, supported 12/12);
> - Rung 3 (H4, hurts);
> - the ±2-stop dose-response (E9, grows).
>
> The final numbers are in the main [README](../../README.md) and the results docs in [`Luminance-GS/Implementation_guides/`](../../Luminance-GS/Implementation_guides/). The title "your research" in the second figure refers to this project; the figure was written for its author.
