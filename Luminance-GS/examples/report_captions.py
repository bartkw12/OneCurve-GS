"""M8 (Implementation_guides/M8_figures_plan.md, sections 5 and 7.6): the words for every figure and table: caption
or title and notes, what they do, what to say in the text, and the limits. No number is typed here: each template
takes n, the numbers its builder read from the summaries (report_style.Numbers, check C3), and prints n["name"].

Cross-references are placeholders, resolved when the files are assembled, so a rerun renumbers them:
    [[fig:key]] -> "Fig. 16"        [[tab:key]] -> "Table XII"
Code names go in backticks (monospace in Markdown, \\texttt in LaTeX); the readable name comes first at the first
mention (report_style.GLOSSARY).
"""

# strings with digits that are part of the design, not data (check C3 removes them before looking for numbers)
STRUCTURAL = ["seeds 0–2", "seeds 3–5", "seed 0", "±1", "±2", "2×2", "2 × 2", "2×", "8-bit", "K + N + 1", "3DGS",
              "Δ50", "Δ10", "R′ = 1 − L_a/L_z", "3D", "2D",
              # formulas (batch B)
              "min(1, 2^(s_k)", "2^(s_k)", "2^(u_k)", "(1 − λ)", "(1 − SSIM)", "F(0) = 0", "F(1) = 1", "log2", "#13",
              # units and references (batch C)
              "1/255", "[1]", "arXiv v2", "sha256",
              # definitions (batch E)
              "ratio of 1 matches", "Slope 1 (dashed)", "slope 0 (dotted)",
              # names (batch TE)
              "rung2_*", "rung2_"]
BM = ("brightness-matched PSNR (bm PSNR: PSNR after scaling the render to the ground truth's mean brightness)")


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


def fig_params_quality(n):
    return {
        "caption": (
            f"Curve parameters against quality. Pooled {BM}, mean ± sd over seeds 0–2 of the five-scene mean, against "
            "the number of curve parameters (log scale) of Luminance-GS (`official`), Luminance-GS with a detached "
            "pseudo-target (`detach`) and OneCurve-GS with HE-CDF (`rung2`) or identity (`rung2id`) initialization. "
            "Filled: LOM; hollow: the ±1-stop varying-exposure set; arrows join each model's two points. The two "
            f"models of a family share a count and are drawn side by side. OneCurve-GS uses {n['one_params']} curve "
            f"parameters against {n['lum_params']}; the counts cover the curve machinery only, not the Gaussians."),
        "does": (
            "It defines bm PSNR and what is averaged, and it says that the x axis counts only the curve machinery, so "
            "nobody reads it as whole-model size. It explains the side-by-side drawing, so the x offsets are not read "
            "as different counts."),
        "say": [
            f"**What it shows:** pooled bm PSNR on LOM and at ±1: `official` {n['official_LOM']} and "
            f"{n['official_±1']} dB, `detach` {n['detach_LOM']} and {n['detach_±1']}, `rung2` {n['rung2_LOM']} and "
            f"{n['rung2_±1']}, `rung2id` {n['rung2id_LOM']} and {n['rung2id_±1']}.",
            f"**What it means:** the headline. One shared curve plus one exposure per view does about as well on LOM "
            f"with about {n['ratio']}× fewer curve parameters, and better when the exposure varies across the photos "
            f"(H2: {n['H2_class']}, \"{n['H2_verdict']}\").",
            f"**Caveat:** \"about as well\" is not H1's verdict. H1 ({n['H1_class']}) is \"{n['H1_verdict']}\" "
            "because of one check on bike ([[fig:h1_lom]]).",
            f"**Cost:** minutes per run on one GPU (measured, LOM means): `official` {n['official_min']}, `detach` "
            f"{n['detach_min']}, `rung2` {n['rung2_min']}, `rung2id` {n['rung2id_min']}.",
            "**Lead-in:** \"[[fig:params_quality]] sets quality against the number of curve parameters.\"",
            "**Same numbers elsewhere:** [[tab:main]] gives the means with their sd and the parameter ranges.",
        ],
        "limits": [
            "Pooled over the five scenes, so shrub, which never decides, is included.",
            "Curve parameters only: the Gaussians' own parameters (every model has them) are not counted.",
            "Hollow markers here mean the ±1 set; in [[fig:h2_2x2]] they mean the exposure-aware dark branch.",
        ],
    }


def fig_h1_lom(n):
    return {
        "caption": (
            "H1 on LOM, per scene. (a) bm PSNR (brightness-matched PSNR), (b) raw PSNR and (c) LPIPS of `official`, "
            "`detach`, `rung2` and `rung2id` on LOM's five scenes; dots are seeds 0–2 and bars their means; each "
            "panel has its own scale. H1's pre-registered rule compares `rung2` with `detach`: on buu, chair, sofa "
            "and bike, bm PSNR not below −2× seed noise, and SSIM (not plotted) and LPIPS not worse beyond 2×; shrub "
            f"(shaded) does not decide. Only bike's bm PSNR fails ({n['bike_eff']} dB, {n['bike_x']}). `rung2id` on "
            "these seeds is post hoc; its confirmatory test, H1b, used seeds 3–5 (not plotted)."),
        "does": (
            "It states the rule exactly as it was fixed before the runs, so the reader can check each panel against "
            "it, and it names the one failing check with its noise multiple. It warns that `rung2id` is post hoc on "
            "these seeds and says where its real test is."),
        "say": [
            "**What it shows:** each scene's four models next to the spread of their seeds, on raw and "
            "brightness-matched PSNR side by side, and on LPIPS.",
            f"**The result:** H1 is \"{n['H1_verdict']}\" ({n['H1_class']}). Bike's bm PSNR is {n['bike_eff']} dB "
            f"({n['bike_x']}) against a seed noise of {n['bike_noise']} dB, while the pooled difference is "
            f"{n['pooled_eff']} dB ({n['pooled_x']}). Every other check meets.",
            f"**The head start:** `rung2id` (F initialized at the identity) beats `rung2` by {n['hs_eff']} dB "
            f"({n['hs_x']}) on these seeds. It was found after seed 0, so it is {n['hs_class']} "
            f"(\"{n['hs_verdict']}\").",
            f"**H1b:** on fresh seeds 3–5, `rung2id` − `detach` meets {n['H1b_n']} checks, so H1b is "
            f"\"{n['H1b_verdict']}\" ({n['H1b_class']}; pooled {n['H1b_eff']} dB, {n['H1b_x']}).",
            f"**Why it wins at {n['k10']}:** with a {n['k50']}-step budget the `rung2id` − `rung2` gap closes "
            f"({n['E8_eff']} dB, {n['E8_x']}, over the four decision scenes; logged prediction \"{n['E8_pred']}\", "
            f"verdict \"{n['E8_verdict']}\", {n['E8_class']}): `rung2id`'s gain is early stopping of F, as A1 "
            "predicted.",
            "**Lead-in:** \"[[fig:h1_lom]] shows H1's comparison scene by scene.\"",
            "**Same numbers elsewhere:** [[tab:h1_checks]] lists the twelve checks with their noise multiples; "
            "[[tab:main]] the pooled means.",
        ],
        "limits": [
            "SSIM, the rule's third metric, is in [[tab:h1_checks]], not plotted.",
            "Each panel has its own y scale: compare models within a panel, not across panels.",
            "`rung2id` on seeds 0–2 is post hoc; H1b (seeds 3–5) is its confirmatory test.",
        ],
    }


def fig_h2_2x2(n):
    return {
        "caption": (
            "H2's 2×2 design on the ±1-stop varying-exposure set. bm PSNR (brightness-matched PSNR; mean ± sd over "
            "seeds 0–2) per scene (a–e) and pooled over the five scenes (f) for the two curve models, Luminance-GS "
            "with a detached pseudo-target (`detach`, blue) and OneCurve-GS (`rung2`, orange), each with the shared "
            "dark branch and with the exposure-aware one (hollow: `detachexp`, `rung2exp`). H2 is the curve model's "
            f"main effect, averaged over the dark branch: {n['curve_eff']} dB ({n['curve_x']} seed noise; "
            f"{n['H2_class']}, \"{n['H2_verdict']}\"). The dark branch's main effect is {n['dark_eff']} dB "
            f"({n['dark_x']})."),
        "does": (
            "It names the two factors and which markers belong to which, so the 2×2 can be read without the text. It "
            "gives H2's number with its class and verdict, and the other factor's effect for scale."),
        "say": [
            "**How to read it:** in each panel the vertical gap between the blue and the orange line is the curve "
            "model; the slope of each line is the dark branch.",
            f"**The result:** H2 is \"{n['H2_verdict']}\" ({n['H2_class']}): the curve model's main effect is "
            f"{n['curve_eff']} dB ({n['curve_x']}). Pooled, `detach` reaches {n['detach_pooled']} dB and `rung2` "
            f"{n['rung2_pooled']} dB with the shared dark branch.",
            f"**The mechanism:** the pseudo-target leak, the share of each view's applied gain that survives in its "
            f"pseudo-target (the photo itself: {n['leak_photo']}), is {n['leak_rung2']} for `rung2` and "
            f"{n['leak_detach']} for `detach` (pooled, paired by view). The shared curve after an explicit exposure "
            "removes the gain; a curve learned per photo passes about half of it on.",
            f"**The dark branch:** it was built to fit the dark renders better (M2, part A); on bm PSNR its main "
            f"effect is {n['dark_eff']} dB ({n['dark_x']}).",
            "**Lead-in:** \"[[fig:h2_2x2]] shows H2's two factors scene by scene.\"",
            "**Same numbers elsewhere:** [[tab:h2_scenes]] gives the plain `rung2` − `detach` differences per scene "
            "(shared dark branch only); [[tab:main]] the pooled means.",
        ],
        "limits": [
            "The ±1 gains are synthetic (applied to 8-bit photos and saved as JPEG, one draw).",
            "The official code has no exposure-aware variant and is not in the 2×2.",
            "Pooled over the five scenes; each panel has its own y scale.",
        ],
    }


def fig_hue_bike(n):
    return {
        "caption": (
            "Hue error on bike. Mean ± sd over seeds 0–2 of the hue error on bike's test views, on LOM (filled) and "
            "the ±1-stop set (hollow): the mean circular difference in HSV hue between render and ground truth, over "
            f"pixels where the ground truth has saturation above {n['sat']} and value above {n['val']} and the "
            f"render has saturation above {n['pred_sat']}; lower is better. The core models are in their colors; the "
            "other variants (black) change how F treats color (E5, E7), make the curve local (M6, M6b) or fix the "
            "target (E10). The metric is unreliable on pale renders, so `official`'s low value is not evidence that "
            "it keeps bike's hue."),
        "does": (
            "It defines the metric from the code, including the threshold that makes it unreliable on pale renders, "
            "so the reader does not take the official model's low value as the best hue. It names what each "
            "variant changes, so the black rows can be read without the text."),
        "say": [
            f"**What it shows:** the default per-channel curve keeps bike's hue error: {n['rung2id_LOM']}° for "
            f"`rung2id` and {n['rung2_LOM']}° for `rung2` on LOM.",
            f"**The fixes:** E5's luminance mode gives {n['rung2idlum_LOM']}° on LOM and {n['rung2idlum_±1']}° at ±1 "
            f"(\"{n['E5_verdict']}\", {n['E5_class']}); E7's half blend {n['rung2idmix_LOM']}° (\"{n['E7_verdict']}\", "
            f"{n['E7_class']}); M6's zone curves {n['rung3_LOM']}° (\"{n['M6_verdict']}\", {n['M6_class']}); M6b's "
            f"free curves {n['rung3b_LOM']}° (\"{n['M6b_verdict']}\" against its tied control, {n['M6b_class']}); "
            f"the Zero-DCE target (E10, exploratory) {n['enhfit_LOM']}°.",
            "**What each fix costs:** E5 loses bm PSNR on buu and sofa and pooled SSIM; E7 loses pooled SSIM, from "
            "shrub; M6 loses bm PSNR in every decision scene ([[fig:rung3_decomp]]).",
            "**Caveat:** the hue metric skips nearly gray render pixels, so it is unreliable on desaturated renders "
            "(Rung 0.5); `official`'s value is low for that reason, not because its hue is right.",
            "**Lead-in:** \"[[fig:hue_bike]] compares bike's hue error across every variant that targets it.\"",
            "**Same numbers elsewhere:** [[tab:hue]].",
        ],
        "limits": [
            "Bike only (the scene with the hue flip), and saturated pixels only.",
            "The metric is unreliable on desaturated renders.",
            "E10 was run on LOM only.",
        ],
    }


def fig_rung3_decomp(n):
    return {
        "caption": (
            "Where Rung 3's loss comes from (M6b). Paired bm PSNR effects per scene and pooled on (a) LOM and (b) the "
            "±1-stop set, with whiskers at ±2× seed noise. L_z = `rung3` − `rung2id`: free against tied curves, with "
            "M6's zone targets. A = `rung3bt` − `rung2id`: anchored against zone targets, curves tied. L_a = `rung3b` "
            "− `rung3bt`: free against tied curves, with anchored targets. The interaction I = L_a − L_z uses the "
            f"four-arm seed noise. On LOM, L_z = {n['L_z_LOM']} dB ({n['L_z_LOM_x']}) and I = {n['I_LOM']} dB "
            f"({n['I_LOM_x']}): with anchored targets, freeing the curves no longer costs."),
        "does": (
            "It defines the three effects in words and symbols and says which noise the interaction uses, so the "
            "decomposition can be read without the text. Its last sentence gives the finding with its numbers."),
        "say": [
            f"**The result:** H4 is \"{n['H4_verdict']}\" ({n['H4_class']}): L_z = {n['L_z_LOM']} dB "
            f"({n['L_z_LOM_x']}) on LOM and {n['L_z_±1']} dB ({n['L_z_±1_x']}) at ±1. H4c is "
            f"\"{n['H4c_verdict']}\", as logged (\"{n['H4c_pred']}\"; {n['H4c_class']}): I = {n['I_LOM']} dB "
            f"({n['I_LOM_x']}) and {n['I_±1']} dB ({n['I_±1_x']}); R′ = 1 − L_a/L_z = {n['Rp_LOM']} and "
            f"{n['Rp_±1']}.",
            f"**H4b** is \"{n['H4b_verdict']}\" ({n['H4b_class']}): L_a = {n['L_a_LOM']} dB ({n['L_a_LOM_x']}) on "
            f"LOM, but sofa at ±1 loses {n['sofa']} dB ({n['sofa_x']}).",
            f"**What it means:** M6's loss comes from the brightness its zone targets give each zone, not from "
            f"having two curves. With anchored targets, `rung3b` is level with `rung2id` on LOM ({n['b2id_LOM']} dB, "
            f"{n['b2id_LOM_x']}) and {n['b2id_±1']} dB ({n['b2id_±1_x']}) at ±1.",
            "**Lead-in:** \"[[fig:rung3_decomp]] splits Rung 3's loss into its parts.\"",
            "**Same numbers elsewhere:** [[tab:rung3]] gives the four arms and the readings; [[fig:rung3_contrast]] "
            "shows why the zone targets cost.",
        ],
        "limits": [
            "Paired by seed (seeds 0–2); I uses the four-arm noise, as pre-registered.",
            "Pooled over the five scenes; per-scene whiskers are wide where a scene's seeds disagree.",
        ],
    }


