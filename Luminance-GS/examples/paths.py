"""Paths recorded in run files, read in whichever clone of the repository is running (M7 step 7b, added 2026-12-09).

Every run's cfg.json (data_dir, result_dir, ...) and every re-score's val_summary.json (ref_depth_run) store absolute
Windows paths from the PC the experiments ran on, for example
    I:\\Python\\Research\\3DGS\\Luminance-GS\\Luminance-GS\\Luminance-GS\\data\\LOM_full\\buu.
portable() maps such a path onto this clone: the part after the last "Luminance-GS/data/" or "Luminance-GS/results/"
(either slash) is joined to this clone's Luminance-GS/data/ or Luminance-GS/results/. Any other path is resolved as
before (a relative path against examples/). On the PC that wrote the runs the mapped path is the recorded path
itself, so the scripts behave exactly as when the results were made (the code at tag v2.0); in another clone, or on
another operating system, the runs' own data and results are found in that clone.

Stdlib only. Used by vexp_analyze.as_path (and so rung2_analyze, rung2_ablation, final_tables), render_3d,
final_figures, e7_preview, rescore_runs, e10_runs, e10_analyze and rung2_headstart. sha256_matches() is used by
rung2_ablation's check of the pre-registered preview files (their logged hashes are of the Windows CRLF bytes).
"""

import hashlib
import re
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent
CODE_ROOT = EXAMPLES.parent  # the Luminance-GS/ folder that holds examples/, data/ and results/
_MARK = re.compile(r"^(?:.*/)?Luminance-GS/(data|results)(?:/(.*))?$")  # greedy prefix: the last occurrence


def portable(p) -> Path:
    """A recorded path as a resolved path in this clone (see the module docstring)."""
    s = str(p).replace("\\", "/")
    m = _MARK.match(s)
    if m:
        return (CODE_ROOT / m.group(1) / (m.group(2) or "")).resolve()
    q = Path(s)
    return (q if q.is_absolute() else EXAMPLES / q).resolve()


def sha256_matches(path, logged: str) -> bool:
    """True if the file's sha256 is the logged one, with its line endings as read (CRLF, LF) or both normalised.

    git stores text with LF and checks it out with the platform's line endings (core.autocrlf), so a file hashed on
    the Windows PC that wrote it (CRLF) reads as LF in a Linux or macOS clone. Any change other than line endings
    still fails. On the PC that wrote the file the raw bytes match, as before."""
    raw = Path(path).read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    return logged in {hashlib.sha256(b).hexdigest() for b in (raw, lf, lf.replace(b"\n", b"\r\n"))}


if __name__ == "__main__":
    for x in (r"I:\Python\Research\3DGS\Luminance-GS\Luminance-GS\Luminance-GS\data\LOM_full\buu",
              "/home/someone/OneCurve-GS/Luminance-GS/results/rung0/buu_baseline_seed0", "../data/LOM_vexp/sofa"):
        print(f"{x}\n  -> {portable(x)}")
