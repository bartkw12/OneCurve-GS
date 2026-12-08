"""A4+ step 1 (2026-12-07; post hoc, exploratory, decides nothing; readings and guesses logged before any code or run:
log "A4+ step 1: readings and guesses"). A4's pipeline, unchanged, on LOM's three 2D enhancers that A4 did not fit:
IAT (BMVC 2022), LLVE (CVPR 2021) and RetinexNet (BMVC 2018). Zero-DCE is refitted as the reproduction check (C-rep)
against A4's summary; SCI and MBLLEN are read from that summary, not refitted. CPU only; no GPU run follows from it.

enhancer_fit.py (A4) and oracle_budget.py (A3) are imported unchanged (sha256 checked before and after).
enhancer_fit.scene_a4 is called with that module's enhancer list (ENH, SHORT) set to ENH_MORE below for the duration
of the run, and with no targets folder, so nothing is written to results/enhfit/targets/, summary/ or summary_e10/.

Readings (A4's form; anchor T_a = min(1, a T) with mean m, no GT; +-0.5 dB pooled bm PSNR; shrub reported only):
    Q1, Q2a, Q2b, Q3, Q4   per new enhancer, as A4 plan section 3
    S1                     O-R2(T_a, e) - O-R2(T_a, Zero-DCE), pooled: beats Zero-DCE / level / worse
    S2                     the six enhancers' pooled Q1 against publication year (descriptive, no test)
    S3                     the drift index D per enhancer (reported)

    python enhancer_fit_more.py --scenes buu --out ../results/enhfit/smoke_more     (smoke; git-ignored)
    python enhancer_fit_more.py                                                     (-> results/enhfit/summary_more/)
"""

import argparse
import contextlib
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

import enhancer_fit as ef  # noqa: E402  (A4, unchanged; it imports oracle_budget, unchanged)
from enhancer_fit import D_THRESH, DECISION, FULL, TOL_DB, pooled, scene_ok, sha256, testable_for, word  # noqa: E402
from protected import refuse_finished  # noqa: E402
from rung0_analyze import SCENES, md_table  # noqa: E402

ENHFIT = ef.ENHFIT
A4_NUMBERS = ENHFIT / "summary" / "numbers.json"
EF_SHA16 = "f3925e7fa2f0f91c"  # enhancer_fit.py as logged (A4 and E10)
OB_SHA16 = ef.OB_SHA16         # oracle_budget.py as logged (A3)
REF = "enh_zerodce"
NEW = ["enh_IAT", "enh_LLVE", "enh_RetiNexNet"]
ENH_MORE = [REF] + NEW
A4_ONLY = ["enh_SCI", "enh_MBLLEN"]  # read from A4's summary
SHORT = {**ef.SHORT, "enh_IAT": "IAT", "enh_LLVE": "LLVE", "enh_RetiNexNet": "RetinexNet"}
# venue, year and training signal, from the papers (S2's table)
META = {"enh_MBLLEN": ("BMVC", 2018, "paired (synthetic)"), "enh_RetiNexNet": ("BMVC", 2018, "paired (LOL)"),
        "enh_zerodce": ("CVPR", 2020, "zero-reference"), "enh_LLVE": ("CVPR", 2021, "paired + temporal consistency"),
        "enh_SCI": ("CVPR", 2022, "unsupervised"), "enh_IAT": ("BMVC", 2022, "paired")}
ALL6 = sorted(META, key=lambda e: (META[e][1], SHORT[e]))


def guard(out: Path) -> Path:
    """Only a new results/enhfit/summary_more* or a git-ignored results/enhfit/smoke_more*; never a finished folder."""
    out = refuse_finished(out, "enhancer_fit_more")
    if out.parent != ENHFIT.resolve() or not (out.name.startswith("summary_more") or out.name.startswith("smoke_more")):
        raise SystemExit(f"[enhancer_fit_more] refusing to write to {out}: use results/enhfit/summary_more* or smoke_more*")
    if out.exists():
        raise SystemExit(f"[enhancer_fit_more] {out} exists: write to a new folder")
    return out


@contextlib.contextmanager
def enhancer_list(enh: list):
    """enhancer_fit's module-level enhancer list, set for the run and restored after (the file is not changed)."""
    old = ef.ENH, ef.SHORT
    ef.ENH, ef.SHORT = list(enh), SHORT
    try:
        yield
    finally:
        ef.ENH, ef.SHORT = old