def fig_rung3_contrast(n):
    return {
        "caption": (
            "Lit/shadow contrast of the pseudo-targets. Per LOM scene, the mean brightness of the lit zone divided by "
            "that of the shadow zone (zones from each photo's local brightness), for the dark photos, the ground "
            "truth, and the pseudo-targets of `rung2id` (one curve), `rung3` (M6's zone targets, two free curves), "
            "`rung3bt` and `rung3b` (anchored targets, curves tied or free). The targets come from photo-only "
            "previews logged before the M6b runs; the ground-truth ratios were computed after M6 (post hoc, two "
            f"decimals) and decide nothing. `rung3`'s targets flatten the contrast to {n['rung3_rng']}, below the "
            f"ground truth's {n['GT_rng']}."),
        "does": (
            "It says where each series comes from and which one was computed after the fact, so the figure is read "
            "as an explanation, not a test. Its last sentence gives the finding with its range."),
        "say": [
            f"**What it shows:** the photos have the strongest contrast ({n['photo_rng']}); one global curve gives "
            f"{n['rung2id_rng']}; M6's zone targets flatten it to {n['rung3_rng']}; the anchored targets give "
            f"{n['rung3bt_rng']} (tied) and {n['rung3b_rng']} (free); the ground truth has {n['GT_rng']}.",
            "**What it means:** this was M6's post hoc explanation of its loss; M6b then tested it with a "
            "pre-registered prediction, which came true (H4c, [[fig:rung3_decomp]]).",
            f"**Not a budget effect:** A2 replayed the curves to {n['k50']} steps; `rung3`'s ratio moves by at most "
            f"{n['a2_move']} ({n['a2_rng']}), so the flattening is not an artifact of the {n['k10']}-step budget.",
            "**Lead-in:** \"[[fig:rung3_contrast]] shows what M6's zone targets do to the scene's contrast.\"",
        ],
        "limits": [
            "Photo-only previews (curve fits without 3D training), not the trained runs' targets.",
            "The ground-truth ratios are post hoc (from M6's results document), with two decimals.",
            "LOM only.",
        ],
    }


def fig_stills_bike(n):
    return {
        "caption": (
            "Bike, first test view, seed 0 (V1's fixed rule, not chosen by eye). Columns: the dark input, "
            "`official`, `detach`, `rung2`, `rung2id` and the ground truth. Top row: as rendered, with each render's "
            "PSNR (dB) on this view. Bottom row: brightness-matched (each image scaled to the ground truth's mean "
            "brightness and clipped, the bm PSNR definition), with each render's bm PSNR. The bottom row is a "
            "display aid, not a correction of the model; the numbers are this view's, not the means."),
        "does": (
            "It states the fixed selection rule, so the example is not read as cherry-picked. It says what the "
            "bottom row does and that it is only for display, and that the numbers belong to this one view."),
        "say": [
            f"**The numbers on this view** (PSNR / bm PSNR, dB): `official` {n['official_psnr']} / "
            f"{n['official_bm']}, `detach` {n['detach_psnr']} / {n['detach_bm']}, `rung2` {n['rung2_psnr']} / "
            f"{n['rung2_bm']}, `rung2id` {n['rung2id_psnr']} / {n['rung2id_bm']}.",
            "**What to point at** (Bart's reading by eye, this view only): the input as rendered is the darkest "
            "panel. The ground truth is the most vibrant, with a deep yellow that no render reaches. The "
            "brightness-matched input comes close in color but lacks the ground truth's sharpness. `official` is "
            "smudged and foggy, with little background detail; its front rim is clearly red and its back rim "
            "slightly red, in both rows, and it is the only column with this red failure on the rims. `detach` has "
            "no red on the rims, and its background is much better: the bricks, the ground and the color chart are "
            "clear. `rung2` shows more detail on the bike than `detach` and looks sharper; the frame is less washed "
            "out (`detach`'s frame looks as if it had sun glare on it). `rung2` and `rung2id` look much alike; "
            "`rung2id`'s colors are the most vibrant and the closest to the ground truth.",
            "**Why bike:** it is the scene of the hue flip and the scene where H1 fails, so the example does not "
            "flatter OneCurve-GS by choice.",
            "**Lead-in:** \"[[fig:stills_bike]] shows one test view of bike for the four main models.\"",
        ],
        "limits": [
            "One seed (seed 0) and one view; every test view is in the appendix (V1a).",
            f"Each render's PSNR, recomputed from its PNG against the ground truth, matches the re-score within "
            f"{n['tol']} dB (checked before drawing).",
        ],
    }


def fig_gaussians(n):
    return {
        "caption": (
            f"The reconstructions are 3D scenes. Centers of the Gaussians with opacity above {n['opacity']} in "
            "OneCurve-GS (`rung2id`, seed 0, final step) for the five LOM scenes, oblique view, colored by each "
            f"Gaussian's enhanced base color, inside each scene's {n['pct']} percentile box; black: training "
            "cameras, gray: test cameras. Only the centers are drawn, not each Gaussian's extent or view-dependent "
            f"color, and at most {n['max_pts']} per scene. The photos cover an arc of only {n['arc']}° around each "
            "scene."),
        "does": (
            "It says exactly what is drawn and what is not (centers only, an opacity cut, a crop, a cap on the "
            "points), and it gives the captured arc, which limits how far a novel view can go."),
        "say": [
            "**What it shows:** the enhanced model is a 3D scene, not a 2D filter: one set of Gaussians renders "
            "every view, training and test.",
            f"**A limit of the data:** the photos cover only {n['arc']}° of arc ({n['ntrain_rng']} training views per "
            "scene), so views far outside that arc are not supported.",
            "**Lead-in:** \"[[fig:gaussians]] shows the reconstructed scenes in 3D.\"",
        ],
        "limits": [
            f"Centers only, with opacity above {n['opacity']}, inside the {n['pct']} percentile box, at most "
            f"{n['max_pts']} drawn per scene (a random subset, seed 0).",
            "One model and one seed; the other models look alike at this scale and are not shown.",
        ],
    }


def fig_scorecard(n):
    return {
        "caption": (
            f"Every reading with a seed-noise test. For {n['n_plot']} of the {n['n_all']} readings, the effect "
            "divided by its seed noise (symmetric log scale; sign: first arm minus second), grouped by class. Gray "
            "band: within ±2× noise; filled dots lie beyond it. At the right, each verdict and, where a prediction "
            f"was logged, whether it came true. H1's dot is bike's check; E10 R0 and R2 read \"{n['E10R0_verdict']}\" "
            "from per-scene harm signals while their pooled dots lie in the band; for hue error, negative is "
            "better."),
        "does": (
            "It says what the x axis is and what the band and fills mean, and it names the three dots that would "
            "otherwise look inconsistent with their verdicts."),
        "say": [
            f"**What it shows:** {n['n_all']} readings: {n['n_confirmatory']} confirmatory, "
            f"{n['n_pre-registered']} pre-registered exploratory and {n['n_post']} post hoc. {n['n_none']} have no "
            "seed-noise test (deterministic fits, counts of scenes) and are listed in Appendix C.",
            f"**Predictions:** {n['n_match']} of {n['n_pred']} logged predictions came true. The misses, stated "
            f"plainly: {n['misses']}.",
            f"**What it means:** {n['conf_out']} of the {n['conf_plot']} confirmatory dots lie beyond the band, in "
            "both directions: the negative results (H1, H1-over, H4) are reported next to the positive ones.",
            "**Lead-in:** \"[[fig:scorecard]] puts every reading on one scale.\"",
            "**Same numbers elsewhere:** [[tab:scorecard]] (confirmatory readings).",
        ],
        "limits": [
            "Pooled effects only; rules decided per scene (H1, the harm signals) do not show as dots.",
            "Readings without a seed-noise test are not plotted.",
            "For hue error, negative is better.",
        ],
    }


# ------------------------------------------------------------------ batch B
def fig_training_step(n):
    return {
        "caption": (
            "One training step of OneCurve-GS for view k. Gray: the 3D Gaussian splatting (3DGS) part, unchanged "
            "from Luminance-GS; its dual rasterizer renders the same Gaussians with their spherical-harmonic (SH) "
            "color c (enhanced render) and with a per-Gaussian affine color c·k + b (dark render). Orange: the curve "
            "branch. The pseudo-target P_k = F(min(1, 2^(s_k) I_k)) depends on the photo alone and reaches the "
            "enhancement loss through a stop-gradient (dashed red), so only the curve loss trains F's "
            f"K = {n['K']} increments θ, the per-view exposures s_k and the prior exponent γ. The dashed box "
            "applies only to the exposure-aware dark-branch variants."),
        "does": (
            "It says what each color and line style means, and it states the one fact the figure exists to show: the "
            "pseudo-target is computed from the photo and does not receive the image loss's gradient."),
        "say": [
            f"**What it shows:** the loss is L_low + {n['w_enh']}·L_enh + L_spa + {n['w_curve']}·L_curve "
            "(`simple_trainer_ours.py`, `train()`). L_low and L_enh are each (1 − λ)·L1 + λ·(1 − SSIM) with "
            f"λ = {n['ssim']}; L_spa compares the enhanced render's local contrast with the photo's.",
            f"**The curve loss:** w·mse(L_k, T_k) + {n['smooth']}·smoothness + {n['prior_w']}·[mse(p, F) + "
            f"{n['prior_t']}·mse(p, T_k)], with p = x^γ; w = {n['w0']} before step {n['step_w']}, then {n['w1']}. "
            f"T_k is the photo's HE-CDF shifted one bin. F has {n['K']} increments on {n['K1']} quadratic knot "
            "positions, with F(0) = 0 and F(1) = 1. The s_k start at log2(m̄/m_k), m̄ the geometric mean of the "
            "photos' mean brightness, and their mean is held at zero after every step. Adam learning rates: "
            f"{n['lr_F']} for θ and γ, {n['lr_s']} for s_k.",
            f"**Parameters:** K + N + 1 = {n['P_bike']} on bike (N = {n['N_bike']} training views); "
            "[[fig:curves_bike]] shows them at work.",
            "**What it means:** with the target detached, the pseudo-targets depend on the photos alone "
            "(`docs/repo_vs_paper.md #13`), so 3D consistency has to come from the one shared F and the exposure "
            "alignment. This is close to \"2D enhancement, then 3DGS\" with a shared curve. Letting the image loss "
            f"reach the s_k is H3, the test of putting 3D information back ({n['H3_class']}: \"{n['H3_verdict']}\"; "
            "[[tab:ablations]]).",
            "**Lead-in:** \"[[fig:training_step]] shows one training step, as the code does it.\"",
        ],
        "limits": [
            "Drawn for the `rung2`/`rung2id` path at `v2.0`. `official` and `detach` replace the curve branch with "
            "per-view curves from two networks and a color basis ([[fig:method_overview]]).",
            "The dark-branch box is off in every core run (`Config.dark_branch` defaults to `shared`).",
            "E10's arms replace P_k with a fixed target ([[fig:enhancer_pilot]]).",
        ],
    }


def fig_curves_bike(n):
    return {
        "caption": (
            f"Per-view curves on bike at step {n['step']} (±1-stop varying-exposure set, seed 0), colored by each "
            "training view's applied gain u_k (blue: darkened, red: brightened). (a) Luminance-GS (`official`): one "
            "curve per view, on its color-basis channel (x: that channel, min–max encoded). (b) OneCurve-GS with "
            "identity initialization (`rung2id`): each view's composed curve F(min(1, 2^(s_k) x)) on the RGB value "
            f"(x shown up to {n['xmax']}, where the pixels are), with the shared F in black. The official curves move "
            f"with the gain; OneCurve-GS slides one curve. Curve parameters: {n['p_off']} against {n['p_r2']}."),
        "does": (
            "It warns that the two x axes differ, says what the colors encode, and gives the parameter counts, so "
            "the two panels are not compared point by point."),
        "say": [
            f"**What it shows:** the official per-view curves rise with the gain (r = {n['r_off']} between u_k and "
            f"each curve's mean level, over the {n['N']} views); in `rung2id` the exposures take the gain instead "
            f"(slope of s_k on u_k: {n['s_slope']}).",
            "**The leak:** the slope of log2 of the pseudo-target's mean brightness (varying set over LOM, same "
            "view) on u_k; zero means compensated, one means passed straight through. Pooled over the five scenes "
            f"and seeds 0–2: `official` {n['leak_official_pooled']}, `detach` {n['leak_detach_pooled']}, `rung2` "
            f"{n['leak_rung2_pooled']}, `rung2id` {n['leak_rung2id_pooled']}. On bike, seed 0 (the runs shown): "
            f"`official` {n['leak_official_bike']}, `rung2id` {n['leak_rung2id_bike']}.",
            "**What it means:** this is H2's mechanism. A learned per-view curve passes part of each exposure change "
            "into its target; one shared curve after an explicit exposure removes it ([[fig:dose]]).",
            "**Lead-in:** \"[[fig:curves_bike]] shows the curves the two models learn on the same photos.\"",
        ],
        "limits": [
            "One scene and one seed; the leak numbers cover all five scenes and three seeds.",
            "The x axes differ, so the panels are not comparable point by point.",
            "Colors encode the applied gain u_k, not the photo's own brightness.",
        ],
    }


