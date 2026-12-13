"""M8 (Implementation_guides/M8_figures_plan.md, sections 5 and 7.6): the words for every figure and table: caption
or title and notes, what they do, what to say in the text, and the limits. No number is typed here: each template
takes n, the numbers its builder read from the summaries (report_style.Numbers, check C3), and prints n["name"].

Cross-references are placeholders, resolved when the files are assembled, so a rerun renumbers them:
    [[fig:key]] -> "Fig. 16"        [[tab:key]] -> "Table XII"
Code names go in backticks (monospace in Markdown, \\texttt in LaTeX); the readable name comes first at the first
mention (report_style.GLOSSARY).
"""

# strings with digits that are part of the design, not data (check C3 removes them before looking for numbers)
STRUCTURAL = ["seeds 0–2", "seeds 3–5", "±1", "±2", "2×", "8-bit", "K + N + 1", "3DGS"]


# ------------------------------------------------------------------ figures
def fig_dose(n):
    return {
        "caption": (
            "Dose response to the exposure spread (E9). (a) Brightness-matched PSNR (bm PSNR: PSNR after scaling "
            "the render to the ground truth's mean brightness) of Luminance-GS with a detached pseudo-target "
            "(`detach`) and of OneCurve-GS initialized at histogram equalization (`rung2`) or at the identity "
            "(`rung2id`), on LOM and its varying-exposure sets (training-view gains up to ±1 and ±2 stops). "
            "Markers: means over seeds 0–2 of the five-scene mean; whiskers: seed standard deviations. (b) Paired "
            "advantage over `detach`, with whiskers at ±2× seed noise. `rung2`'s "
            f"advantage grows from ±1 to ±2 stops (interaction I = {n['I']} dB, {n['I_x']} four-arm seed noise). "
            "The official code was not run at ±2 stops."),
        "does": (
            "It names the experiment (E9), so the reader can find it in the text. It says exactly what is averaged "
            "and what the whiskers mean, so the reader can judge the noise without the text. It gives the one "
            "number the figure exists to show, and it says what is missing (no official runs at ±2), so nobody "
            "wonders why."),
        "say": [
            f"**What it shows:** as the photos' exposures differ more, `detach` falls from {n['detach_LOM']} to "
            f"{n['detach_±1']} to {n['detach_±2']} dB, while `rung2` ({n['rung2_LOM']}, {n['rung2_±1']}, "
            f"{n['rung2_±2']}) and `rung2id` ({n['rung2id_LOM']}, {n['rung2id_±1']}, {n['rung2id_±2']}) barely "
            "move.",
            "**What it means:** this is H2's mechanism in one picture. A curve learned per photo passes part of "
            "each exposure change into its target, while one shared curve after an explicit exposure removes it. "
            "The more the exposures vary, the more that matters.",
            f"**The result:** my logged prediction, \"{n['E9_pred']}\", came true ({n['E9_class']}; verdict "
            f"\"{n['E9_verdict']}\"). I = {n['I']} dB at {n['I_x']} four-arm noise, with all three seeds positive, "
            f"driven by buu ({n['I_buu']} dB, {n['I_buu_x']}) and sofa ({n['I_sofa']} dB, {n['I_sofa_x']}), where "
            f"`detach` collapses at ±2. The lead over `detach` is {n['lead_LOM']} dB on LOM, {n['lead_±1']} dB at "
            f"±1 and {n['lead_±2']} dB at ±2: H2 replicates at ±2 ({n['H2_2']} dB, {n['H2_2_x']}; "
            f"{n['H2_2_class']}, \"{n['H2_2_verdict']}\").",
            f"**Caveats:** on raw PSNR the interaction is {n['I_raw']} dB ({n['I_raw_x']}), under the 2× bar, so "
            f"the dose response holds on bm PSNR, SSIM ({n['I_ssim']}, {n['I_ssim_x']}) and LPIPS "
            f"({n['I_lpips']}, {n['I_lpips_x']}), not on raw PSNR. The gains are synthetic (applied to 8-bit "
            "photos and saved as JPEG, one draw), and the darkest ±2 views are close to black, so the ±2 point "
            "mixes spread with quantization.",
            "**Lead-in:** \"[[fig:dose]] shows how the advantage depends on how much the exposure varies across "
            "the photos.\"",
            "**Same numbers elsewhere:** [[tab:main]] gives the pooled means with their sd.",
        ],
        "limits": [
            "Pooled over the five scenes, so shrub, which never decides, is included.",
            "±2 has no official runs and no exposure-aware dark-branch arm (E9 ran `detach`, `rung2` and "
            "`rung2id` with the shared dark branch).",
            "The seeds re-test mainly the 3DGS randomness; the gains are one fixed draw.",
        ],
    }


