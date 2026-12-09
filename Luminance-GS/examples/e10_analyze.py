"""E10 readings (Implementation_guides/A4_enhancer_target_plan.md section 7.4; logged 2026-12-06, "A4/E10 step 0 and
predictions"). Reads the E10 runs in results/enhfit/ and the rung2id runs in results/rung2/ (read only); detach from
results/rung0/ for the exploratory H1 rule. Writes only results/enhfit/summary_e10*/ (or a smoke folder).

Rules as rung2_ablation.py: paired by seed; noise = sqrt of the mean of the two arms' seed variances
(vexp_analyze.paired); real beyond 2x noise; pooled = per seed, the mean over scenes, then paired; checked against
pooled without shrub; shrub never decides. Verdict form (E7's): help = pooled bm PSNR higher or pooled LPIPS lower,
beyond 2x noise; harm = (1) any decision scene's bm PSNR below -2x noise, (2) pooled bm PSNR lower, or pooled SSIM or
LPIPS worse, beyond 2x noise; "improves" = help and no harm, "mixed" = both, "hurts" = harm only, else "no effect".

Checks (plan 7.3): every run present and ok; the main code's sha256 as logged; each run's cfg is rung2id's plus its E10
target; the re-score carries the run's target (provenance); each run's re-scored pseudo-targets equal A4's per view
within 0.01 dB; fixed targets give the same cross-view inconsistency in every seed.

    python e10_analyze.py                         (-> results/enhfit/summary_e10/)
    python e10_analyze.py --selftest              (every arm read from rung2id: every effect 0; -> smoke_e10_selftest/)
"""

import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from protected import refuse_finished  # noqa: E402
from paths import portable  # noqa: E402  (M7 7b: cfg.json's recorded paths, read in this clone)
from rung0_analyze import md_table  # noqa: E402
from vexp_analyze import paired  # noqa: E402  (imported only)

RESULTS = EXAMPLES.parent / "results"
ENHFIT, RUNG2, RUNG0 = RESULTS / "enhfit", RESULTS / "rung2", RESULTS / "rung0"
A4_PER_VIEW = ENHFIT / "summary" / "per_view.csv"
A4_MANIFEST = ENHFIT / "targets" / "manifest.json"
SCENES = ["buu", "chair", "sofa", "bike", "shrub"]
DECISION = ["buu", "chair", "sofa", "bike"]
SEEDS = [0, 1, 2]
REAL = 2.0
TOL_DB = 0.01
KEYS = ["psnr_gtmean", "psnr", "ssim", "lpips", "hue_err_sat_deg"]
# the main code as logged in "A4/E10 step 0 and predictions" (sha256 prefixes; protected.py changes as outputs finish)
MAIN_SHA16 = {"simple_trainer_ours.py": "02fab0a518bb355d", "diagnostics.py": "c5932f9af6d0f78e",
              "rung2.py": "4cca4ca091e19d59", "rung3.py": "d8d973674f20d78e", "run_rung0.py": "fd73b56ab1e3c81d",
              "rescore_runs.py": "6fe42aea5183b435", "rung2_ablation.py": "4aea715aa5778417",
              "rung2_analyze.py": "a9abb6fca70e814d", "rung2_preview.py": "160c4a67e8c2909b",
              "oracle_budget.py": "da444d1cc746d463"}
ARMS = {"rung2id": RUNG2, "enhraw": ENHFIT, "enhfit": ENHFIT, "r2idfix": ENHFIT, "enhfitrgb": ENHFIT}
A4_SOURCE = {"enhfit": "enh_zerodce:a:O-R2", "enhraw": "enh_zerodce:a:raw", "enhfitrgb": "enh_zerodce:a:O-RGB",
             "r2idfix": "actual"}
KIND = {"enhfit": "fit", "enhraw": "raw", "enhfitrgb": "fitrgb", "r2idfix": "r2idfix_seed{seed}"}
COMPARISONS = [("R0", "r2idfix", "rung2id", "frozen against evolving, our own target (reported; guess no effect)"),
               ("R1", "enhfit", "rung2id", "idea 1 in renders (guess improves)"),
               ("R1b", "enhfit", "r2idfix", "idea 1, both targets fixed (guess improves)"),
               ("R2", "enhfit", "enhraw", "the shared-curve projection in renders (guess improves)"),
               ("R3", "enhfitrgb", "enhfit", "idea 2 in renders (guess mixed)")]