def fig_vexp_examples(n):
    return {
        "caption": (
            "Training photos of bike on LOM and on the two varying-exposure sets (top to bottom: original; gains up "
            f"to ±1 and ±2 stops). Six of the {n['n_views']} training views, chosen by the build script's preview rule "
            f"(sorted by u_k, evenly spaced), all shown at display gain ×{n['gain']}. Each set multiplies view k by "
            f"2^(u_k), rounds and clips to 8-bit, and saves a JPEG (quality {n['q']}, {n['sub']}). The u_k are a "
            f"stratified grid shuffled with seed {n['seed']}; the ±2 set doubles the ±1 draw. Test views and ground "
            f"truth are unchanged. Largest realized gain error: {n['err_±1']} and {n['err_±2']} stops."),
        "does": (
            "It says how the gains were made and what was left unchanged, so the reader knows the test is the same "
            "as LOM's, and it gives the display gain so the photos are not read as the real brightness."),
        "say": [
            f"**What it shows:** the same views at three exposure spreads; u_k runs from {n['u_lo']} to {n['u_hi']} "
            "stops in the ±1 row, and doubles in the ±2 row.",
            "**How the gains were drawn:** for N views, N evenly spaced values on the range (mean exactly zero) in "
            f"a random order; the stream comes from seed {n['seed']} and the scene's name.",
            f"**Checks:** the build script's `draw_gains` reproduces both manifests; ±2's u_k are exactly twice ±1's; "
            f"the {n['n_same']} files in `high/` and the {n['n_test']} test views in `low/` are byte-identical to "
            f"LOM's. Largest realized errors: {n['err_±1']} stops at ±1 ({n['err_±1_scene']}) and {n['err_±2']} at "
            f"±2 ({n['err_±2_scene']}), under the verify tolerances of {n['tol_±1']} and {n['tol_±2']} stops.",
            "**Lead-in:** \"[[fig:vexp_examples]] shows what the varying-exposure sets look like.\"",
        ],
        "limits": [
            "The gains are synthetic: applied to 8-bit low-light JPEGs, so they change brightness but not noise.",
            "One draw of the gains, shared by every training seed.",
            "The display gain is for print only; the models see the photos as stored.",
        ],
    }


def fig_roadmap(n):
    return {
        "caption": (
            f"The experiments in time order, from {n['first']} to the freeze on {n['freeze']}. Each row gives the "
            "dates of its log entries, its question, its training runs (CPU: no training) and one chip per scorecard "
            "reading, printed with its verdict; the chip's border gives the reading's class (solid: confirmatory; "
            "dashed: exploratory, pre-registered; dotted: post hoc). Arrows mark what led to what. In all, "
            f"{n['runs']} training runs in the experiment index, about {n['gpu']} GPU-hours ({n['gpu_log']} as "
            f"logged, including {n['slept']} sleep-interrupted runs), plus the {n['n_rep']}-run reproduction."),
        "does": (
            "It defines nodes, chips, borders and arrows, and it gives the total compute with both ways of counting "
            "it, so the two numbers in the text do not look inconsistent."),
        "say": [
            f"**What it shows:** {n['n_nodes']} experiments and all {n['n_chips']} scorecard readings, each on the "
            "experiment that produced it.",
            "**The story:** Rung 0 and Rung 0.5 led to OneCurve-GS's design (M2); the head start led to H1b in M5; "
            "Rung 3's negative result (M6) led to M6b and the oracle budget (A3), and A3 led to the enhancer pilot "
            "(A4, then E10).",
            "**Lead-in:** \"[[fig:roadmap]] lays out every experiment and what each found.\"",
            "**Same numbers elsewhere:** [[tab:index]] (runs and GPU-hours per experiment) and [[tab:scorecard]].",
        ],
        "limits": [
            "Dates are those of the log entries, from planning to results, not GPU time.",
            "The questions are short paraphrases; the plans and results documents have the exact wording.",
            f"GPU-hours are wall-clock hours on one GPU; the logged total counts {n['slept']} runs interrupted by "
            "the PC sleeping.",
        ],
    }


# ------------------------------------------------------------------ batch C (section IV)
def fig_method_overview(n):
    return {
        "caption": (
            "One training step for view k in the two models. Top: Luminance-GS (official code): two networks predict "
            f"a per-view curve L_k of {n['g']} values on a learned color basis, and the pseudo-target is attached, so "
            "the image loss also trains the curve. Bottom: OneCurve-GS: one exposure s_k per view and one shared "
            f"monotone curve F (K = {n['K']} increments, F(0) = 0) give P_k = F(min(1, 2^(s_k) I_k)), detached from "
            "the image loss. Gray: the 3D Gaussians and their two renders, the same in both. Curve parameters on "
            f"LOM's five scenes: {n['off']} against {n['one']}."),
        "does": (
            "It names the two differences, the curve model and whether the image loss reaches it, so that the "
            "reader does not credit the Gaussians with either."),
        "say": [
            f"**What it shows:** Luminance-GS's curve comes from a bias network ({n['bias']} parameters), a shape "
            f"network ({n['shape']}), a {n['g']}-value global curve and a color basis per view; OneCurve-GS replaces "
            "all of it with K + N + 1 numbers.",
            "**Correction to the README diagram:** the README's version says the target is detached in both rows. In "
            "the official code it is attached (`docs/repo_vs_paper.md` #13); `detach` is the variant that detaches "
            "it ([[tab:diffs_key]]).",
            "**Lead-in:** \"[[fig:method_overview]] compares one training step of the two models.\"",
            "**Same content elsewhere:** [[fig:training_step]] (OneCurve-GS in detail) and [[tab:params]] (the "
            "counts).",
        ],
        "limits": [
            "A schematic: both rows leave out the histogram and shape-prior losses, which both models have "
            "([[fig:training_step]]).",
            "The counts are for the curves only; the Gaussians are the same in both.",
        ],
    }


def fig_official_curves(n):
    return {
        "caption": (
            f"The learned curves of Luminance-GS (official code, seed 0, step {n['step']}), one panel per scene: "
            "every training view's curve (light blue), the global curve (black), the view-mean HE-CDF target of the "
            "histogram loss (purple, dashed), the view-mean shape-prior curve (green, dash-dot) and the identity "
            "(gray, dotted). Shaded: the input levels any pixel uses. The per-view curves are monotone except in "
            "shrub, whose "
            f"worst view drops by {n['neg']} in all, and every view's pixels use the bottom {n['used']} of the "
            f"{n['levels']} levels."),
        "does": "It names every line, and it states the two facts the panels show, so the reader knows what to look for.",
        "say": [
            "**What it shows:** the per-view curves lie close together ([[fig:pc1_brightness]] measures how), and "
            "only the dark end of each curve is used.",
            f"**Monotone in practice:** at step {n['step']}, only shrub's curves have decreasing steps (up to "
            f"{n['n_dec_shrub']} in one view, {n['neg']} in all), apart from {n['other']} ({n['other_n']} step, "
            f"{n['other_mass']}). So OneCurve-GS's monotone F changes little on its own; its case rests on the shared "
            "structure ([[tab:rung0_diag]]).",
            f"**Levels used:** the pixels use the bottom {n['used']} of the levels, so most of the curve never "
            "receives a gradient from the images.",
            "**Lead-in:** \"[[fig:official_curves]] shows what the official curve learns.\"",
        ],
        "limits": [
            "One seed is drawn; [[tab:rung0_diag]] gives all three.",
            "The HE-CDF target is the raw one the official loss uses; OneCurve-GS's target shifts it one bin "
            "(`rung2.hist_target`).",
            "The curves act on the color-basis channels, min–max encoded, not on raw RGB.",
            "The global curve on its own is not monotone in any scene, most visibly at the top; only the per-view "
            "curves (the global curve plus the bias network's output, clamped) are applied, and the monotonicity "
            "claims are about them.",
        ],
    }


def fig_pc1_brightness(n):
    return {
        "caption": (
            f"How the official per-view curves differ across views (official code, step {n['step']}). (a) sofa's "
            f"{n['n_sofa']} per-view curves over the input levels the pixels use, colored by the view's mean input "
            "level. (b)–(f) Each scene's first principal component (PC1) of its per-view curves, as an RMS shift in "
            "1/255, against the view's mean input level (seed 0). In every scene and seed, PC1 explains "
            f"{n['share']} of the cross-view variance and correlates with brightness at r = {n['r']}: brighter "
            "photos get higher curves."),
        "does": "It defines the score's sign and unit and gives the ranges over all fifteen runs, not only the ones drawn.",
        "say": [
            f"**What it shows:** the {n['levels']}-value per-view curves differ by essentially one number per view, "
            "and that number follows the photo's brightness.",
            "**What it means:** one exposure per view can replace the per-view curve. The sign matters: the official "
            "curve follows brightness rather than compensating it, so a brighter training photo gets a brighter "
            "target. On the varying-exposure set this passes the exposure changes into the targets "
            "([[fig:curves_bike]], [[fig:m1_varying]]).",
            "**Method:** each view's curve is centered on the scene's mean curve and the matrix decomposed by SVD; the "
            "PC1 score is oriented so that positive means higher and scaled to the RMS shift over the levels; the "
            "share is the first squared singular value over their sum (`rung0_analyze.py`).",
            f"**Size:** the score spans {n['span']} (1/255) across a scene's views (seed 0).",
            "**Lead-in:** \"[[fig:pc1_brightness]] shows that the per-view curves differ by one number.\"",
        ],
        "limits": [
            "The correlation is across one scene's training views: it describes the curves, not test quality.",
            "The panels show seed 0; the share and r ranges cover seeds 0–2.",
        ],
    }


def fig_rung05_effects(n):
    return {
        "caption": (
            "What carries the detach gain (Rung 0.5: the color basis learned or frozen × the curve attached or "
            "detached, seeds 0–2). Bars: the factorial effects of freezing the basis (½[(`frozenbasis` − `official`) + "
            "(`detach` − `detachcurve`)]), of detaching the curve (the same over the other factor) and their "
            "interaction, on (a) bm PSNR and (b) hue error, per scene and pooled; whiskers: sd over seeds; band: ±2× "
            f"seed noise. Detaching the curve gives {n['curve_share']} of the bm PSNR gain where the gain is real "
            f"({n['real']}; {n['curve_share_pooled']} pooled)."),
        "does": "It defines the three effects, the whiskers and the band, and it states the result to take away.",
        "say": [
            f"**What it shows:** detaching the curve carries the gain: {n['curve_share']} of the bm PSNR detach gain "
            f"in {n['real']} ({n['curve_share_pooled']} pooled; bike's curve effect {n['curve_bike']} dB, "
            f"{n['curve_bike_x']}). Freezing the basis explains {n['basis_last']} to {n['basis_first']} of the "
            f"pooled gain of {n['gain_pooled']} dB, depending on which factor is removed first. Old H3 is not "
            "supported ([[tab:rung05_shares]]).",
            f"**Hue:** on bike the hue error moves by {n['bike_hue']} with `detach`, and the curve effect alone is "
            f"{n['bike_hue_curve']}. The metric uses the render's saturated pixels, and `detach`'s bike render is "
            "paler, so this number does not say the hue got worse; [[fig:hue_flip]] shows what happens.",
            f"**Where detaching hurts:** buu's LPIPS gets worse by {n['buu_lpips']} ({n['buu_lpips_x']}) from the "
            "curve effect; that loss is what H3 was set up to recover ([[tab:ablations]]).",
            f"**Wording:** sofa's curve share is above {n['full']}, so write {n['curve_share']}, not the shorter range "
            "in the project notes.",
            "**Lead-in:** \"[[fig:rung05_effects]] splits the detach gain between its two parts.\"",
        ],
        "limits": [
            "Hue error is unreliable where a render is desaturated (`docs/experiment_protocol.md`); read panel (b) "
            "with [[fig:hue_flip]].",
            f"Shares are defined only where the detach gain is real; a share of a small gain can exceed {n['full']} "
            "or be negative.",
            "The all-metric version is in the appendix.",
        ],
    }


def fig_hue_flip(n):
    return {
        "caption": (
            f"Rung 0.5's fixed example: bike, training view {n['view']} (the middle one of its {n['N']} training "
            "views, by Rung 0's fixed rule), seed 0. Rows: the four cells (color basis learned or frozen, curve "
            f"attached or detached). Columns: the dark input (×{n['gain']} for display), the pseudo-target, the "
            "enhanced render and the ground truth. With the curve attached, the pseudo-target turns the yellow wheel "
            "red, whether the basis is learned or frozen; detaching the curve removes the flip. Under the images: "
            "this view's bm PSNR, and the pseudo-target's hue error."),
        "does": "It says how the view was chosen, what the rows and columns are, and what to look at.",
        "say": [
            f"**What it shows:** the flip follows the curve, not the basis. Pseudo-target hue error: "
            f"{n['ph_baseline']}° (`official`) and {n['ph_frozenbasis']}° (`frozenbasis`) with the curve attached, "
            f"{n['ph_detachcurve']}° (`detachcurve`) and {n['ph_detach']}° (`detach`) detached; bm PSNR "
            f"{n['p_baseline']} and {n['p_frozenbasis']} against {n['p_detachcurve']} and {n['p_detach']} dB.",
            "**The renders:** the attached-curve renders keep a reddish wheel; the detached renders are paler, which "
            "is why the hue-error metric on renders is unreliable here ([[tab:hue]]).",
            f"**Why this view:** Rung 0's rule fixed it (the first, middle and last training view, `diagnostics.py`), "
            f"and the re-score keeps the middle one, view {n['view']}, number {n['idx']} of {n['N']}. It was not "
            "picked by eye.",
            "**Lead-in:** \"[[fig:hue_flip]] shows the hue flip on one view.\"",
        ],
        "limits": [
            "One training view and one seed; [[fig:rung05_effects]] and [[tab:rung05_shares]] give the averages.",
            "A training view, so the render is not a test-time result.",
            "The input is brightened for display only.",
        ],
    }


