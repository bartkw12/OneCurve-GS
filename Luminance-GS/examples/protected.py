"""CLAUDE.md rule 6 in code: the finished output folders that no script may write into (added 2026-11-26, M6 step 1).

Stdlib only. The analysis, replay and figure scripts import it (rung2_analyze, rung2_ablation, rung2_replay,
rung2_preview, rung2_headstart, oracle_budget, e7_preview, render_3d, final_figures, enhancer_fit, e10_runs,
enhancer_fit_more); the
trainer never does. Keep FINISHED, CLAUDE.md rule 6 and the `ask` list in .claude/settings.json
in step. The older scripts rung0_analyze, rung05_analyze and vexp_analyze do not use it.
"""

from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"
FINISHED = [RESULTS / p for p in (
    # Rungs 0 and 0.5, M1
    "rung0/summary", "rung0/summary_rung05", "vexp/summary",
    # M3 (since 2026-11-24)
    "rung2/summary", "rung2/summary_seed0", "rung2/summary_headstart", "rung2/summary_headstart_seeds012",
    "rung2/preview_final",
    # the 2026-11-11 previews behind the shape-prior decision (since 2026-11-26)
    "rung2/preview", "rung2/preview_lrF1e-2",
    # M5 and E5 (since 2026-11-26)
    "rung2/summary_h3", "rung2/summary_noprior", "rung2/summary_h2b", "rung2/summary_rung2id", "rung2/summary_e5",
    "rung2/summary_e5_h1", "rung2/replay_long",
    "h1b/summary", "h1b/summary_seeds012345",
    "overexp/summary", "overexp/summary_e5", "overexp/preview",
    # M6: the preview holding plan 4.3's pre-registered predictions (logged 2026-11-27 with its sha256)
    "rung3/preview",
    # M6 results (since 2026-11-27): --mode rung3, and the two exploratory --mode h1 outputs
    "rung3/summary", "rung3/summary_h1", "overexp/summary_m6",
    # M6 A2, the long replay (since 2026-11-28)
    "rung3/replay_long",
    # M6b: the preview holding plan 4.4's pre-registered predictions (logged 2026-12-02 with its sha256)
    "rung3b/preview",
    # A3, the oracle error budget (since 2026-12-02)
    "oracle/summary",
    # M6b results (since 2026-12-02): --mode rung3b, and the two exploratory --mode h1 outputs
    "rung3b/summary", "rung3b/summary_h1", "overexp/summary_m6b",
    # E7: the preview holding plan 4.3's pre-registered predictions (logged 2026-12-03 with its sha256)
    "rung2/preview_e7",
    # pre-freeze extras' results (since 2026-12-05): E9 --mode dose; E8 --mode long50k (four decision scenes as
    # logged, and with shrub) and render_3d.py --score's in-run 10k/25k scores; E7 --mode mix and its --mode h1
    "vexp2/summary",
    "long50k/summary", "long50k/summary_5scenes", "long50k/ckpt_scores",
    "rung2/summary_e7", "rung2/summary_e7_h1",
    # V1's figures and videos (since 2026-12-06). The subfolders, not results/final_figures/ itself, so that
    # final_figures.py (which writes only under results/final_figures/) can still make new figures in a new subfolder
    "final_figures/v1a", "final_figures/v1c", "final_figures/videos",
    # A4 (since 2026-12-06): enhancer_fit.py's summary, and E10's fixed targets (E10's runs depend on them). The
    # subfolders, not results/enhfit/ itself, where E10's runs and summary go
    "enhfit/summary", "enhfit/targets",
    # E10's results (since 2026-12-07): e10_analyze.py's summary (E10's runs stay in results/enhfit/)
    "enhfit/summary_e10",
    # A4+ step 1 (since 2026-12-07): enhancer_fit_more.py's summary (LOM's IAT, LLVE and RetinexNet through A4)
    "enhfit/summary_more",
    # M7 step 4 (since 2026-12-09): final_tables.py's tables, scorecard, README blocks and figures
    "final_tables",
)]


def is_finished(out: Path) -> bool:
    """True if out is a finished folder or lies inside one."""
    out = Path(out).resolve()
    return any(out == p.resolve() or p.resolve() in out.parents for p in FINISHED)


def refuse_finished(out: Path, tag: str) -> Path:
    """The resolved out, or SystemExit (before anything is written) if it is a finished folder or inside one."""
    out = Path(out).resolve()
    if is_finished(out):
        raise SystemExit(f"[{tag}] refusing to write to {out}: a finished folder (CLAUDE.md rule 6; protected.py)")
    return out


if __name__ == "__main__":
    for p in FINISHED:
        print(f"{'exists ' if p.exists() else 'MISSING'}  {p.relative_to(RESULTS.parent)}")
