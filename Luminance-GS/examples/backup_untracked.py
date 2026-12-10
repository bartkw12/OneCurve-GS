"""Back up everything GitHub does not hold (M7 step 8): every file git does not track, with a sha256 manifest, and a
bundle of the repository's history.

Run from Luminance-GS/examples (stdlib only; needs git on PATH):
    python backup_untracked.py --manifest                       # list and hash -> archive/backup_manifest.csv, .json
    python backup_untracked.py --copy   X:/OneCurve-GS_backup   # git bundle, then every listed file, hashed on the way
    python backup_untracked.py --verify X:/OneCurve-GS_backup   # re-read every file on the destination

Listed: every file that `git ls-files --others` reports (ignored or untracked), except
  - in a ckpts/ folder, every checkpoint but the last one (the highest step); --all_ckpts keeps them all;
  - __pycache__/, *.pyc and *.part files;
  - release_assets/ (renamed copies of 20 checkpoints that are listed anyway; download_pretrained.py --stage);
  - the manifest files themselves.
On the destination:
    OneCurve-GS.bundle           every branch and tag (git bundle create --all)
    files/<repository path>      the listed files, at their repository paths
    backup_manifest.csv, .json   the manifest; verify_<time>.txt, one report per --verify
Restore: git clone <dest>/OneCurve-GS.bundle OneCurve-GS, then copy <dest>/files/* into the clone.

--copy stops if the files no longer match the manifest (a file added, removed or resized: run --manifest again), and
skips files already on the destination with the manifest's size (--verify then reads them). --only PREFIX limits
--copy and --verify to repository paths that start with PREFIX (tests, partial copies).
Reads the repository; writes only archive/backup_manifest.* and the destination.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]  # examples -> Luminance-GS -> the repository root
MANIFEST = REPO / "archive" / "backup_manifest.csv"
META = MANIFEST.with_suffix(".json")
OWN = {MANIFEST.relative_to(REPO).as_posix(), META.relative_to(REPO).as_posix()}
BUNDLE = "OneCurve-GS.bundle"
SKIP_PREFIX = ("release_assets/",)
CKPT = re.compile(r"^(.*/ckpts/)ckpt_(\d+)\.pt$")
CHUNK = 8 * 2 ** 20
FIELDS = ["path", "bytes", "sha256", "mtime_utc"]


def git(*args, cwd=REPO) -> bytes:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, check=True).stdout


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Progress:
    def __init__(self, total_bytes: int, n: int, label: str):
        self.total, self.n, self.label, self.t0 = total_bytes, n, label, time.time()
        self.done_b, self.done_n, self.next_b = 0, 0, 5e9

    def step(self, nbytes: int):
        self.done_b += nbytes
        self.done_n += 1
        if self.done_b >= self.next_b or self.done_n == self.n:
            dt = max(time.time() - self.t0, 1e-6)
            print(f"  {self.label}: {self.done_n} of {self.n} files, {self.done_b / 1e9:.1f} of {self.total / 1e9:.1f} GB "
                  f"({self.done_b / dt / 1e6:.0f} MB/s, {dt / 60:.1f} min)", flush=True)
            self.next_b = self.done_b + 5e9


def copy_hash(src: Path, dst=None):
    """sha256 of src, copied to dst on the way when dst is given; returns (bytes, sha256)."""
    h, n = hashlib.sha256(), 0
    out = open(dst, "wb") if dst else None
    try:
        with open(src, "rb") as f:
            for b in iter(lambda: f.read(CHUNK), b""):
                h.update(b)
                n += len(b)
                if out:
                    out.write(b)
    finally:
        if out:
            out.close()
    return n, h.hexdigest()


# ------------------------------------------------------------------ the listing
def listing(all_ckpts: bool):
    paths = [p for p in git("ls-files", "--others", "-z").decode("utf-8").split("\0") if p]
    last = {}
    for p in paths:
        m = CKPT.match(p)
        if m:
            last[m.group(1)] = max(last.get(m.group(1), -1), int(m.group(2)))
    keep, dropped = [], {"older checkpoints": [0, 0], "caches and .part": [0, 0], "release_assets/": [0, 0]}

    def drop(key, p):
        dropped[key][0] += 1
        dropped[key][1] += (REPO / p).stat().st_size

    for p in paths:
        if p in OWN:
            continue
        if "__pycache__/" in p or p.endswith((".pyc", ".part")):
            drop("caches and .part", p)
            continue
        if p.startswith(SKIP_PREFIX):
            drop("release_assets/", p)
            continue
        m = CKPT.match(p)
        if m and not all_ckpts and int(m.group(2)) != last[m.group(1)]:
            drop("older checkpoints", p)
            continue
        keep.append(p)
    return sorted(keep), dropped


def area(p: str) -> str:
    """A coarse group for the summary: checkpoints, videos, or the first two or three path parts."""
    if CKPT.match(p):
        return "checkpoints"
    if p.lower().endswith((".mp4", ".mkv")):
        return "videos"
    parts = p.split("/")
    if parts[0] == "Luminance-GS" and len(parts) > 3 and parts[1] in ("data", "results"):
        return "/".join(parts[:3])
    return "/".join(parts[:2]) if len(parts) > 2 else parts[0] if len(parts) > 1 else "(root files)"


def read_manifest(path: Path):
    with open(path, newline="", encoding="utf-8") as f:
        return [dict(r, bytes=int(r["bytes"])) for r in csv.DictReader(f)]


# ------------------------------------------------------------------ modes
def mode_manifest(all_ckpts: bool):
    paths, dropped = listing(all_ckpts)
    sizes = {p: (REPO / p).stat().st_size for p in paths}
    total = sum(sizes.values())
    print(f"[backup] {len(paths)} files, {total / 1e9:.2f} GB to hash; left out: "
          + "; ".join(f"{k} {n} files, {b / 1e9:.2f} GB" for k, (n, b) in dropped.items()), flush=True)
    prog, rows = Progress(total, len(paths), "hashed"), []
    for p in paths:
        st = (REPO / p).stat()
        n, sha = copy_hash(REPO / p)
        rows.append({"path": p, "bytes": n, "sha256": sha,
                     "mtime_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        prog.step(n)
    by_area = {}
    for r in rows:
        a = by_area.setdefault(area(r["path"]), [0, 0])
        a[0] += 1
        a[1] += r["bytes"]
    dirty = [ln for ln in git("status", "--porcelain", "--untracked-files=no").decode("utf-8").splitlines() if ln]
    meta = {"created_utc": now_utc(), "repository": str(REPO),
            "head": git("rev-parse", "HEAD").decode().strip(),
            "branch": git("branch", "--show-current").decode().strip(),
            "tracked_files_with_uncommitted_changes": dirty,
            "all_ckpts": all_ckpts, "n_files": len(rows), "total_bytes": sum(r["bytes"] for r in rows),
            "left_out": {k: {"files": n, "bytes": b} for k, (n, b) in dropped.items()},
            "by_area": {k: {"files": n, "bytes": b} for k, (n, b) in sorted(by_area.items(), key=lambda kv: -kv[1][1])},
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    MANIFEST.parent.mkdir(exist_ok=True)
    tmp = MANIFEST.with_name(MANIFEST.name + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, MANIFEST)
    META.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    for k, v in meta["by_area"].items():
        print(f"  {v['bytes'] / 1e9:8.3f} GB {v['files']:7d} files  {k}")
    print(f"[backup] manifest: {MANIFEST} ({len(rows)} files, {meta['total_bytes'] / 1e9:.2f} GB)")
    if dirty:
        print(f"[backup] note: {len(dirty)} tracked files have uncommitted changes; the bundle holds commits only")
    return 0


def check_dest(dest: Path) -> Path:
    dest = dest.resolve()
    if dest == REPO or REPO in dest.parents:
        raise SystemExit(f"[backup] refusing a destination inside the repository: {dest}")
    if dest.drive and dest.drive.upper() == REPO.drive.upper():
        print(f"[backup] warning: {dest} is on the repository's own drive ({REPO.drive}), so it does not protect "
              "against that disk failing")
    return dest


def mode_copy(dest: Path, only: str, force: bool):
    dest = check_dest(dest)
    rows, meta = read_manifest(MANIFEST), json.loads(META.read_text(encoding="utf-8"))
    cur, _ = listing(meta["all_ckpts"])
    man = {r["path"]: r for r in rows}
    curset = set(cur)
    added = [p for p in cur if p not in man]
    removed = [p for p in man if p not in curset]
    resized = [p for p in cur if p in man and (REPO / p).stat().st_size != man[p]["bytes"]]
    if added or removed or resized:
        print(f"[backup] the files changed since the manifest ({meta['created_utc']}): {len(added)} added, "
              f"{len(removed)} removed, {len(resized)} resized; first: {(added + removed + resized)[:5]}")
        if not force:
            raise SystemExit("[backup] run --manifest again (or --force to copy the manifest's files as listed)")
        rows = [r for r in rows if r["path"] in curset]
    sel = [r for r in rows if r["path"].startswith(only)] if only else rows
    todo = [r for r in sel if not ((dest / "files" / r["path"]).exists()
                                   and (dest / "files" / r["path"]).stat().st_size == r["bytes"])]
    need = sum(r["bytes"] for r in todo)
    probe = dest if dest.exists() else next(p for p in dest.parents if p.exists())
    free = shutil.disk_usage(probe).free
    print(f"[backup] {len(sel)} files selected, {len(todo)} to copy ({need / 1e9:.2f} GB); "
          f"{free / 1e9:.1f} GB free on {probe}")
    if need + 0.5e9 > free:
        raise SystemExit("[backup] not enough free space on the destination")
    longest = max((len(str(dest / "files" / r["path"])) for r in sel), default=0)
    if os.name == "nt" and longest > 259:
        print(f"[backup] warning: the longest destination path has {longest} characters (Windows' limit is 259 "
              "unless long paths are enabled)")
    dest.mkdir(parents=True, exist_ok=True)
    # 1. the history
    t0 = time.time()
    git("bundle", "create", str(dest / BUNDLE), "--all")
    git("bundle", "verify", str(dest / BUNDLE))
    print(f"[backup] {BUNDLE}: {(dest / BUNDLE).stat().st_size / 1e6:.0f} MB, verified ({time.time() - t0:.0f} s)")
    if meta["tracked_files_with_uncommitted_changes"]:
        print(f"[backup] note: {len(meta['tracked_files_with_uncommitted_changes'])} tracked files had uncommitted "
              "changes when the manifest was made; the bundle holds commits only")
    # 2. the files
    bad, prog = [], Progress(need, len(todo), "copied")
    for r in todo:
        src, dst = REPO / r["path"], dest / "files" / r["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        part = dst.with_name(dst.name + ".part")
        n, sha = copy_hash(src, part)
        if (n, sha) != (r["bytes"], r["sha256"]):
            part.unlink()
            bad.append(r["path"])
            print(f"  CHANGED since the manifest, not copied: {r['path']}")
        else:
            os.replace(part, dst)
            st = src.stat()
            os.utime(dst, (st.st_atime, st.st_mtime))
        prog.step(n)
    for p in (MANIFEST, META):
        shutil.copyfile(p, dest / p.name)
    print(f"[backup] copied {len(todo) - len(bad)} files, {len(sel) - len(todo)} already there, {len(bad)} changed; "
          f"manifest copied to {dest}. Next: --verify {dest}")
    return 1 if bad else 0


def mode_verify(dest: Path, only: str):
    dest = dest.resolve()
    man = dest / MANIFEST.name if (dest / MANIFEST.name).exists() else MANIFEST
    rows = read_manifest(man)
    sel = [r for r in rows if r["path"].startswith(only)] if only else rows
    total = sum(r["bytes"] for r in sel)
    print(f"[backup] verifying {len(sel)} files ({total / 1e9:.2f} GB) in {dest} against {man}", flush=True)
    missing, wrong, prog = [], [], Progress(total, len(sel), "verified")
    for r in sel:
        p = dest / "files" / r["path"]
        if not p.exists():
            missing.append(r["path"])
            prog.step(0)
            continue
        n, sha = copy_hash(p)
        if (n, sha) != (r["bytes"], r["sha256"]):
            wrong.append(r["path"])
        prog.step(n)
    bundle = dest / BUNDLE
    if bundle.exists():
        try:
            git("bundle", "verify", str(bundle))
            heads = git("bundle", "list-heads", str(bundle)).decode("utf-8").splitlines()
            bundle_msg = f"ok ({len(heads)} refs, {bundle.stat().st_size / 1e6:.0f} MB)"
        except subprocess.CalledProcessError as e:
            bundle_msg = f"FAIL: {e.stderr.decode('utf-8', 'replace').strip()}"
    else:
        bundle_msg = "FAIL: missing"
    ok = not missing and not wrong and bundle_msg.startswith("ok")
    lines = [f"verify {now_utc()}: {'PASS' if ok else 'FAIL'}",
             f"destination {dest}; manifest {man}" + (f"; only paths starting with {only!r}" if only else ""),
             f"files: {len(sel) - len(missing) - len(wrong)} ok, {len(wrong)} different, {len(missing)} missing "
             f"(of {len(sel)}, {total / 1e9:.2f} GB)",
             f"bundle {BUNDLE}: {bundle_msg}",
             *[f"DIFFERENT {p}" for p in wrong], *[f"MISSING {p}" for p in missing]]
    report = dest / f"verify_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:4]) + (f"\n  ({len(wrong) + len(missing)} problems listed in {report})" if not ok else ""))
    print(f"[backup] report: {report}")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--manifest", action="store_true", help="list and hash the files -> archive/backup_manifest.*")
    g.add_argument("--copy", type=Path, metavar="DEST", help="bundle and copy to DEST")
    g.add_argument("--verify", type=Path, metavar="DEST", help="re-read DEST against the manifest")
    ap.add_argument("--all_ckpts", action="store_true", help="--manifest: keep every checkpoint, not only the last")
    ap.add_argument("--only", default="", metavar="PREFIX", help="--copy/--verify: only paths starting with PREFIX")
    ap.add_argument("--force", action="store_true", help="--copy: go ahead although the files changed")
    a = ap.parse_args()
    if a.manifest:
        return mode_manifest(a.all_ckpts)
    if a.copy:
        return mode_copy(a.copy, a.only, a.force)
    return mode_verify(a.verify, a.only)


if __name__ == "__main__":
    sys.exit(main())