def fig_m1_varying(n):
    return {
        "caption": (
            "Luminance-GS trained on LOM and on the varying-exposure set (training views gained by up to ±1 stop, "
            "M1), per scene and pooled over the five scenes, mean ± sd over seeds 0–2. Hollow markers: LOM; filled: "
            "±1; a line joins each pair. (a) bm PSNR, (b) raw PSNR, (c) LPIPS (lower is better). Both variants lose "
            f"quality when the training exposures vary: pooled bm PSNR changes by {n['cost_official']} dB for "
            f"`official` and {n['cost_detach']} dB for `detach`."),
        "does": "It says which marker is which set and gives the headline cost, the problem H2 targets.",
        "say": [
            f"**What it shows:** `official` goes from {n['official_LOM']} to {n['official_±1']} dB pooled bm PSNR "
            f"({n['cost_official']}, {n['cost_official_x']}); `detach` from {n['detach_LOM']} to {n['detach_±1']} "
            f"({n['cost_detach']}, {n['cost_detach_x']}). This is the problem H2 targets.",
            f"**Bike:** `official` changes by {n['bike_official']} dB ({n['bike_official_x']}), within noise; "
            f"`detach` by {n['bike_detach']} ({n['bike_detach_x']}).",
            "**Why:** the per-view curves follow each photo's brightness instead of compensating it "
            "([[fig:pc1_brightness]], [[fig:curves_bike]]), so the exposure changes leak into the pseudo-targets.",
            "**Lead-in:** \"[[fig:m1_varying]] shows what varying exposure costs the upstream method.\"",
            "**Same numbers elsewhere:** [[tab:main]].",
        ],
        "limits": [
            "Raw PSNR also moves with the renders' overall brightness; bm PSNR removes that.",
            "The gains are synthetic ([[fig:vexp_examples]]).",
        ],
    }


def fig_teaser(n):
    return {
        "caption": (
            "One test view of the bike scene (LOM): the low-light training input as captured, the upstream method "
            "(`official`), our shared-curve model (`rung2id`) and the normal-light ground truth. Under each render: "
            f"PSNR and bm PSNR (dB) for this view only. Bottom line: the curve parameters each method learns for this "
            "scene. The view is fixed by rule, not chosen: bike, seed 0, the first test view, as in every still in "
            "this report."),
        "does": "It names the four panels, says the numbers are this one view's, and states the selection rule.",
        "say": [
            f"**What it shows:** on this view, `official` scores {n['official_psnr']} dB PSNR ({n['official_bm']} bm) "
            f"and `rung2id` {n['rung2id_psnr']} ({n['rung2id_bm']} bm), with {n['p_one']} curve parameters instead "
            f"of {n['p_off']}.",
            "**The question:** can one shared monotone curve plus one exposure per view replace the per-view curve "
            "networks? The rest of the report answers it with seed-averaged numbers.",
            "**Lead-in:** \"[[fig:teaser]] shows the task and the two models on one view.\"",
            "**Same scene elsewhere:** [[fig:stills_bike]] adds `detach`, `rung2` and the brightness-matched row.",
        ],
        "limits": [
            "One view and one seed: the scores are not the scene's means ([[tab:main]] has those).",
            f"The PSNR values are recomputed from the saved PNGs and agree with the re-score within {n['tol']} dB "
            "(the built-in check).",
            "The input is shown as captured, without brightening, so it looks almost black.",
        ],
    }


def fig_background(n):
    return {
        "caption": (
            f"How the shared curve works, on bike (`rung2id`, seed 0, step {n['step']}). (a) For training view "
            f"{n['view']}: the target the curve is fitted to (T_k, the histogram-equalization CDF of the photo, "
            f"shifted one bin), the learned curve L_k(x) = F(min(1, 2^(s_k) x)) with s_k = {n['s_k']}, the "
            f"identity and the view's histogram (gray), from 0 to {n['top']}, the level below which {n['q']} of the photos' values lie. (b) The "
            f"same F under exposures s = {n['s-1']}, {n['s0']} and {n['s1']} stops on a log₂ input axis. One stop "
            f"multiplies the light by {n['doubles']}; on this axis an exposure change is a horizontal shift."),
        "does": "It defines the target, the curve and a stop, and says why a log axis makes exposure a shift.",
        "say": [
            "**What it shows:** the target brightens the dark levels steeply, and F follows it with a smooth monotone "
            f"curve of {n['K']} pieces; the exposure s_k slides the same curve along the input axis.",
            f"**Why a log axis:** multiplying x by 2^s adds s to log₂ x, so each extra stop moves the curve "
            f"{n['one']} to the left without changing its shape (until the gained input clips at the top of the range).",
            "**Lead-in:** \"[[fig:background]] illustrates the two ingredients: a monotone tone curve and an "
            "exposure gain in stops.\"",
        ],
        "limits": [
            "One view of one run, for illustration; [[fig:curves_bike]] shows every view.",
            "On LOM the learned exposures are small: the photos have similar brightness.",
        ],
    }


def fig_oracle(n):
    return {
        "caption": (
            "Oracle error budget (A3): how well each curve class could do with perfect targets. Pseudo-target bm "
            "PSNR against the ground truth of the training views, per scene (gray markers) and pooled (black bars, "
            "with values). (a) Curve classes fitted by least squares to the ground truth: one shared curve plus "
            "exposure (O-R2), one curve per view (O-view), two zone curves (O-R3), a curve on luminance (O-lum) and "
            "per-channel curves (O-RGB), with `rung2id`'s own pseudo-targets (mean over seeds 0–2; dashed line: pooled). (b) LOM's 2D "
            "enhancers' outputs. The fits use the ground truth, so they are bounds, not methods; they are "
            "deterministic, with no seed noise."),
        "does": "It says what is fitted to what, that the fits are bounds using the GT, and that there is no noise.",
        "say": [
            f"**P1–P3 ({n['P1_verdict']}, {n['P2_verdict']}, {n['P3_verdict']}):** with perfect targets, free "
            f"per-view curves gain only {n['p1']} dB over one curve plus exposure in the decision scenes; two zones "
            f"could gain {n['p2']} dB pooled. But the target itself costs {n['p3']} dB ({n['p3_pooled']} pooled: "
            f"{n['actual_pooled']} against {n['O-R2_pooled']}).",
            f"**P4 and P5 ({n['P4_verdict']}, {n['P5_verdict']}):** color is where the curve class matters: a "
            f"luminance curve changes buu by {n['p4_buu']} dB and chair by {n['p4_chair']}; per-channel curves gain "
            f"{n['p5_chair']} in chair.",
            f"**2D enhancers (b):** the best of the {n['n_enh']}, {n['enh_best']}, scores {n['enh_best_pooled']} dB "
            f"pooled; above `rung2id`'s own targets: {n['enh_above']}.",
            "**Takeaway:** the remaining error is in the target, not in the curve model.",
            "**Lead-in:** \"[[fig:oracle]] asks where the remaining error lies.\"",
            "**Same numbers elsewhere:** [[tab:oracle]].",
        ],
        "limits": [
            "These are 2D scores of pseudo-targets on the training views, not renders of trained models.",
            f"The readings are {n['P1_class']}; they decide nothing.",
            "The oracle fits see the ground truth, which no method can.",
        ],
    }


def fig_enhancer_pilot(n):
    return {
        "caption": (
            "Future-work pilot (A4): 2D enhancers' outputs as targets for our curve classes. Pseudo-target bm PSNR "
            "against the ground truth of the training views, per scene (gray markers) and pooled (black bars). "
            "(a) Zero-DCE's output, anchored to `rung2id`'s brightness without the ground truth (T_a), as is and "
            "through each curve class fitted to it, with `rung2id`'s own pseudo-targets (mean over seeds 0–2; dashed line: pooled) and O-R2 "
            "fitted to the ground truth. (b) O-R2 fitted to each enhancer's anchored output. Pseudo-target scores, "
            "not 3D renders; deterministic."),
        "does": "It says what is anchored and how, that no GT enters the targets, and that these are 2D scores.",
        "say": [
            f"**Q1 ({n['Q1_verdict']}):** Zero-DCE through one shared curve beats `rung2id`'s own targets by "
            f"{n['q1']} dB pooled ({n['n_pooled']} against {n['actual']}), though not on bike ({n['q1_bike']}). Q2a and "
            f"Q2b are {n['Q2a_verdict']} and {n['Q2b_verdict']}; Q3 {n['Q3_verdict']} ({n['q3_chair']} dB in chair, "
            "white balance).",
            f"**Trained into 3DGS (E10):** the gain carries over: R1 {n['R1_eff']} dB ({n['R1_x']}, "
            f"{n['R1_verdict']}); the control R1b ({n['R1b_eff']}, {n['R1b_x']}) shows the gain is the target's "
            "content, not the fixed-target training.",
            f"**Other enhancers (A4+, {n['S1_verdict']}):** IAT {n['s1_enh_IAT']}, LLVE {n['s1_enh_LLVE']} and "
            f"RetinexNet {n['s1_enh_RetiNexNet']} dB pooled against Zero-DCE.",
            "**Lead-in:** \"[[fig:enhancer_pilot]] tests whether a 2D enhancer could supply a better target.\"",
            "**Same numbers elsewhere:** [[tab:enhancers]], [[tab:e10]].",
        ],
        "limits": [
            f"Post hoc future work: the readings are {n['R1_class']} and change no default or verdict.",
            "The enhancers were trained on other data; their outputs here are LOM's released files.",
            "2D scores on training views; only E10 trains 3D models ([[tab:e10]]).",
        ],
    }


# ------------------------------------------------------------------ appendix figures (batch E)
def fig_rung05_all(n):
    return {
        "caption": (
            f"Rung 0.5's 2 × 2 on all {n['n_metrics']} validation metrics: the effects of freezing the color basis, "
            "detaching the curve and their interaction, per scene and pooled. Bar: mean over seeds 0–2; whisker: sd; "
            "gray band: ±2× the pooled per-run seed noise. For LPIPS and the two color errors, negative is better; "
            "a saturation ratio of 1 matches the ground truth. [[fig:rung05_effects]] shows bm PSNR and hue error."),
        "does": "It names the three effects, the band and the direction of each metric.",
        "say": [
            f"**Pooled:** detaching the curve moves bm PSNR by {n['curve_psnr_gtmean']} dB "
            f"({n['curve_psnr_gtmean_x']}), SSIM by {n['curve_ssim']} ({n['curve_ssim_x']}) and the saturation "
            f"ratio by {n['sat']} ({n['sat_x']}).",
            "**Lead-in:** \"[[fig:rung05_all]] gives every metric of the Rung 0.5 factorial.\"",
            "**Same numbers elsewhere:** [[tab:rung05_factorial]].",
        ],
        "limits": ["LOM only; the two factors were not crossed on the varying set.",
                   "Hue error is unreliable where renders are desaturated ([[fig:hue_flip]])."],
    }


def fig_leak_scenes(n):
    return {
        "caption": (
            "Pseudo-target leak per scene, seed 0: for each training view, the change of its mean pseudo-target "
            "brightness (log₂, ±1 against LOM, same view) against the gain u_k applied to its photo, for the four core "
            "models. Slope 1 (dashed) passes the gain into the target; slope 0 (dotted) compensates it. Legend: the "
            "paired leak (the slope), pooled over the five scenes, mean over seeds 0–2."),
        "does": "It defines the axes, the two reference slopes and the pooled number in the legend.",
        "say": [
            f"**What it shows:** the per-view curves pass about half the gain into their targets (`official` "
            f"{n['pooled_official']}, `detach` {n['pooled_detach']}); the shared curve compensates it (`rung2` "
            f"{n['pooled_rung2']}, `rung2id` {n['pooled_rung2id']}).",
            "**Lead-in:** \"[[fig:leak_scenes]] shows the leak view by view.\"",
        ],
        "limits": ["The points are seed 0; the legend's numbers are means over seeds 0–2.",
                   "The leak measures the pseudo-targets, not the renders."],
    }


def fig_s_recovery(n):
    return {
        "caption": (
            "Learned exposures against the applied gains, seed 0: for each training view, s_k on the varying set "
            "minus s_k on LOM (same view, centered) against u_k, on (a) ±1 and (b) ±2, for `rung2` and `rung2id`. "
            "The dotted line is the ideal, −u_k."),
        "does": "It defines the paired, centered exposure change and the ideal line.",
        "say": [
            f"**What it shows:** the per-panel paired slopes run from {n['slope_rung2']} for `rung2` and "
            f"{n['slope_rung2id']} for `rung2id`: the exposures undo the applied gains almost exactly, at both "
            "spreads.",
            "**Lead-in:** \"[[fig:s_recovery]] checks that the learned exposures track the gains.\"",
        ],
        "limits": ["Only seed 0.",
                   "Tracking is not the H2 criterion: the initialization already tracks the gains (the plan's note)."],
    }


def fig_sofa_curves(n):
    return {
        "caption": (
            "Sofa, seed 0, on (a) LOM and (b) the ±1 set: each training view's HE-CDF (gray), `detach`'s per-view "
            "curves (blue), `rung2id`'s per-view curves F(min(1, 2^(s_k) x)) (thin orange) and its one shared F "
            "(thick orange). The x axis runs to "
            f"{n['xmax']} times the highest level at which a view's HE-CDF reaches 0.995."),
        "does": "It names the four kinds of curve and how the x range is set.",
        "say": [
            f"**What it shows:** on ±1 the views' HE-CDFs spread apart; `rung2id` follows them by sliding one F "
            f"({n['K']} pieces) with one exposure per view ({n['N']} views), while `detach` keeps one curve per view.",
            "**Lead-in:** \"[[fig:sofa_curves]] shows the curves of one scene in full.\"",
        ],
        "limits": ["One scene, one seed.", "The HE-CDFs are the raw targets, before the one-bin shift."],
    }


def fig_dose_scenes(n):
    return {
        "caption": (
            "E9's dose response per scene and pooled: bm PSNR (mean ± sd over seeds 0–2) of `detach`, `rung2` and "
            "`rung2id` trained on LOM and on the sets with training-view gains of up to ±1 and ±2 stops. Each "
            "panel has its own y range."),
        "does": "It names the arms and sets and warns that the y ranges differ.",
        "say": [
            f"**Where the interaction comes from:** `detach` collapses at ±2 in buu ({n['detach_buu_LOM']} to "
            f"{n['detach_buu_±2']} dB) and sofa ({n['detach_sofa_LOM']} to {n['detach_sofa_±2']}).",
            "**Lead-in:** \"[[fig:dose_scenes]] breaks [[fig:dose]] down by scene.\"",
            "**Same numbers elsewhere:** [[tab:dose_scenes]].",
        ],
        "limits": ["The ±2 set has no official runs.", "Shrub does not decide any reading."],
    }