FIG_CAPTIONS = {"dose": fig_dose}


# ------------------------------------------------------------------ tables
def tab_main(n):
    return {
        "title": "Main Results on LOM and the Varying-Exposure Sets",
        "note": (
            f"Mean ± sd over seeds 0–2 of the five-scene mean (buu, chair, sofa, bike, shrub), after {n['steps']} "
            "training steps; sd: sample standard deviation over the three seeds. PSNR: peak signal-to-noise ratio "
            "of the render against the ground truth. bm PSNR: PSNR after scaling the render to the ground truth's "
            "mean brightness. ↑/↓: higher/lower is better. ±1 and ±2: LOM's training views with gains of up to ±1 "
            "and ±2 stops (the test views are unchanged)."),
        "footnotes": [
            ("a", f"Curve parameters, range over the five scenes. `official` and `detach`: {n['off_params']} + "
                  f"{n['per_view']} per training view (color basis); OneCurve-GS: K + N + 1 (K = {n['K']} curve "
                  "increments, N training views, one shape prior γ), from each run's `rung2_state.json`."),
            ("b", f"Minutes per {n['steps']}-step run on one GPU (measured; the {n['slept']} runs interrupted by "
                  "the PC sleeping are left out)."),
            ("c", "The official code was not run at ±2 stops (E9 ran `detach`, `rung2` and `rung2id`)."),
        ],
        "does": (
            "The title names the data, so the reader knows the table covers more than LOM's low-light set. The "
            "note says what ± means and what bm PSNR is, so the table can be read without the text; the "
            "footnotes give the parameter formula and explain the empty official row at ±2."),
        "say": [
            f"**What it shows:** on LOM, `detach`, `rung2` and `rung2id` all beat the official code on bm PSNR "
            f"({n['off_LOM']} against {n['detach_LOM']}, {n['rung2_LOM']} and {n['rung2id_LOM']} dB; paired gains "
            f"{n['gain_lo']} to {n['gain_hi']} dB, each at least {n['gain_x']} seed noise), while raw PSNR stays "
            f"close ({n['raw_LOM_min']}–{n['raw_LOM_max']} dB).",
            f"**What it means:** about {n['off_params_k']}k curve parameters reduce to {n['r2_params']} with no "
            f"loss on LOM, and each run takes {n['r2_min_lo']}–{n['r2_min_hi']} min instead of {n['off_min']}.",
            f"**Under varying exposure,** the shared curve holds ({n['rung2_±1']} and {n['rung2id_±1']} dB at ±1), "
            f"while `detach` falls to {n['detach_±1']} and the official code to {n['off_±1']}. That is H2 "
            f"({n['H2_class']}, \"{n['H2_verdict']}\").",
            f"**Caveats:** `rung2` against `detach` on LOM is H1, which is {n['H1_verdict']} (bike's bm PSNR "
            f"{n['H1_eff']} dB, {n['H1_x']}). `rung2id`'s seeds 0–2 runs are post hoc; its confirmatory test, "
            f"H1b, used fresh seeds 3–5 ({n['H1b_note']}; {n['H1b_verdict']}). On overexposure, `detach` "
            f"({n['detach_over']} dB) and OneCurve-GS ({n['rung2_over']} and {n['rung2id_over']}) trail the "
            f"official code ({n['off_over']}): a limitation.",
            "**Lead-in:** \"[[tab:main]] summarizes every main model on the four data sets.\"",
            "**Same numbers elsewhere:** [[fig:dose]] plots the bm PSNR column for LOM, ±1 and ±2.",
        ],
        "limits": [
            "Pooled over the five scenes, so shrub, which never decides, is included; Appendix B has the version "
            "without shrub.",
            "Curve parameters count the curve machinery only; the Gaussians' own parameters are not counted (both "
            "models have them).",
        ],
    }


TABLE_TEXT = {"main": tab_main}