def crep(res: dict, a4: dict, scenes: list) -> dict:
    """C-rep: the GT fits, actual, gray-world and every Zero-DCE score against A4's summary, per scene."""
    out = {}
    for sc in scenes:
        mine, ref = res[sc]["scores"], a4["scenes"][sc]["scores"]
        keys = [k for k in mine if k in ref and (k.startswith("GT:") or k.startswith("actual") or k.startswith(REF + ":"))]
        out[sc] = {"n_scores": len(keys),
                   "max_db": float(max(abs(mine[k][m] - ref[k][m]) for k in keys for m in ("psnr", "psnr_gtmean"))),
                   "gain_gap": float(abs(res[sc]["gain"][REF] - a4["scenes"][sc]["gain"][REF])),
                   "m_gap": float(abs(res[sc]["m"] - a4["scenes"][sc]["m"]))}
        out[sc]["ok"] = out[sc]["n_scores"] >= 13 and out[sc]["max_db"] <= TOL_DB and out[sc]["gain_gap"] <= 1e-6 \
            and out[sc]["m_gap"] <= 1e-9
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", nargs="+", default=SCENES, choices=SCENES)
    ap.add_argument("--out", type=Path, default=ENHFIT / "summary_more")
    ap.add_argument("--adam_steps", type=int, default=3000)
    ap.add_argument("--lbfgs_rounds", type=int, default=150)
    ap.add_argument("--threads", type=int, default=4, help="CPU threads (A4 used 4; C-rep compares with it)")
    a = ap.parse_args()
    out = guard(a.out)
    ef_sha0, ob_sha0 = sha256(EXAMPLES / "enhancer_fit.py"), sha256(EXAMPLES / "oracle_budget.py")
    if not ef_sha0.startswith(EF_SHA16) or not ob_sha0.startswith(OB_SHA16):
        raise SystemExit(f"[enhancer_fit_more] enhancer_fit.py ({ef_sha0[:16]}) or oracle_budget.py ({ob_sha0[:16]}) "
                         "differs from the logged version")
    torch.set_num_threads(a.threads)
    t0 = time.time()
    scenes = [s for s in SCENES if s in a.scenes]
    a3 = json.loads(ef.A3_NUMBERS.read_text())
    a4 = json.loads(A4_NUMBERS.read_text(encoding="utf-8"))
    with enhancer_list(ENH_MORE):
        res = {sc: ef.scene_a4(sc, a, a3, None) for sc in scenes}
        unchanged = (sha256(EXAMPLES / "enhancer_fit.py") == ef_sha0 and sha256(EXAMPLES / "oracle_budget.py") == ob_sha0)
        R = ef.readings(res, scenes, unchanged)
    rep = crep(res, a4, scenes)
    rep_ok = all(r["ok"] for r in rep.values())
    checks_ok = unchanged and rep_ok and all(all(scene_ok(res[sc], e).values()) for sc in scenes for e in ENH_MORE)
    full = all(sc in scenes for sc in DECISION) and "shrub" in scenes

    groups = list(scenes) + ["pooled", "pooled_no_shrub"]
    f2 = lambda x: f"{x:.2f}"  # noqa: E731
    sg = lambda x: f"{x:+.2f}"  # noqa: E731
    P = lambda src, key="psnr_gtmean": pooled(res, scenes, lambda r: r["scores"][src][key])  # noqa: E731

    # S1: O-R2(T_a, e) - O-R2(T_a, Zero-DCE)
    S1 = {}
    for e in NEW:
        g = {k: P(f"{e}:a:O-R2")[k] - P(f"{REF}:a:O-R2")[k] for k in groups}
        ok = testable_for(res, scenes, e, unchanged)["Q1"] and testable_for(res, scenes, REF, unchanged)["Q1"] and rep_ok
        S1[e] = {"gaps": g, "word": word(g["pooled"]), "word_no_shrub": word(g["pooled_no_shrub"]),
                 "verdict": (word(g["pooled"]) if ok else "not testable") if full else "n/a (needs all five scenes)"}

    # S2: the six enhancers (SCI and MBLLEN from A4's summary; pooled values need all five scenes to be comparable)
    def six_row(e):
        if e in A4_ONLY:
            bm, rd = a4["bm"], a4["readings"]["by_enhancer"][e]["gaps"]
            src = "A4 summary"
        else:
            bm = {k: P(k) for k in (f"{e}:u:raw", f"{e}:a:raw", f"{e}:a:O-R2", "actual")}
            rd = R["by_enhancer"][e]["gaps"]
            src = "this run" + (" (C-rep)" if e == REF else "")
        z = a4["bm"][f"{REF}:a:O-R2"] if full else P(f"{REF}:a:O-R2")
        return {"enhancer": SHORT[e], "venue": META[e][0], "year": META[e][1], "training": META[e][2],
                "raw T (unanchored)": f2(bm[f"{e}:u:raw"]["pooled"]), "raw T_a": f2(bm[f"{e}:a:raw"]["pooled"]),
                "O-R2(T_a)": f2(bm[f"{e}:a:O-R2"]["pooled"]), "Q1 O-R2 − actual": sg(rd["Q1"]["pooled"]),
                "Q1 without shrub": sg(rd["Q1"]["pooled_no_shrub"]),
                "O-R2 − O-R2(Zero-DCE)": sg(bm[f"{e}:a:O-R2"]["pooled"] - z["pooled"]),
                "Q2a O-R2 − raw T_a": sg(rd["Q2a"]["pooled"]), "source": src}
    t_six = [six_row(e) for e in ALL6] if full else []

    def class_table(e, key):
        cols = [("raw T (unanchored)", f"{e}:u:raw"), ("O-R2(T) (unanchored)", f"{e}:u:O-R2"), ("raw T_a", f"{e}:a:raw")] + \
               [(c, f"{e}:a:{c}") for c in FULL] + [("actual", "actual"), ("O-R2(GT)", "GT:O-R2")]
        vals = {lab: P(src, key) for lab, src in cols}
        return [{"scene": g, **{lab: f2(vals[lab][g]) for lab, _ in cols}} for g in groups]

    def gap_rows(e):
        gp = R["by_enhancer"][e]["gaps"]
        row = lambda g: {"scene": g, "Q1 O-R2 − actual": sg(gp["Q1"][g]), "Q2a O-R2 − raw T_a": sg(gp["Q2a"][g]),  # noqa: E731
                         "Q2b O-R2 − O-view": sg(gp["Q2b"][g]), "Q3 O-RGB − O-R2": sg(gp["Q3"][g]),
                         "O-WB − O-R2": sg(gp["WB"][g]),
                         **({"S1 O-R2 − O-R2(Zero-DCE)": sg(S1[e]["gaps"][g])} if e in S1 else {})}
        return [row(g) for g in groups]

    t_anchor = [{"scene": sc, "m": f"{res[sc]['m']:.4f}",
                 **{f"mean T, {SHORT[e]}": f"{res[sc]['mean_T'][e]:.3f}" for e in ENH_MORE},
                 **{f"gain a, {SHORT[e]}": f"{res[sc]['gain'][e]:.3f}" for e in ENH_MORE},
                 **{f"clipped, {SHORT[e]}": f"{res[sc]['clipped'][e]:.4f}" for e in ENH_MORE}} for sc in scenes]
    t_drift = [{"scene": sc, "D(GT)": f"{res[sc]['drift']['GT']:.3f}",
                **{f"D({SHORT[e]})": f"{(a4['scenes'][sc]['drift'][f'{e}:a'] if e in A4_ONLY else res[sc]['drift'][f'{e}:a']):.3f}"
                   for e in ALL6}} for sc in scenes]
    t_fit = [{"scene": sc, "target": t, "class": c, "params": res[sc]["fits"][t][c]["n_params"],
              "fit MSE": f"{res[sc]['fits'][t][c]['mse']:.6f}", "start (chosen)": res[sc]["fits"][t][c]["start"],
              "last-10% change (rel.)": f"{res[sc]['fits'][t][c]['conv_rel_change_last10pct']:.1e}",
              "extra L-BFGS passes": res[sc]["fits"][t][c].get("extra_lbfgs_passes", 0)}
             for sc in scenes for t in res[sc]["fits"] for c in res[sc]["fits"][t]]
    t_chk = [{"scene": sc,
              "GT fits vs A3, max Δ dB": f"{res[sc]['checks']['gt_import_max_gap_db']:.4f}",
              "raw T vs A3 (4 enhancers), max Δ dB": f"{res[sc]['checks']['raw_vs_a3_max_gap_db']:.4f}",
              "actual vs its rescore, max Δ dB": f"{res[sc]['checks']['actual_max_gap_db']:.4f}",
              "anchor max |mean(T_a) − m|": f"{res[sc]['checks']['anchor_max_gap']:.1e}",
              "O-WB, O-RGB ≤ O-R2 (all targets)": str(all(res[sc]["checks"]["wb_le_r2"].values())
                                                       and all(res[sc]["checks"]["rgb_le_r2"].values())),
              "converged (all fits)": str(all(res[sc]["checks"]["converged"].values())),
              "C-rep vs A4 summary": f"{rep[sc]['n_scores']} scores, max Δ {rep[sc]['max_db']:.4f} dB; "
                                     f"gain Δ {rep[sc]['gain_gap']:.1e}; m Δ {rep[sc]['m_gap']:.1e}",
              "all pass": str(all(scene_ok(res[sc], e)["all"] for e in ENH_MORE) and rep[sc]["ok"])}
             for sc in scenes]

    lines = [f"- **Checks:** {'all pass' if checks_ok else '**a check FAILS** (see the table)'}; `enhancer_fit.py` and "
             f"`oracle_budget.py` {'unchanged' if unchanged else '**CHANGED**'}; C-rep (Zero-DCE, the GT fits, actual and "
             f"gray-world against A4's summary) max Δ {max(r['max_db'] for r in rep.values()):.4f} dB."]
    for e in NEW:
        w, s1 = R["by_enhancer"][e], S1[e]
        gp = w["gaps"]
        lines.append(
            f"- **{SHORT[e]}** ({META[e][0]} {META[e][1]}): Q1 {sg(gp['Q1']['pooled'])} (without shrub "
            f"{sg(gp['Q1']['pooled_no_shrub'])}) -> **{w['verdict']['Q1']}**; Q2a {sg(gp['Q2a']['pooled'])} -> "
            f"**{w['verdict']['Q2a']}**; Q2b {sg(gp['Q2b']['pooled'])} -> **{w['verdict']['Q2b']}**; Q3 chair "
            f"{sg(gp['Q3'].get('chair', float('nan')))} -> **{w['verdict']['Q3']}**; Q4 "
            + ", ".join(f"{sc} {'n/a' if v is None else f'{v:.2f}'}" for sc, v in w["Q4"].items())
            + f"; S1 vs Zero-DCE {sg(s1['gaps']['pooled'])} (without shrub {sg(s1['gaps']['pooled_no_shrub'])}) -> "
              f"**{s1['verdict']}**.")
    lines.append("- **Nothing is decided by these:** exploratory, post hoc; H1–H4, A4 and E10 keep their verdicts.")

    meta = {"date": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t0), "torch": torch.__version__,
            "args": {k: str(v) for k, v in vars(a).items()}, "scenes": scenes,
            "enhancer_fit_more.py_sha256_16": sha256(Path(__file__))[:16], "enhancer_fit.py_sha256_16": ef_sha0[:16],
            "oracle_budget.py_sha256_16": ob_sha0[:16], "imports_unchanged": unchanged, "checks_ok": checks_ok}
    md = ["# A4+ step 1: LOM's untested enhancers (IAT, LLVE, RetinexNet) through A4's pipeline\n",
          "Readings and guesses logged 2026-12-07 (\"A4+ step 1: readings and guesses\"), before any code or run. "
          f"A4's form: anchor T_a = min(1, a T) with mean m (no GT); threshold {D_THRESH} dB bm PSNR; decision scenes "
          f"{', '.join(DECISION)}; shrub reported only. Zero-DCE refitted as the reproduction check; SCI and MBLLEN "
          "from A4's summary. Every number is *measured*; the venue, year and training columns are from the papers. "
          f"Generated {meta['date']} in {meta['seconds']} s by `enhancer_fit_more.py` "
          f"({meta['enhancer_fit_more.py_sha256_16']}), importing `enhancer_fit.py` ({ef_sha0[:16]}) and "
          f"`oracle_budget.py` ({ob_sha0[:16]}) unchanged.\n",
          "## Readings\n", "\n".join(lines), ""]
    tables = {}
    if t_six:
        tables["S2: the six LOM enhancers by publication year (pooled bm PSNR over five scenes; actual = rung2id "
               f"{f2(P('actual')['pooled'])})"] = t_six
    tables.update({f"bm PSNR, {SHORT[e]} as the target (mean over training views; actual = rung2id, seeds 0–2)":
                   class_table(e, "psnr_gtmean") for e in ENH_MORE})
    tables.update({f"Raw PSNR, {SHORT[e]} as the target": class_table(e, "psnr") for e in ENH_MORE})
    tables.update({f"Gaps, {SHORT[e]} (dB bm PSNR)": gap_rows(e) for e in ENH_MORE})
    tables.update({
        "Anchor: m (rung2id's pseudo-target mean), the enhancers' means, the gain a and the clipped share": t_anchor,
        "S3: drift index D = fit MSE of O-R2 / fit MSE of O-view, anchored targets (SCI, MBLLEN from A4)": t_drift,
        "Fits: parameters, training MSE (to the target), start kept, convergence": t_fit,
        "Checks (A4's, and C-rep against A4's summary)": t_chk})
    for title, rows in tables.items():
        md += [f"\n## {title}\n", md_table(rows)]
    out.mkdir(parents=True)
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    per_view = [r for sc in scenes for r in res[sc]["per_view"]]
    with open(out / "per_view.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_view[0]))
        w.writeheader()
        w.writerows(per_view)
    numbers = {"meta": meta, "readings_lines": lines, "readings": R, "S1": S1, "crep": rep,
               "bm": {src: P(src) for src in res[scenes[0]]["scores"]},
               "raw": {src: P(src, "psnr") for src in res[scenes[0]]["scores"]},
               "scenes": {sc: {k: v for k, v in res[sc].items() if k != "per_view"} for sc in scenes}}
    numbers["readings"].pop("gate", None)  # A4's E10 gate does not apply here
    (out / "numbers.json").write_text(json.dumps(numbers, indent=1, default=float), encoding="utf-8")
    print("\n".join(lines))
    print(f"[enhancer_fit_more] wrote {out} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