def fig_zone_curves(n):
    return {
        "caption": (
            "Rung 3's zone curves on LOM, seed 0, at the end of training, one row per scene. (a) `rung3`'s two "
            "shared curves, for the lit zone (solid) and the shadow zone (dashed), against `rung2id`'s one F "
            "(orange). (b) The same for `rung3b` (anchored targets, curves free) and `rung3bt` (anchored targets, "
            "curves tied: one curve). (c) The middle training view's zone targets: M6's (`rung3`) and the anchored "
            "ones (`rung3b`), with `rung2id`'s target for the whole view (orange). In (a) and (b) the x axis is the "
            f"gained level the curves read, shown up to {n['gx']}: above it the curves flatten and differ by at "
            f"most {n['tail']}. In (c) the x axis is the photo level, and runs to "
            f"{n['xmax']} times the level at which the view's HE-CDF reaches 0.995."),
        "does": ("It says which line is which zone and which model, and that (c) is on a different axis from (a) "
                 "and (b)."),
        "say": [
            f"**What it shows:** `rung3`'s two curves move far apart (largest gap {n['sep3']} per scene), because "
            "each zone target stretches its own zone over the whole output range (c). Anchoring lowers the shadow "
            f"target (exponent {n['beta_sh']}) and raises the lit one ({n['beta_lit']}), so `rung3b`'s curves "
            f"stay close to each other ({n['sep3b']}) and to `rung2id`'s F.",
            "**Lead-in:** \"[[fig:zone_curves]] shows the curves behind [[fig:rung3_decomp]] and "
            "[[fig:rung3_contrast]].\"",
        ],
        "limits": ["One seed.", f"Column (c) shows one training view per scene ({n['views']}), picked by Rung 0's "
                   "fixed rule (the middle view), not by eye.",
                   "The curves are the learned shared curves; the per-view curves add each view's exposure."],
    }


def stills_caption(scene):
    def words(n):
        return {
            "caption": (
                f"Every test view of {scene} ({n['n_views']}; rows, by file name), seed 0: the low-light input "
                f"(scaled ×{n['gain']} for display), the four core models' renders as rendered, and the ground truth. "
                "Under each render: PSNR / bm PSNR (dB) for that view."),
            "does": "It gives the selection (all test views, seed 0), the display gain and the two numbers.",
            "say": [f"**What to point at:** `rung2id` has the highest bm PSNR of the four in {n['best_rung2id']} of "
                    f"the {n['n_views']} views.",
                    f"**Lead-in:** \"[[fig:stills_all_{scene}]] shows every test view of {scene}.\""],
            "limits": ["Only seed 0.",
                       f"PSNR is recomputed from the saved PNGs and agrees with the re-score within {n['tol']} dB."],
        }
    return words


def fig_keyframes_rung2id(n):
    return {
        "caption": (
            f"Bike, `rung2id`, seed 0, along camera path P1 through the {n['ncam']} captured cameras ({n['nf']} "
            f"frames, azimuth span {n['span']}): four keyframes (frames {n['frames']}) of the dark render multiplied "
            f"by {n['gain']} for display, the enhanced render and the depth (turbo colormap from {n['lo']} to "
            f"{n['hi']}, scene units). Cut from the V1c keyframe sheet (sha256 {n['sha']}); its baked-in labels are "
            "cropped off and set again."),
        "does": "It states the path, the frames, the display gain, the depth scale and the crop.",
        "say": ["**What it shows:** the enhanced render stays consistent along the path, and the depth shows the "
                "geometry behind it.",
                "**Lead-in:** \"[[fig:keyframes_rung2id]] follows one model along a camera path.\""],
        "limits": ["No ground truth on a novel path: the frames show consistency, not accuracy.",
                   "The display gain is one number per scene, from `rung2id`'s path."],
    }


def fig_keyframes_compare(n):
    return {
        "caption": (
            f"Bike, seed 0, along camera path P1 ({n['nf']} frames): three keyframes (frames {n['frames']}) of the "
            "four core models' enhanced renders. Cut from the V1c comparison sheet (sha256 "
            f"{n['sha']}), whose two-by-two layout is set as one row per keyframe; its baked-in labels are cropped off."),
        "does": "It states the path, the frames and the crop.",
        "say": ["**What to point at:** `official`'s red front wheel in every frame (the hue flip), which the other "
                "three do not show.",
                "**Lead-in:** \"[[fig:keyframes_compare]] compares the four models frame by frame.\""],
        "limits": ["No ground truth on a novel path.", "Only seed 0."],
    }


FIG_CAPTIONS = {"dose": fig_dose, "params_quality": fig_params_quality, "h1_lom": fig_h1_lom, "h2_2x2": fig_h2_2x2,
                "hue_bike": fig_hue_bike, "rung3_decomp": fig_rung3_decomp, "rung3_contrast": fig_rung3_contrast,
                "stills_bike": fig_stills_bike, "gaussians": fig_gaussians, "scorecard": fig_scorecard,
                "training_step": fig_training_step, "curves_bike": fig_curves_bike,
                "vexp_examples": fig_vexp_examples, "roadmap": fig_roadmap, "method_overview": fig_method_overview,
                "official_curves": fig_official_curves, "pc1_brightness": fig_pc1_brightness,
                "rung05_effects": fig_rung05_effects, "hue_flip": fig_hue_flip, "m1_varying": fig_m1_varying,
                "teaser": fig_teaser, "background": fig_background, "oracle": fig_oracle,
                "enhancer_pilot": fig_enhancer_pilot, "rung05_all": fig_rung05_all, "leak_scenes": fig_leak_scenes,
                "s_recovery": fig_s_recovery, "sofa_curves": fig_sofa_curves, "dose_scenes": fig_dose_scenes,
                "zone_curves": fig_zone_curves,
                "keyframes_rung2id": fig_keyframes_rung2id, "keyframes_compare": fig_keyframes_compare,
                **{f"stills_all_{sc}": stills_caption(sc) for sc in ("buu", "chair", "sofa", "bike", "shrub")}}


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


EFFECT_NOTE = ("×: the effect divided by its seed noise (the square root of the mean of the arms' seed variances, "
               "effects paired by seed); *: beyond 2× noise, taken as real. bm PSNR: PSNR after scaling the render to "
               "the ground truth's mean brightness. ↑/↓: higher/lower is better.")
SET_1 = "±1: LOM's training views with gains of up to ±1 stop (the test views are unchanged)."
SET_12 = "±1 and ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views are unchanged)."
RULE = ("The rule, fixed before the runs: a decision scene (buu, chair, sofa, bike) fails a check if its bm PSNR is "
        "lower, its SSIM lower or its LPIPS higher, each beyond 2× noise. †: a failed check. Raw PSNR is shown "
        "beside bm PSNR but is not part of the rule.")


def tab_scorecard(n):
    return {
        "title": "Confirmatory Readings and Their Verdicts",
        "note": (
            f"The {n['n_conf']} confirmatory readings, each with its rule fixed before its runs. Effect: the first arm "
            "minus the second, paired by seed, in dB for PSNR (SSIM unitless, hue error in degrees). ×: in "
            "parentheses, the effect divided by its seed noise. bm PSNR: PSNR after scaling the render to the "
            f"ground truth's mean brightness. {SET_12} Logged prediction: the outcome written in the log before the "
            f"runs, where one was. The decision rules are in [[tab:hypotheses]]; all {n['n_all']} readings are in "
            "Appendix C."),
        "footnotes": [
            ("a", "Old H3 is judged on the share of `detach`'s bm PSNR gain that the color basis explains in Rung 0.5's "
                  "2 × 2, not on a paired effect."),
        ],
        "does": (
            "The title says these are the confirmatory readings only. The note says what an effect and its × mean, "
            "where the rules are and where the other readings are."),
        "say": [
            f"**What it shows:** every confirmatory reading with its verdict, the negative ones included: H1 is "
            f"{n['H1_verdict']}, H1-over {n['H1over_verdict']}, H4 {n['H4_verdict']} and old H3 "
            f"{n['oldH3_verdict']}.",
            f"**What carries the argument:** H2 ({n['H2_verdict']}), H1b ({n['H1b_verdict']}) and H4c "
            f"({n['H4c_verdict']}).",
            f"**Predictions:** {n['n_match']} of the {n['n_pred']} confirmatory readings with a logged prediction "
            "came out as predicted.",
            "**Lead-in:** \"[[tab:scorecard]] lists every confirmatory reading and its verdict.\"",
            "**Same numbers elsewhere:** [[fig:scorecard]] plots the effects on one scale.",
        ],
        "limits": [
            "One number per row; several verdicts rest on per-scene rules (H1, H1b, H1-over) or harm signals that the "
            "row does not show ([[tab:h1_checks]], [[tab:overexp]]).",
            "Verdicts are copied from the final scorecard and checked against it character by character.",
        ],
    }


def tab_h1_checks(n):
    return {
        "title": "H1 and H1b: The Rule's Checks Against the Detached Baseline on LOM",
        "note": (
            "Each cell: the first model minus `detach`, paired by seed (seeds 0–2 in (a) and (c), seeds 3–5 in (b)), "
            f"pooled over the scene's test views. {RULE} H1 holds only if all {n['total']} checks are met. Pooled: "
            f"the mean over the five scenes; it decides nothing. {EFFECT_NOTE}"
            + (" A check's × that one decimal would round up to the 2× threshold is printed to two decimals."
               if n["near"] else "")),
        "footnotes": [
            ("a", "Shrub is shown but never decides; its checks carry no †."),
            ("b", "The head-start summary records only the rule's three metrics."),
        ],
        "does": (
            "The title names both readings and the baseline. The note states the rule, so each † can be checked by "
            "eye, and says which seeds each panel uses, so the post hoc panel is not mistaken for a test."),
        "say": [
            f"**What it shows:** `rung2` meets {n['met_a_t']} checks; bike's bm PSNR fails ({n['bike_a']} dB), so H1 "
            f"is {n['H1_verdict']}. On fresh seeds, `rung2id` meets {n['met_b_t']} (H1b, {n['H1b_verdict']}).",
            f"**Post hoc:** on the original seeds, `rung2id` meets {n['met_c_t']} as well; that panel was not "
            "pre-registered and decides nothing.",
            "**Lead-in:** \"[[tab:h1_checks]] shows every check of the H1 rule.\"",
            "**Same numbers elsewhere:** [[fig:h1_lom]] plots the per-seed values behind panel (a).",
        ],
        "limits": [
            "Three seeds per arm; each effect's noise is estimated from those three pairs.",
            "Bike's failure is small in dB but beyond its very low seed noise.",
        ],
    }


def tab_budget50k(n):
    return {
        "title": f"Training Budget: {n['k10']} Against {n['k50']} Steps (E8)",
        "note": (
            "Each effect: the first arm minus the second, paired by seed, pooled over the four decision scenes "
            f"(buu, chair, sofa, bike) as E8 logged it; runs of {n['k10']} and {n['k50']} steps from the same seeds. "
            f"{EFFECT_NOTE} Reading: E8's pre-registered reading (R1), the H1 rule's checks met (R2, R2-PH) or "
            f"reported only (R3); Δ10 is the {n['k10']} reference for R1."),
        "footnotes": [
            ("a", f"Post hoc: the `{n['d_arm']}` run that diverged ({n['d_scene']}, {n['d_seed']}; loss not finite from "
                  f"step {n['d_step']}) is left out, so {n['d_scene']} is paired on {n['short']} seeds."),
        ],
        "does": (
            "The title gives both budgets. The note says the pooling covers four scenes, not five, and what each "
            "reading is; the footnote names the run that diverged."),
        "say": [
            f"**What it shows:** `rung2id`'s {n['k10']} lead over `rung2` ({n['D10_eff']} dB) closes by {n['k50']} "
            f"({n['R1_eff']}), so E8 R1 reads \"{n['E8R1_verdict']}\", as predicted: the gain at {n['k10']} is a "
            "budget effect.",
            f"**The longer budget itself:** `rung2` gains {n['r3_rung2']} dB from it (R3).",
            "**Lead-in:** \"[[tab:budget50k]] compares the models after the standard and the longer budget.\"",
        ],
        "limits": [
            "Four decision scenes only (shrub left out, as logged), and one longer budget, not a sweep.",
            "The R2 rows include the diverged run, which inflates their noise; R2-PH leaves it out.",
        ],
    }


def tab_h2_scenes(n):
    return {
        "title": "H2 per Scene: Rung 2 Against the Detached Baseline Under Varying Exposure",
        "note": (
            "Each effect: `rung2` − `detach`, paired by seed (seeds 0–2), both with the shared dark branch. "
            f"{EFFECT_NOTE} {SET_12} H2's confirmatory number at ±1 is the 2 × 2 main effect of the curve model "
            f"({n['H2_eff']} dB, {n['H2_x']}), which averages over the dark-branch factor; the plain difference "
            f"shown here is a different quantity, so its pooled value ({n['p1']} dB) differs."),
        "footnotes": [
            ("a", "Pseudo-target leak: the share of each view's applied gain that survives in its pseudo-target, "
                  "paired by view, mean over seeds; lower is better."),
            ("b", "The leak was recorded per scene and pooled over all five scenes only."),
        ],
        "does": (
            "The title names the comparison and the condition. The note says why the pooled ±1 value is not H2's "
            "confirmatory number, so the two are not read as a discrepancy."),
        "say": [
            f"**What it shows:** pooled, `rung2` gains {n['p1']} dB bm PSNR over `detach` at ±1 and {n['p2']} dB at "
            f"±2 (H2 {n['H2_verdict']}; at ±2 it {n['H22_verdict']}). The smallest ±2 gain is {n['min2_scene']}'s "
            f"({n['min2']} dB).",
            f"**The mechanism:** `rung2`'s pseudo-targets keep {n['leak_r2']} of the applied gain against "
            f"{n['leak_d']} for `detach` (pooled): the per-view exposure absorbs it.",
            "**Lead-in:** \"[[tab:h2_scenes]] breaks H2 down by scene.\"",
            "**Same numbers elsewhere:** [[fig:h2_2x2]] (the ±1 2×2) and [[fig:dose]] (pooled, by gain range).",
        ],
        "limits": [
            "Both models use the shared dark branch here; the exposure-aware variants are in [[fig:h2_2x2]].",
            "The leak is shown at ±1 only; E9's leak is in its results document.",
        ],
    }