REQUIRED = {"curve_model": "rung2", "rung2_F_init": "identity", "rung2_attach": "none", "dark_branch": "shared",
            "exp_name": "low", "max_steps": 10000}


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_csv(p: Path) -> list:
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def guard(out: Path) -> Path:
    out = refuse_finished(out, "e10_analyze")
    if out.parent != ENHFIT.resolve() or not (out.name.startswith("summary_e10") or out.name.startswith("smoke")):
        raise SystemExit(f"[e10_analyze] refusing to write to {out}: use results/enhfit/summary_e10* or smoke*")
    return out


def ok_runs(root: Path) -> set:
    p = root / "runs.csv"
    return {r["run"] for r in read_csv(p) if r.get("ok") == "True"} if p.exists() else set()


def load(root: Path, scene: str, variant: str, seed: int, oks: set) -> dict:
    name = f"{scene}_{variant}_seed{seed}"
    d = root / name
    if name not in oks or not (d / "rescore" / "val_summary.json").exists():
        raise SystemExit(f"[e10_analyze] {d}: missing, not ok in runs.csv, or not re-scored")
    cons = read_csv(d / "rescore" / "consistency.csv")
    return {"dir": d, "name": name, "cfg": json.loads((d / "cfg.json").read_text()),
            "rescore_cfg": json.loads((d / "rescore" / "cfg.json").read_text()) if (d / "rescore" / "cfg.json").exists()
            else {},
            "val": json.loads((d / "rescore" / "val_summary.json").read_text()),
            "pseudo": {r["view"]: r for r in read_csv(d / "rescore" / "pseudo_targets.csv")},
            "rel_l1_pseudo": float(np.nanmean([float(r["rel_l1_pseudo"]) for r in cons])),
            "rel_l1_gt": float(np.nanmean([float(r["rel_l1_gt"]) for r in cons]))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--selftest", action="store_true", help="read every arm from rung2id (every effect must be 0)")
    ap.add_argument("--scenes", nargs="+", default=SCENES, choices=SCENES)
    a = ap.parse_args()
    out = guard(a.out or (ENHFIT / ("smoke_e10_selftest" if a.selftest else "summary_e10")))
    t0 = time.time()
    scenes = [s for s in SCENES if s in a.scenes]
    arms = {k: v for k, v in ARMS.items()
            if a.selftest or k == "rung2id" or (v / f"{scenes[0]}_{k}_seed0").exists()}  # enhfitrgb only if run
    oks = {root: ok_runs(root) for root in set(ARMS.values()) | {RUNG0}}
    src = lambda arm: ("rung2id", RUNG2) if a.selftest else (arm, ARMS[arm])  # noqa: E731
    runs = {arm: {(sc, s): load(src(arm)[1], sc, src(arm)[0], s, oks[src(arm)[1]]) for sc in scenes for s in SEEDS}
            for arm in arms}
    detach = {(sc, s): load(RUNG0, sc, "detach", s, oks[RUNG0]) for sc in DECISION if sc in scenes for s in SEEDS}

    # ---- checks
    checks = {}
    checks["main_code_unchanged"] = {f: sha256(EXAMPLES / f)[:16] == h for f, h in MAIN_SHA16.items()}
    a4 = read_csv(A4_PER_VIEW)
    ref = {}
    for r in a4:
        ref.setdefault((r["scene"], r["source"], r["seed"]), {})[r["view"]] = (float(r["psnr"]), float(r["psnr_gtmean"]))
    cfg_ok, prov_ok, gaps, fixed_spread = {}, {}, {}, {}
    for arm in arms:
        if arm == "rung2id" or a.selftest:
            continue
        for (sc, s), r in runs[arm].items():
            c, rc = r["cfg"], r["rescore_cfg"]
            want_kind = KIND[arm].format(seed=s)
            cfg_ok[r["name"]] = all(c.get(k) == v for k, v in REQUIRED.items()) and c.get("seed") == s and \
                (c.get("rung2_color") or "rgb") == "rgb" and int(c.get("rung3_zones") or 1) == 1 and \
                c.get("e10_kind") == want_kind and not c.get("e10_passthrough") and \
                portable(c.get("pseudo_target_dir", "")) == (ENHFIT / "targets").resolve()
            prov_ok[r["name"]] = rc.get("pseudo_target_dir") == c.get("pseudo_target_dir") and \
                rc.get("e10_kind") == c.get("e10_kind")
            want = ref[(sc, A4_SOURCE[arm], str(s) if arm == "r2idfix" else "")]
            gaps[r["name"]] = max(max(abs(float(r["pseudo"][v]["pseudo_psnr"]) - x[0]),
                                      abs(float(r["pseudo"][v]["pseudo_psnr_gtmean"]) - x[1])) for v, x in want.items())
        if arm in ("enhraw", "enhfit", "enhfitrgb"):
            for sc in scenes:
                v = [runs[arm][(sc, s)]["rel_l1_pseudo"] for s in SEEDS]
                fixed_spread[f"{sc}_{arm}"] = float(max(v) - min(v))
    checks["cfg_ok"] = cfg_ok
    checks["provenance_ok"] = prov_ok
    checks["target_max_gap_db"] = gaps
    checks["fixed_target_rel_l1_spread"] = fixed_spread
    checks_pass = (all(checks["main_code_unchanged"].values()) and all(cfg_ok.values()) and all(prov_ok.values())
                   and all(g <= TOL_DB for g in gaps.values()) and all(x <= 1e-6 for x in fixed_spread.values()))

    # ---- effects
    G = {sc: [sc] for sc in scenes}
    G["pooled"] = list(scenes)
    G["pooled_no_shrub"] = [s for s in scenes if s != "shrub"]

    def vals(rs, key, g):
        return np.array([np.mean([rs[(sc, s)]["val"][key] for sc in G[g]]) for s in SEEDS])

    def eff(A, B, key, g):
        return paired(vals(runs[A], key, g), vals(runs[B], key, g))

    def verdict(A, B, g):
        bm, lp, ss = eff(A, B, "psnr_gtmean", g), eff(A, B, "lpips", g), eff(A, B, "ssim", g)
        help_ = (bm["real"] and bm["diff"] > 0) or (lp["real"] and lp["diff"] < 0)
        harm = [f"{sc} bm PSNR {eff(A, B, 'psnr_gtmean', sc)['diff']:+.2f} ({eff(A, B, 'psnr_gtmean', sc)['x_noise']:+.1f}×)"
                for sc in DECISION if sc in scenes and eff(A, B, "psnr_gtmean", sc)["x_noise"] < -REAL]
        if bm["real"] and bm["diff"] < 0:
            harm.append(f"{g} bm PSNR {bm['diff']:+.2f}")
        if ss["real"] and ss["diff"] < 0:
            harm.append(f"{g} SSIM {ss['diff']:+.4f}")
        if lp["real"] and lp["diff"] > 0:
            harm.append(f"{g} LPIPS {lp['diff']:+.4f}")
        word = "improves" if help_ and not harm else "mixed" if help_ else "hurts" if harm else "no effect"
        return word, help_, harm

    fx = lambda e, nd: f"{e['diff']:+.{nd}f} ({e['x_noise']:+.1f}×{'*' if e['real'] else ''})"  # noqa: E731
    readings, eff_rows, numbers_eff = {}, [], {}
    full = all(sc in scenes for sc in DECISION) and "shrub" in scenes
    for tag, A, B, what in COMPARISONS:
        if A not in arms or B not in arms:
            readings[tag] = {"verdict": "not run"}
            continue
        w, h, harm = verdict(A, B, "pooled")
        w_ns, _, _ = verdict(A, B, "pooled_no_shrub")
        readings[tag] = {"comparison": f"{A} − {B}", "what": what,
                         "verdict": (w if checks_pass else "not testable") if full else "n/a (needs all five scenes)",
                         "verdict_no_shrub": w_ns, "help": h, "harm": harm}
        for g in list(scenes) + ["pooled", "pooled_no_shrub"]:
            row = {"comparison": f"{tag} {A} − {B}", "scene": g}
            for k, nd in (("psnr_gtmean", 2), ("psnr", 2), ("ssim", 4), ("lpips", 4)):
                e = eff(A, B, k, g)
                row[k] = fx(e, nd)
                numbers_eff.setdefault(tag, {}).setdefault(g, {})[k] = e
            if g == "bike":
                row["hue_err_sat_deg"] = fx(eff(A, B, "hue_err_sat_deg", g), 2)
            eff_rows.append(row)

    # ---- reported: per-arm metrics, target inconsistency, pseudo-to-render link, brightness, H1 rule
    man = json.loads(A4_MANIFEST.read_text())
    pm = lambda x, nd: f"{np.mean(x):.{nd}f} ± {np.std(x, ddof=1):.{nd}f}"  # noqa: E731
    arm_rows = [{"arm": arm, "scene": sc, **{k: pm([runs[arm][(sc, s)]["val"][k] for s in SEEDS], 4 if k in ("ssim", "lpips") else 2)
                                            for k in KEYS},
                 "pseudo bm (train views)": f"{np.mean([np.mean([float(x['pseudo_psnr_gtmean']) for x in runs[arm][(sc, s)]['pseudo'].values()]) for s in SEEDS]):.2f}",
                 "target inconsistency rel L1": f"{np.mean([runs[arm][(sc, s)]['rel_l1_pseudo'] for s in SEEDS]):.4f}",
                 "GT rel L1": f"{np.mean([runs[arm][(sc, s)]['rel_l1_gt'] for s in SEEDS]):.4f}",
                 "mean render": f"{np.mean([runs[arm][(sc, s)]['val'].get('mean_render', np.nan) for s in SEEDS]):.3f}",
                 "m (A4)": f"{man['scenes'][sc]['m']:.3f}"}
                for arm in arms for sc in scenes]
    h1_rows, h1_pass = [], 0
    if "enhfit" in arms:
        for sc in [s for s in DECISION if s in scenes]:
            row = {"scene": sc}
            for k, sign in (("psnr_gtmean", -1), ("ssim", -1), ("lpips", +1)):
                e = paired(np.array([runs["enhfit"][(sc, s)]["val"][k] for s in SEEDS]),
                           np.array([detach[(sc, s)]["val"][k] for s in SEEDS]))
                ok = not (sign * e["x_noise"] > REAL)
                h1_pass += ok
                row[k] = fx(e, 4 if k != "psnr_gtmean" else 2) + ("" if ok else " FAIL")
            h1_rows.append(row)

    out.mkdir(parents=True, exist_ok=True)
    dec = [f"- **Built-in checks** (plan 7.3): {'all pass' if checks_pass else '**a check FAILS** (see numbers.json)'}."]
    for tag, A, B, what in COMPARISONS:
        r = readings[tag]
        if r["verdict"] == "not run":
            dec.append(f"- **{tag}** ({A} − {B}): not run.")
            continue
        bm, lp = numbers_eff[tag]["pooled"]["psnr_gtmean"], numbers_eff[tag]["pooled"]["lpips"]
        dec.append(f"- **{tag}** ({A} − {B}; {what}): pooled bm PSNR {fx(bm, 2)}, LPIPS {fx(lp, 4)}; harm: "
                   f"{'; '.join(r['harm']) if r['harm'] else 'none'} -> **{r['verdict']}**"
                   + ("" if r["verdict_no_shrub"] == r["verdict"] or not full else f" (without shrub: {r['verdict_no_shrub']})")
                   + ".")
    if h1_rows:
        dec.append(f"- **H1 rule, enhfit − detach** (exploratory): {h1_pass}/{3 * len(h1_rows)} checks pass.")
    dec.append("- **Nothing is decided by these** (plan): a pilot for the report's future-work section.")
    md = ["# E10: rung2id trained on fixed pseudo-targets (LOM)\n",
          f"Readings logged 2026-12-06 (\"A4/E10 step 0 and predictions\"). Paired by seed (0–2); real beyond 2× noise (*); "
          f"pooled = per seed the mean over scenes. Every number is *measured*. Generated {time.strftime('%Y-%m-%d %H:%M')} "
          f"by `e10_analyze.py` ({sha256(Path(__file__))[:16]}){' — SELFTEST (every arm read from rung2id)' if a.selftest else ''}.\n",
          "## Readings\n", "\n".join(dec), "",
          "\n## Effects (A − B; × noise; * = real)\n", md_table(eff_rows),
          "\n## Per arm (validation, mean ± sd over seeds; pseudo-targets and their inconsistency from the re-score)\n",
          md_table(arm_rows)]
    if h1_rows:
        md += ["\n## H1 rule, enhfit − detach (exploratory)\n", md_table(h1_rows)]
    (out / "tables.md").write_text("\n".join(md), encoding="utf-8")
    (out / "numbers.json").write_text(json.dumps({"readings": readings, "effects": numbers_eff, "checks": checks,
                                                  "checks_pass": checks_pass, "h1_pass": h1_pass,
                                                  "selftest": a.selftest}, indent=1, default=float), encoding="utf-8")
    print("\n".join(dec))
    print(f"[e10_analyze] wrote {out} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