def tab_ablations(n):
    return {
        "title": "Ablations of the Curve Model on the Rung 2 Base",
        "note": (
            "Each row: the change minus `rung2`, paired by seed (seeds 0–2), pooled over the five scenes; bm PSNR, "
            f"no shrub: the same effect pooled over the four decision scenes. {EFFECT_NOTE} {SET_1} Reading: the "
            "experiment's reading, as fixed before its runs."),
        "footnotes": [],
        "does": "The title names the base model. The note says what each column pools and where the readings come "
                "from.",
        "say": [
            f"**No shape prior** (E4) costs {n['e4']} dB pooled bm PSNR on LOM (reported only; no reading was set "
            "for it).",
            f"**Attaching s_k** to the image loss (E2, H3) changes little ({n['h3']} dB on LOM): {n['H3_verdict']}.",
            "**Lead-in:** \"[[tab:ablations]] lists the ablations of the curve model.\"",
        ],
        "limits": [
            "Each ablation changes one thing on the `rung2` base (HE-CDF initialization); the color variants on the "
            "`rung2id` base are in [[tab:color_variants]].",
        ],
    }


def tab_color_variants(n):
    return {
        "title": "Color Handling Variants on the Identity-Initialized Rung 2",
        "note": (
            "Each row: the variant minus `rung2id`, paired by seed (seeds 0–2), pooled over the five scenes; bm PSNR, "
            f"no shrub: the same effect pooled over the four decision scenes. {EFFECT_NOTE} {SET_1} Overexposure: "
            "LOM's overexposed photos. Reading: the experiment's reading, as fixed before its runs."),
        "footnotes": [("a", "Exploratory: an overexposure check outside E5's reading.")],
        "does": "The title names the base model. The note says what each column pools; the footnote marks the row "
                "that is not part of the reading.",
        "say": [
            f"**E5** (F on the luminance only) {n['E5_verdict']}: it fixes bike's hue ([[tab:hue]]) but costs SSIM "
            f"({n['e5_ssim']} pooled on LOM) and {n['e5_over']} dB bm PSNR on overexposure.",
            f"**E7** (a fixed half blend) is {n['E7_verdict']}: bm PSNR {n['e7_bm']} dB on LOM with LPIPS better, "
            f"but SSIM {n['e7_ssim']}; its bike hue reading is \"{n['E7hue_verdict']}\".",
            "**Lead-in:** \"[[tab:color_variants]] compares the two ways of changing how F treats color.\"",
        ],
        "limits": ["Neither variant was adopted; the default stays per-channel."],
    }


def tab_hue(n):
    return {
        "title": "Hue Error on Bike's Saturated Pixels",
        "note": (
            "Mean ± sd over seeds 0–2 of the hue error on bike's test views: the mean circular difference in HSV hue "
            f"between render and ground truth, over pixels where the ground truth has saturation above {n['sat']} and "
            f"value above {n['val']} and the render has saturation above {n['pred_sat']}. sd: sample standard "
            f"deviation over the three seeds. ↑/↓: higher/lower is better. {SET_1}"),
        "footnotes": [("a", "E10 was run on LOM only.")],
        "does": "The note defines the metric from the code, including the threshold that makes it unreliable on "
                "pale renders.",
        "say": [
            f"**What it shows:** the default per-channel curve keeps bike's hue error ({n['rung2id']}° for "
            f"`rung2id` on LOM); E5's luminance mode ({n['rung2idlum']}°, \"{n['E5_verdict']}\"), E7's half blend "
            f"({n['rung2idmix']}°, \"{n['E7hue_verdict']}\") and the Zero-DCE target ({n['enhfit']}°) remove most "
            "of it.",
            f"**Caveat:** `official`'s {n['official']}° is low because the metric skips nearly gray render pixels, "
            f"not because its hue is right (`detach`: {n['detach']}°).",
            "**Lead-in:** \"[[tab:hue]] gives bike's hue error for every variant that targets it.\"",
            "**Same numbers elsewhere:** [[fig:hue_bike]]; keep one of the two in the body.",
        ],
        "limits": ["Bike only, and saturated pixels only.", "The metric is unreliable on desaturated renders."],
    }


def tab_rung3(n):
    return {
        "title": "Rung 3 and Rung 3b: Zone Targets and Curve Freedom",
        "note": (
            "(a) Mean ± sd over seeds 0–2 of the five-scene pooled bm PSNR; sd: sample standard deviation over the "
            "three seeds. (b) Each effect: the first arm minus the second, paired by seed; I and R′ combine the four "
            f"arms (I's noise is the four-arm noise). {EFFECT_NOTE} {SET_1} Verdicts as in [[tab:scorecard]]."),
        "footnotes": [],
        "does": "The title names the two factors. Panel (a) gives the four arms, so each reading in (b) can be "
                "traced to two of them.",
        "say": [
            f"**What it shows:** M6's zone curves lose {n['H4_LOM']} dB on LOM and {n['H4_±1']} dB at ±1 (H4: "
            f"{n['H4_verdict']}). With anchored targets, freeing the curves gains {n['H4b_LOM']} dB on LOM but "
            f"{n['H4b_±1']} at ±1 (H4b: {n['H4b_verdict']}).",
            f"**Why:** the interaction I is {n['I_LOM']} dB on LOM and {n['I_±1']} dB at ±1, with R′ {n['Rp_LOM']} "
            f"and {n['Rp_±1']}: M6's loss comes from the brightness allocation of its zone targets (H4c: "
            f"{n['H4c_verdict']}; predicted: {n['H4c_pred']}).",
            "**Lead-in:** \"[[tab:rung3]] decomposes the Rung 3 result.\"",
            "**Same numbers elsewhere:** [[fig:rung3_decomp]] (per scene) and [[fig:rung3_contrast]] (the targets' "
            "lit/shadow ratio).",
        ],
        "limits": [
            "Pooled over the five scenes; the per-scene values are in [[fig:rung3_decomp]].",
            "`rung2id` doubles as the tied arm with M6's targets (the same gradients), as logged for M6b.",
        ],
    }


def tab_overexp(n):
    return {
        "title": "Overexposure (E6): The H1 Checks on LOM's Overexposed Photos",
        "note": (
            "Each cell: `rung2` − `detach`, paired by seed (seeds 0–2), on LOM's overexposed photos (the same views "
            f"and ground truth). {RULE} Pooled: the mean over the five scenes; it decides nothing. {EFFECT_NOTE} For "
            f"reference, `detach` − `official`, pooled bm PSNR: {n['do']}."),
        "footnotes": [("a", "Shrub is shown but never decides; its checks carry no †.")],
        "does": "The title says the low-light rule is applied to the overexposed photos; the note gives the "
                "baseline's own loss there.",
        "say": [
            f"**What it shows:** `rung2` meets {n['met']} checks against `detach` on overexposure (H1-over: "
            f"{n['verdict']}); pooled bm PSNR {n['pooled']} dB.",
            f"**The baseline too:** `detach` already trails the official code by {n['do_eff']} dB pooled "
            f"({n['do_x']}), so detaching the curve costs on overexposure; reported as a limitation.",
            "**Lead-in:** \"[[tab:overexp]] applies the H1 rule to overexposed photos.\"",
        ],
        "limits": ["The H1 rule is applied unchanged; it was set for low light."],
    }


# ------------------------------------------------------------------ batch TB
def tab_params(n):
    return {
        "title": "Curve Parameters and Cost per Model",
        "note": (
            "Counts of the parameters that make the curves, built from the code: Luminance-GS's modules as the "
            "trainer creates them; OneCurve-GS's from each run's saved state (K + N + 1). N: the number of training "
            "views. The Gaussians' own parameters are not counted; every model has them. Minutes: wall-clock time per "
            "run on one GPU, the mean of the LOM runs, listed in the order of the column heading."),
        "footnotes": [],
        "does": "The note says what is counted and what is not, so the totals are not read as model size.",
        "say": [
            f"**What it shows:** Luminance-GS's curve machinery has {n['fixed']} parameters plus {n['basis']} per "
            f"training view ({n['lom']} on LOM); OneCurve-GS has K + N + 1 ({n['one']}), about {n['ratio']}× fewer.",
            f"**Cost:** minutes per run, `official` {n['min_official']}, `detach` {n['min_detach']}, `rung2` "
            f"{n['min_rung2']}, `rung2id` {n['min_rung2id']}.",
            "**Lead-in:** \"[[tab:params]] counts the curve parameters of each model.\"",
            "**Same numbers elsewhere:** [[fig:params_quality]] and [[tab:main]].",
        ],
        "limits": ["Wall-clock minutes on one PC, measured during the batches; not a controlled timing."],
    }


def tab_variants(n):
    return {
        "title": "Model Variants",
        "note": (
            "Every variant with runs, by its code name as in the figures and tables, with its readable name. \"What "
            "it changes\" is relative to the variant named in it, or to the official code. The exact flags are in "
            "Appendix A."),
        "footnotes": [],
        "does": "It is the glossary for every code name in the report.",
        "say": [
            f"**What it shows:** the {n['n']} variants, grouped by family, and the experiments that used each.",
            "**Lead-in:** \"[[tab:variants]] lists every variant; the text refers to them by these names.\"",
        ],
        "limits": ["One phrase per change; the plans hold the full designs."],
    }


def tab_hypotheses(n):
    return {
        "title": "Hypotheses and Pre-Registered Decision Rules",
        "note": (
            "The confirmatory readings, each with the rule and any prediction fixed before its runs, grouped by the "
            "plan or log entry that fixed them. bm PSNR: brightness-matched PSNR. Noise: the square root of the mean "
            "of the arms' seed variances, effects paired by seed; \"beyond 2×\": larger than twice that noise. ±1, ±2: "
            "the varying-exposure sets (training-view gains up to ±1 and ±2 stops). The outcomes are in "
            "[[tab:scorecard]]; the "
            "exploratory readings are in Appendix C."),
        "footnotes": [("a", f"Cited from the plan. The final scorecard cites the research-log entry “{n['cite_t2']}”, "
                            "which holds the same rules but was committed after E5's first run; the plan section was "
                            "committed before it ([[tab:prereg]]).")],
        "does": "It shows what was decided before any result, separately from the outcomes.",
        "say": [
            f"**What it shows:** the {n['n']} confirmatory readings and their rules; {n['n_pred']} of them also "
            "carry a logged prediction.",
            "**Lead-in:** \"[[tab:hypotheses]] lists each hypothesis with the rule fixed before its runs.\"",
            "**Check:** the rule sentences are short paraphrases; the script confirms that each source text exists, "
            "and Bart confirms the wording.",
        ],
        "limits": ["The rules are paraphrased; the cited plan section or log entry is the binding text."],
    }


def tab_datasets(n):
    return {
        "title": "Scenes and Data Sets",
        "note": (
            "LOM's five scenes. Views: the training and test splits the loader reads. Mean input level: the training "
            f"photos' mean on a {n['scale']} scale, before any gain. Azimuth span: the training cameras' range around "
            "the scene. u_k: the gain in stops applied to training view k in the ±1 and ±2 sets (a stratified draw, "
            f"seed {n['seed']}, the ±2 set doubling the ±1 draw; JPEG quality {n['q']}, {n['sub']}); the test views "
            "and ground truth are unchanged. Max error: the largest "
            "realized |log2 ratio − u_k| over both sets. The overexposure set uses the same views. Photos are "
            f"{n['photo']} pixels; the loader trains and scores at {n['render']} (height × width)."),
        "footnotes": [],
        "does": "It gives every fact about the data a reader needs to judge the splits and the synthetic gains.",
        "say": [
            f"**What it shows:** {n['tr']} training and {n['te']} test views in all; shrub never decides.",
            "**Lead-in:** \"[[tab:datasets]] summarizes the scenes and the varying-exposure sets.\"",
            "**Same data elsewhere:** [[fig:vexp_examples]].",
        ],
        "limits": ["The gains are synthetic, applied to 8-bit low-light JPEGs."],
    }


def tab_training(n):
    return {
        "title": "Training Settings",
        "note": (
            "Read from the trainer's defaults and checked against each model's saved configuration (buu, seed 0). "
            f"Every run trains for {n['steps']} steps. Loss weights from `train()` (line {n['line']} of "
            "`simple_trainer_ours.py`). Learning rates are Adam's. Every other setting is the official default "
            "(Appendix F)."),
        "footnotes": [],
        "does": "It shows that the models differ only in the curve, with everything else shared.",
        "say": [
            "**What it shows:** the 3DGS settings are the same for all four models; only the curve part differs.",
            "**Lead-in:** \"[[tab:training]] lists the settings; only the curve part differs between the models.\"",
            "**Same content elsewhere:** [[fig:training_step]] draws the loss.",
        ],
        "limits": ["The seeds 3–5 runs (H1b) use the same settings."],
    }


def tab_index(n):
    return {
        "title": "Experiment Index",
        "note": (
            "Every experiment, its question, its training runs (CPU: no training) and GPU-hours (wall-clock, one "
            "GPU), and the report section where it appears. ±2: the varying-exposure set with gains up to ±2 "
            "stops."),
        "footnotes": [("a", "Leaves out one run interrupted by the PC sleeping."),
                      ("b", f"{n['gpu']} GPU-hours without the sleep-interrupted runs; {n['logged']} as logged, "
                            f"including the {n['slept']} interrupted runs.")],
        "does": "It gives the size and cost of the whole study and points to where each part is reported.",
        "say": [
            f"**What it shows:** {n['runs']} training runs, about {n['gpu']} GPU-hours ({n['logged']} as logged).",
            "**Lead-in:** \"[[tab:index]] lists every experiment and where it is reported.\"",
            "**Same content elsewhere:** [[fig:roadmap]] (in time order, with the verdicts).",
        ],
        "limits": ["Not counted: the reproduction runs, smoke tests and CPU replays."],
    }


# ------------------------------------------------------------------ batch TC (section IV)
def tab_diffs_key(n):
    return {
        "title": "Key Differences Between the Paper and the Released Code",
        "note": (
            "The differences between the paper [1] and the authors' released code that matter here: rows "
            f"{n['rows']} of the {n['N']} in Appendix A, which also gives the code locations. "
            "Every run in this report uses the released code. L_low, L_enh: the losses on the dark and the enhanced "
            "render. The authors' README reports training fixes made after publication."),
        "footnotes": [],
        "does": "It tells the reader that the baseline is the released code, not the paper's description, and why "
                "each difference matters.",
        "say": [
            "**What it shows:** the released code lets the image loss train the curve, weights the enhanced-render "
            "loss by half, and composes a shape prior that lifts the black level; each matters for a result below.",
            "**Wording:** \"differs from\", not \"bug\".",
            "**Lead-in:** \"[[tab:diffs_key]] lists the differences between the paper and the released code that "
            "matter here.\"",
            "**Same content elsewhere:** [[fig:method_overview]].",
        ],
        "limits": ["The paper's side is our reading of its method section; the code's side is what runs."],
    }


def tab_reproduction(n):
    return {
        "title": "The Official Code: Reported and Reproduced Results on LOM",
        "note": (
            f"[1]: the values the paper reports (its Tables {n['t_low']} and {n['t_over']}). Ours: the released code, "
            "mean ± sd over seeds 0–2; the mean row averages each seed's five scenes first. PSNR is raw PSNR, as in "
            "[1]; [1] does not report bm PSNR. bm PSNR: PSNR after scaling the render to the ground truth's mean "
            "brightness. sd: sample standard deviation over the three seeds. ↑/↓: higher/lower is "
            f"better. A separate seed-{n['seed42']} reproduction ({n['n42']} runs per scene, made before seeds were "
            "added) gave "
            f"PSNR {n['rep']} dB."),
        "footnotes": [],
        "does": "It puts the paper's numbers and ours side by side, with how ours were averaged.",
        "say": [
            f"**What it shows:** on low light our mean raw PSNR is {n['low_psnr_ours']} dB against the reported "
            f"{n['low_psnr_paper']} (SSIM {n['low_ssim_ours']} against {n['low_ssim_paper']}, LPIPS "
            f"{n['low_lpips_ours']} against {n['low_lpips_paper']}); per scene, ours minus the paper's runs from "
            f"{n['low_dmin']} dB ({n['low_dmin_sc']}) to {n['low_dmax']} dB ({n['low_dmax_sc']}). On overexposure: "
            f"{n['over_psnr_ours']} against {n['over_psnr_paper']} dB, per scene {n['over_dmin']} "
            f"({n['over_dmin_sc']}) to {n['over_dmax']} ({n['over_dmax_sc']}).",
            "**What it means:** every comparison in this report is against our own runs of the released code, so "
            "these gaps do not change the conclusions. The authors' README reports training fixes after "
            "publication, which may explain part of them (inferred).",
            "**Lead-in:** \"[[tab:reproduction]] compares the released code's results with the paper's.\"",
            "**Same numbers elsewhere:** [[tab:main]].",
        ],
        "limits": [
            f"The paper does not state its seeds, and the code hard-codes {n['seed42']} ([[tab:diffs_key]]).",
            "The paper's numbers are transcribed from arXiv v2 and checked against its text "
            "(`report/paper_reported.csv`).",
        ],
    }


def tab_rung0_diag(n):
    return {
        "title": "Diagnostics of the Official Learned Curves (Rung 0)",
        "note": (
            f"The released code (runs named baseline), seeds 0–2, at step {n['step']}; means over seeds, except the "
            "two \"max\" columns (the worst view in any seed). Decreasing steps: adjacent levels where a view's curve "
            "falls; negative mass: the total fall, in 1/255. PC1 share: the share of the variance of the centered "
            "per-view curves that the first principal component explains; correlation: of its score with the view's "
            "mean input level. Cross-view spread: the per-level standard deviation across views, over the levels "
            f"the pixels use. Levels used: the share of the {n['L']} levels that any pixel uses."),
        "footnotes": [],
        "does": "It defines each diagnostic, so the reader can read the columns without the Rung 0 report.",
        "say": [
            f"**What it shows:** PC1 explains {n['pc']} of the cross-view variance in every run, and its "
            f"correlation with brightness is at least {n['r']} in absolute value. The curves are monotone except "
            f"shrub's (up to {n['shrub_dec']} decreasing steps, {n['shrub_mass']} (1/255) in all); the views differ "
            f"by {n['spread']} (1/255) per level; the pixels use {n['used']} of the levels.",
            "**What it means:** the per-view curves are, in effect, one curve plus one number per view, which is "
            "OneCurve-GS's model ([[fig:pc1_brightness]]).",
            "**Lead-in:** \"[[tab:rung0_diag]] summarizes what the official curves learn.\"",
            "**Same content elsewhere:** [[fig:official_curves]].",
        ],
        "limits": [
            "Measured on the curves, not on the images.",
            "The plan's monotone-fit column is left out: the summary has no fit with OneCurve-GS's knot spacing.",
        ],
    }


def tab_rung05_shares(n):
    return {
        "title": "What Carries the Detach Gain (Rung 0.5)",
        "note": (
            "Detach gain: `detach` minus `official`, paired by seed, mean over seeds 0–2 (×: divided by the pooled "
            "per-run seed noise; *: beyond 2× noise, taken as real); for LPIPS a gain is a decrease. Shares of that "
            "gain: from detaching the curve first (`detachcurve` − `official`), and from freezing the color basis "
            "first (`frozenbasis` − `official`) or last (`detach` − `detachcurve`). Shares are shown only where the "
            f"gain is real (—: not real); a share can exceed {n['full']} or be negative. bm PSNR: brightness-matched "
            "PSNR."),
        "footnotes": [],
        "does": "It defines the gain, the three shares and the order of removal, and when a share is shown.",
        "say": [
            f"**What it shows:** detaching the curve carries {n['cs']} of the bm PSNR gain where the gain is real "
            f"({n['real']}; {n['cs_pooled']} pooled); freezing the basis carries {n['bl']} to {n['bf']} pooled, "
            "depending on the order. Old H3 is not supported.",
            f"**Large shares:** sofa's LPIPS share from the curve is {n['sofa_lpips']}: when the two factors pull in "
            "opposite directions, one part can exceed the whole.",
            "**Lead-in:** \"[[tab:rung05_shares]] splits the detach gain between the curve and the color basis.\"",
            "**Same content elsewhere:** [[fig:rung05_effects]].",
        ],
        "limits": [
            "A 2 × 2 on LOM, seeds 0–2; the two factors were not crossed on the varying set.",
            "Hue error is left out: it is unreliable where renders are desaturated ([[fig:hue_flip]]).",
        ],
    }


def tab_related_reported(n):
    return {
        "title": "Reported LOM Low-Light Results of Prior Methods",
        "note": (
            f"Values as reported in [1], Table {n['t']} (mean over the five LOM scenes); not rerun here. "
            "\"A + 3DGS\" enhances the training photos with method A first; \"3DGS + A\" enhances the renders, as [1] "
            "names them. ↑/↓: higher/lower is better. These numbers and ours come from different code versions and "
            "seeds; [[tab:reproduction]] is the like-for-like comparison."),
        "footnotes": [("", "*: the mark is [1]'s, copied as printed. The value in parentheses after Aleth-NeRF is also "
                           "as printed in [1].")],
        "does": "It says where the numbers come from, that they were not rerun, and how to read the approach names.",
        "say": [
            f"**What it shows:** in [1]'s own table, Luminance-GS reaches {n['lum_psnr']} dB PSNR, ahead of the best "
            f"other entry ({n['other']}, {n['other_psnr']} dB). Our rerun of the official code gives "
            f"{n['rep_psnr']} dB on the same data.",
            "**Lead-in:** \"[[tab:related_reported]] lists the low-light results [1] reports for prior methods.\"",
        ],
        "limits": [
            f"Copied from [1] ({n['n']} rows); the 2D-enhancer pipelines were not rerun.",
            "Raw PSNR only, as [1] reports; it moves with the renders' overall brightness.",
        ],
    }


def tab_oracle(n):
    return {
        "title": "Oracle Error Budget (A3): Curve Classes Fitted to the Ground Truth",
        "note": (
            "Pseudo-target bm PSNR (dB) against the ground truth of the training views. bm PSNR: brightness-matched "
            "PSNR (PSNR after scaling the image to the ground truth's mean brightness). (a) CPU least-squares fits of "
            "each curve class to the ground truth: bounds, not methods. (b) The final pseudo-targets of the "
            "trained `rung2id` runs, mean over seeds 0–2. These are 2D images, not renders; the fits in (a) are "
            "deterministic, so they have no seed noise."),
        "footnotes": [],
        "does": "It says what each row is fitted to, that rows in (a) are bounds, and that no noise applies.",
        "say": [
            f"**What it shows:** P1 {n['P1']}, P2 {n['P2']}, P3 {n['P3']}; P4 {n['P4']}, P5 {n['P5']} "
            f"({n['class']}). Two zone curves could add only {n['d3']} dB pooled over one curve plus exposure, "
            f"while the target costs `rung2id` {n['dO']} dB against O-R2.",
            "**Lead-in:** \"[[tab:oracle]] gives the oracle error budget.\"",
            "**Same numbers elsewhere:** [[fig:oracle]].",
        ],
        "limits": ["The oracle fits see the ground truth, which no method can.",
                   "P1–P5 decide nothing; they locate the remaining error."],
    }


def tab_enhancers(n):
    return {
        "title": "2D Enhancers as Targets Through the Shared Curve (A4, A4+)",
        "note": (
            "Pseudo-target bm PSNR gaps (dB), pooled over the five LOM scenes unless marked chair; deterministic, so "
            f"a gap of ±{n['thr']} dB decides. bm PSNR: brightness-matched PSNR. T_a: the enhancer's output anchored "
            "to `rung2id`'s brightness without the ground truth. Q1: O-R2 fitted to T_a minus `rung2id`'s own "
            "targets. Q2a: O-R2 of T_a minus T_a as is. Q2b: O-R2 minus one curve per view (O-view), both of T_a. Q3: "
            "per-channel curves (O-RGB) minus O-R2, chair. S1: O-R2 of T_a minus Zero-DCE's. Year: the enhancer's "
            "publication year."),
        "footnotes": [],
        "does": "It defines each gap, the anchor and the decision threshold.",
        "say": [
            f"**What it shows:** only {n['beats']} beat `rung2id`'s own targets through one shared curve "
            f"(Q1); the three other enhancers are {n['s1']} than Zero-DCE (S1). Readings: {n['class']}.",
            "**Lead-in:** \"[[tab:enhancers]] scores six 2D enhancers as targets.\"",
            "**Same content elsewhere:** [[fig:enhancer_pilot]].",
        ],
        "limits": ["2D scores on training views; only E10 trains 3D models ([[tab:e10]]).",
                   "Post hoc future work; nothing here changes a default or a verdict."],
    }


def tab_e10(n):
    return {
        "title": "Enhancer Targets Trained Into 3DGS (E10)",
        "note": (
            "LOM, pooled over the five scenes, seeds 0–2. Each cell: the paired difference A − B, mean over seeds "
            "(×: divided by the pooled seed noise; *: beyond 2× noise, taken as real). bm PSNR: brightness-matched "
            "PSNR. `enhfit`: `rung2id` trained on Zero-DCE's anchored output through O-R2; `enhraw`: on that output "
            "as is; `r2idfix`: on `rung2id`'s own targets, fixed (the control); `enhfitrgb`: through per-channel "
            f"curves. Logged guess: the outcome logged before the runs. Class: {n['class']}, future-work pilot."),
        "footnotes": [],
        "does": "It defines the effect format, the four arms and the class.",
        "say": [
            "**What it shows:** R1, the Zero-DCE target through one shared curve, gains bm PSNR and LPIPS beyond "
            "noise but loses raw PSNR and SSIM (mixed); R1b against the fixed-target control shows the gain comes from "
            "the target's content.",
            "**Lead-in:** \"[[tab:e10]] trains the best 2D target into 3DGS.\"",
            "**Same content elsewhere:** [[fig:enhancer_pilot]].",
        ],
        "limits": ["Post hoc future work; it changes no default or verdict.",
                   "One enhancer (Zero-DCE) and LOM only."],
    }


# ------------------------------------------------------------------ batch TE (appendix tables)
SET_PLAIN = ("±1, ±2: LOM's training views with gains of up to ±1 and ±2 stops (the test views and ground truth are "
             "unchanged).")
MEAN_SD = ("Each cell: mean ± sd over seeds 0–2 (sd: the sample standard deviation over the seeds). bm PSNR: PSNR "
           "after scaling the render to the ground truth's mean brightness. ↑/↓: higher/lower is better.")


def tab_diffs_full(n):
    return {
        "title": "Differences Between the Paper and the Released Code",
        "note": (
            f"All {n['N']} differences we found between the paper [1] and the authors' released code, with where "
            "each one is in the code: functions and classes of `simple_trainer_ours.py`, `losses.py` and `tools.py`. "
            "Every run in this report uses the released code. L_low, L_enh: the losses on the dark and the "
            "enhanced render."),
        "footnotes": [("a", f"One of the {n['n_key']} rows in [[tab:diffs_key]], which gives its consequence here.")],
        "does": "It is the full record behind [[tab:diffs_key]], with the code location of each difference.",
        "say": [
            f"**What it shows:** all {n['N']} differences; the marked ones matter for a result in the report.",
            "**Lead-in:** \"[[tab:diffs_full]] lists every difference between the paper and the released code.\"",
            "**Wording:** \"differs from\", not \"bug\".",
        ],
        "limits": ["The paper's side is our reading of its method section; the code's side is what runs."],
    }


def tab_variants_flags(n):
    return {
        "title": "Every Variant and Its Exact Flags",
        "note": (
            f"The flags each of the {n['n']} variants adds to the training command, verbatim from `run_rung0.py` "
            f"(`VARIANTS`) and, for E10's four arms, from `e10_runs.py`. Every run also gets {n['per_run']}. E10's "
            "arms run `e10_train.py`, a wrapper around the unchanged trainer that swaps in fixed pseudo-targets; "
            "S: the run's seed. What each variant changes: [[tab:variants]]."),
        "footnotes": [],
        "does": "It lets a reader rerun any variant from the code names used in the report.",
        "say": [
            "**What it shows:** each variant is the official trainer plus a few flags; every default reproduces "
            "the official code.",
            "**Lead-in:** \"[[tab:variants_flags]] gives the exact flags of every variant.\"",
            "**Same content elsewhere:** [[tab:variants]] (what each changes), [[tab:hyper_full]] (every default).",
        ],
        "limits": ["The data and result folders are set per run by `run_rung0.py`."],
    }


def tab_main_scenes(n):
    return {
        "title": "Per-Scene Results of the Four Main Models",
        "note": (
            f"{MEAN_SD} {SET_PLAIN} Curve params: the curve's parameters for that scene. Min/run: wall-clock "
            "minutes per run, mean over the seeds. Not run: the official code was not trained at ±2 stops."),
        "footnotes": [],
        "does": "It gives the per-scene numbers behind [[tab:main]], one panel per data set.",
        "say": [
            f"**What it shows:** the {n['n']} scene × model × data-set cells of [[tab:main]], unpooled.",
            "**Lead-in:** \"[[tab:main_scenes]] breaks [[tab:main]] down by scene.\"",
        ],
        "limits": ["Shrub never decides a reading; its rows are shown for completeness.",
                   "The sd is over three seeds of one scene, so it is larger than the pooled sd in [[tab:main]]."],
    }


def tab_main_no_shrub(n):
    return {
        "title": "The Main Results Without Shrub",
        "note": (
            f"As [[tab:main]], pooled over the four decision scenes only ({n['scenes']}). {MEAN_SD} {SET_PLAIN} Curve "
            "params: the range over the four scenes. Min/run: wall-clock minutes per run. Not run: the official code "
            "was not trained at ±2 stops."),
        "footnotes": [],
        "does": "It shows that the main comparison does not hinge on shrub, the scene that never decides.",
        "say": [
            ("**What it shows:** without shrub, the models rank the same by bm PSNR on every data set." if not
             n["differ"] else "**What it shows:** without shrub, the models' bm PSNR order changes on "
             + ", ".join(n["differ"]) + "; say how."),
            "**Lead-in:** \"[[tab:main_no_shrub]] repeats [[tab:main]] without shrub.\"",
        ],
        "limits": ["Four scenes, three seeds: the pooled sd is over the seeds' four-scene means."],
    }


def tab_scorecard_full_a(n):
    return {
        "title": "Every Reading: Results",
        "note": (
            f"All {n['n_all']} readings, by class: {n['n_conf']} confirmatory, {n['n_expl']} pre-registered "
            f"exploratory and {n['n_post']} post hoc. Effect: the reading's number (mostly a paired difference of "
            "seed means, in the metric's units); Noise: its seed noise; ×: Effect divided by Noise. The verdict "
            "follows the rule fixed before the runs (after them, for post hoc readings). bm PSNR: brightness-matched "
            f"PSNR. {SET_PLAIN} Claims, predictions and sources: [[tab:scorecard_full_b]]."),
        "footnotes": [],
        "does": "It is the complete outcome list behind [[tab:scorecard]].",
        "say": [
            f"**What it shows:** every reading's outcome; the {n['n_conf']} confirmatory ones are also in "
            "[[tab:scorecard]].",
            "**Lead-in:** \"[[tab:scorecard_full_a]] lists the outcome of every reading.\"",
        ],
        "limits": ["A dash means the reading is not one number (a count of checks, or a sign pattern); its note in "
                   "[[tab:scorecard_full_b]] says what it is."],
    }


def tab_scorecard_full_b(n):
    return {
        "title": "Every Reading: Claims, Predictions and Provenance",
        "note": (
            "The readings of [[tab:scorecard_full_a]], in the same order, grouped by the summary file each number "
            "comes from. Logged prediction: the outcome logged before the runs, and whether it matched. Note: a "
            "second number or a caveat (×: divided by the seed noise; *: beyond 2× noise). Pre-registered: where the "
            "rule was fixed, a plan section or a research-log entry, with its date. bm PSNR: brightness-matched "
            f"PSNR. {SET_PLAIN}"),
        "footnotes": [("a", f"The final scorecard (T2) cites the research-log entry “{n['cite_t2']}”, committed after "
                            "E5's first run; the same rules were committed earlier in this plan section "
                            "([[tab:prereg]]).")],
        "does": "It shows where each reading's rule, prediction and number come from.",
        "say": [
            f"**What it shows:** {n['n_match']} of the {n['n_pred']} logged predictions matched.",
            "**Lead-in:** \"[[tab:scorecard_full_b]] gives each reading's claim, prediction and source.\"",
        ],
        "limits": ["The claims are one-line summaries; the cited plan or log entry is the binding text."],
    }


def tab_t3t4_rest(n):
    return {
        "title": "Color Variants and Zone Curves on the Identity Base, in Full",
        "note": (
            "Every row of the final ablation table T3b (the body shows the zone-curve rows as bm PSNR only, in "
            "[[tab:rung3]]). Each row: variant minus base, paired by seed (seeds 0–2), pooled over the five scenes; "
            f"bm PSNR, no shrub: the same effect over the four decision scenes. {EFFECT_NOTE} {SET_1} Overexposure: "
            "LOM's overexposed photos. Every other ablation table is in the body."),
        "footnotes": [("a", "Exploratory: a data set outside the reading named in the group row.")],
        "does": "It gives all four metrics for every color and zone-curve comparison.",
        "say": [
            f"**What it shows:** the {n['n']} rows of T3b; Rung 3 {n['H4_verdict']}, the tied-versus-free "
            f"comparison is {n['H4b_verdict']}, E5 {n['E5_verdict']} and E7 {n['E7_verdict']}.",
            "**Lead-in:** \"[[tab:t3t4_rest]] gives these comparisons on every metric.\"",
        ],
        "limits": ["The readings are fixed per experiment; a row marked (a) is not part of one."],
    }


def tab_dose_scenes(n):
    return {
        "title": "Dose Response per Scene (E9)",
        "note": (
            "bm PSNR effect (dB) of each OneCurve-GS model over `detach`: the paired difference of seed means, seeds "
            f"0–2. {EFFECT_NOTE} {SET_PLAIN}"),
        "footnotes": [("a", "I: the ±2 effect minus the ±1 effect, paired by seed; its noise combines the four "
                            "arms.")],
        "does": "It shows which scenes drive E9's interaction.",
        "say": [
            f"**What it shows:** pooled I = {n['I']} dB ({n['I_x']}), {n['verdict']}; the largest scene is "
            f"{n['big']} ({n['big_I']} dB).",
            "**Lead-in:** \"[[tab:dose_scenes]] gives E9 per scene.\"",
            "**Same content elsewhere:** [[fig:dose]], [[fig:dose_scenes]].",
        ],
        "limits": ["Per-scene effects use three seeds; read the pooled row for the verdict."],
    }


def tab_rung05_factorial(n):
    return {
        "title": "Rung 0.5: Factorial Effects on Every Metric",
        "note": (
            "Rung 0.5's 2 × 2 on LOM with the official code: the color basis learned or frozen × the curve attached "
            "or detached in the pseudo-target. Freeze basis and detach curve: the main effects (each averaged over "
            "the other factor); interaction: the curve's effect with the basis frozen minus with it learned; detach "
            "total: `detach` − `official`. Each cell: mean over seeds 0–2 (×: divided by the seed noise, the "
            "root-mean-square seed sd of the four cells; *: beyond 2× noise). bm PSNR: brightness-matched PSNR. Hue "
            "and RGB angle errors are in degrees on the ground truth's saturated pixels; saturation ratio: the "
            "render's saturation over the ground truth's."),
        "footnotes": [],
        "does": "It gives all the metrics behind the Rung 0.5 shares in [[tab:rung05_shares]].",
        "say": [
            f"**What it shows:** pooled, detaching the curve moves bm PSNR by {n['curve']} dB of the {n['total']} dB "
            f"detach total; old H3 is {n['oldH3']}.",
            "**Lead-in:** \"[[tab:rung05_factorial]] gives Rung 0.5's factorial effects on every metric.\"",
            "**Same content elsewhere:** [[fig:rung05_all]].",
        ],
        "limits": ["The hue metric is unreliable on desaturated renders (Rung 0.5, Q5)."],
    }


def tab_hyper_full(n):
    return {
        "title": "Every Training Configuration Field",
        "note": (
            f"All {n['n']} fields of the trainer's `Config`, with the default and the values our runs set, read from "
            f"the saved configuration of every LOM run of the four main models ({n['n_cfg']} runs). Default: every "
            "run uses the default; per run: the data and result folders and the seed. Meaning: the field's comment "
            "in the code, as written (upstream comments included, spelling made American); in a comment, "
            "rung2_*: every flag whose name starts with rung2_."),
        "footnotes": [("a", "Not in the saved configuration of the `official` and `detach` runs, whose code predated "
                            "the flag; the default is the official code's behavior."),
                      ("b", "Added after these runs (for the color variants and the zone curves); not in any of the "
                            "four models' saved configurations, so all of them ran with the default behavior.")],
        "does": "It documents every setting, so nothing else differs between the models.",
        "say": [
            f"**What it shows:** apart from the curve flags, every field is the same for all models; {n['n_abs']} "
            "fields were added during the project.",
            "**Lead-in:** \"[[tab:hyper_full]] lists every configuration field.\"",
            "**Same content elsewhere:** [[tab:training]] (the settings that matter).",
        ],
        "limits": ["Upstream comments are quoted as written, so some are terse or out of date."],
    }


def tab_environment(n):
    return {
        "title": "Hardware and Software",
        "note": (
            f"The one PC that trained every run, as measured on {n['date']} (`environment/system.md`). \"Also "
            "checked against\": the version also equals the pip freeze of the same environment and, where loaded, "
            "the interpreter that built these tables."),
        "footnotes": [],
        "does": "It lets a reader rebuild the environment.",
        "say": [
            "**What it shows:** one GPU and one conda environment for every run.",
            "**Lead-in:** \"[[tab:environment]] gives the hardware and software.\"",
        ],
        "limits": ["Measured after the experiments froze: a component updated during the project cannot be ruled "
                   "out."],
    }


def tab_release(n):
    return {
        "title": "Released Checkpoints",
        "note": (
            f"The {n['n']} checkpoints of seed 0 in the Release `{n['tag']}` (commit {n['commit']}), one per scene and "
            f"main model, saved at step {n['step']}: file name, size in MiB, the first {n['hex']} hex digits of the "
            "file's sha256, and the run's bm PSNR on LOM's test views. bm PSNR: brightness-matched PSNR. ↑/↓: "
            "higher/lower is better. `download_pretrained.py` puts each file in its run folder and checks the full "
            "hash."),
        "footnotes": [],
        "does": "It identifies each released file and ties it to a reported number.",
        "say": [
            "**What it shows:** every main model on every scene can be re-scored from the Release.",
            "**Lead-in:** \"The trained models are released ([[tab:release]]).\"",
        ],
        "limits": ["Only seed 0 is released; the other seeds' checkpoints are not."],
    }


def tab_prereg(n):
    late = n["late_list"]
    late_say = ("every rule was committed before its first run" if not late else
                f"the first commit came after the first run for {n['n_late']} of the {n['n']} readings "
                f"({n['late']}): " + "; ".join(f"{rid}, committed {n['when_' + rid]}, first run "
                                                f"{n['start_' + rid]}" for rid, *_ in late))
    return {
        "title": "When Each Confirmatory Rule Was Fixed",
        "note": (
            "For each confirmatory reading: where its rule was fixed (as in [[tab:hypotheses]]), the oldest commit "
            "whose change adds the rule's text (`git log -S`, local time), and when the first training run the "
            "reading uses started (each results root's `runs.csv`: finish time minus run time, every attempt "
            "counted). Runs reused from earlier experiments, such as the baselines, are not counted. ±2: the "
            "varying-exposure set with gains of up to ±2 stops."),
        "footnotes": [("a", "The text reached a commit only after the first run started. A commit dates when the "
                            "text was committed, not when it was written."),
                      ("b", f"Cited from the plan. The final scorecard cites the research-log entry "
                            f"“{n['also_t2']}”, which holds the same rules but was committed later; the order column "
                            "uses the earlier of the two commits.")],
        "does": "It checks the pre-registration against the record, and shows any reading where the record cannot "
                "prove the order.",
        "say": [
            f"**What it shows:** {late_say}.",
            f"**{n['also_ids']}:** the report cites `{n['also_plan']}` section {n['also_sec']}, committed at "
            f"{n['also_when']}, before E5's first run ({n['also_start']}). The research-log entry the final "
            f"scorecard cites holds the same rules but was committed at {n['also_log']}; say both in the text.",
            "**Lead-in:** \"[[tab:prereg]] dates each rule against the first run it governs.\"",
        ],
        "limits": ["A log entry's own date is when it was written down; git only bounds when it was committed."],
    }


TABLE_TEXT = {"main": tab_main, "scorecard": tab_scorecard, "h1_checks": tab_h1_checks, "budget50k": tab_budget50k,
              "h2_scenes": tab_h2_scenes, "ablations": tab_ablations, "color_variants": tab_color_variants,
              "hue": tab_hue, "rung3": tab_rung3, "overexp": tab_overexp, "params": tab_params,
              "variants": tab_variants, "hypotheses": tab_hypotheses, "datasets": tab_datasets,
              "training": tab_training, "index": tab_index, "diffs_key": tab_diffs_key,
              "reproduction": tab_reproduction, "rung0_diag": tab_rung0_diag, "rung05_shares": tab_rung05_shares,
              "related_reported": tab_related_reported, "oracle": tab_oracle, "enhancers": tab_enhancers,
              "e10": tab_e10, "diffs_full": tab_diffs_full, "variants_flags": tab_variants_flags,
              "main_scenes": tab_main_scenes, "main_no_shrub": tab_main_no_shrub,
              "scorecard_full_a": tab_scorecard_full_a, "scorecard_full_b": tab_scorecard_full_b,
              "t3t4_rest": tab_t3t4_rest, "dose_scenes": tab_dose_scenes, "rung05_factorial": tab_rung05_factorial,
              "hyper_full": tab_hyper_full, "environment": tab_environment, "release": tab_release,
              "prereg": tab_prereg}
