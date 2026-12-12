"""Download OneCurve-GS's pre-trained checkpoints from the v2.0 release into their run folders (M7 step 8).

The release holds the seed-0 checkpoints of the four main models on LOM's five low-light scenes: 20 files, 1.31 GB.
    official  the official Luminance-GS code               -> results/rung0/<scene>_baseline_seed0/
    detach    official with --detach_pseudo_target         -> results/rung0/<scene>_detach_seed0/
    rung2     OneCurve-GS, F initialised at the HE-CDF     -> results/rung2/<scene>_rung2_seed0/
              (the pre-registered default)
    rung2id   OneCurve-GS, F initialised at the identity   -> results/rung2/<scene>_rung2id_seed0/
Each one lands at <run folder>/ckpts/ckpt_9999.pt, next to the run's cfg.json and scores, which the repository
already holds. The viewer, render_3d.py and rescore_runs.py then work without training. The size and sha256 of every
file are fixed below, and a download is moved into place only if both match.

Run from Luminance-GS/examples (stdlib only):
    python download_pretrained.py --list                              # what is available, and what is in place
    python download_pretrained.py --scenes bike --models rung2id      # one checkpoint, 47 MiB
    python download_pretrained.py --models official                   # the five reference runs rescore_runs.py needs
    python download_pretrained.py --all                               # all 20
    python download_pretrained.py --verify                            # check the checkpoints already in place
    python download_pretrained.py --check_release --all               # check the published files; writes nothing
Then, for example, render_3d.py --score ../results/rung2/bike_rung2id_seed0 --out ../results/pretrained_check
re-scores a checkpoint and compares it with the run's recorded rescore/val_summary.json (PASS or FAIL).

Maintainer only (how the release's files were made):
    python download_pretrained.py --stage ../../release_assets/v2.0  # renamed copies + SHA256SUMS.txt, for upload

Asset names: <scene>_<run variant>_seed0.pt (official is the run variant "baseline"). The checkpoints hold only
"step" (9999) and "splats" (means3d, scales, quats, opacities, sh0, shN, adjust_k, adjust_b), as torch.save wrote
them; the curve is not needed to render.
"""

import argparse
import hashlib
import os
import shutil
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent
sys.path.insert(0, str(EXAMPLES))

from paths import CODE_ROOT  # noqa: E402
from protected import refuse_finished  # noqa: E402

REPO = "bartkw12/OneCurve-GS"  # renamed from Research-Project-Luminance-GS on 2026-12-11; GitHub redirects old URLs
TAG = "v2.0"
BASE_URL = f"https://github.com/{REPO}/releases/download/{TAG}/"
SUMS = "SHA256SUMS.txt"
STEP = 9999
RESULTS = CODE_ROOT / "results"

SCENES = ("buu", "chair", "sofa", "bike", "shrub")
MODELS = {"official": ("rung0", "baseline"), "detach": ("rung0", "detach"),
          "rung2": ("rung2", "rung2"), "rung2id": ("rung2", "rung2id")}
ALIASES = {"baseline": "official"}

# (scene, run variant, bytes, sha256) of results/<root>/<scene>_<variant>_seed0/ckpts/ckpt_9999.pt, measured on
# 2026-12-10 on the PC that trained them (the runs of tag v2.0)
CKPTS = [
    ("buu", "baseline", 21953635, "71962de02a3fce8369c9f7cd8c65ab9f11e8fb70c03ca0cedebca4182739284c"),
    ("buu", "detach", 20640547, "12e5d5b3fb4a7ae836c76f50165345f127fb2e4b12b5bb9081246747a4182369"),
    ("buu", "rung2", 22177443, "2e1e9111bf0cf2c2d3b5cc8adefc89b3b4d9673b25b06e495560ac4d7c3b7eee"),
    ("buu", "rung2id", 21776995, "57ebe5cd440858314c127994e9294af006479b90888826b90f97d60eeb98af80"),
    ("chair", "baseline", 12080035, "105d2394f4e19cb8ad5eb159c7c39a9495e25a1011e56efdef7c8ee4b20ac9c8"),
    ("chair", "detach", 15974435, "3960edc0304ef4e533c255dfaaf0f063a3100dfdc1f393e7c89c8e18a8d66e61"),
    ("chair", "rung2", 13535395, "a028037e4302e8aa24f4b4d20c8e73369b0a6d1be9ebd533a84adba473f35211"),
    ("chair", "rung2id", 12517027, "4781777f3743be2e0685145480f88e0fbc358dc77ada4f343162503aa9095144"),
    ("sofa", "baseline", 8808867, "24f65f221c0c7266509c06bb3bd9c2559025e4ecc62b7a977485c7f0f382acc2"),
    ("sofa", "detach", 10297955, "3da29bf5e50b72349f3b03b83fcf48f3a0fbd37d40ed561ac93f86805e070ccf"),
    ("sofa", "rung2", 10920675, "afa3b5061b7907a3960305252eb26cac4b6bd1b8f435b2ae3ce2d8b121aeaf95"),
    ("sofa", "rung2id", 9984675, "4bc01a2e3a46ef800f83fbee8e126dc4f5367a86bcf408f3a9435a4bb7c8ff97"),
    ("bike", "baseline", 45938915, "fe2794615bb56f39a949e7974a7fe02073f840487aa762cf4f4477e8226bf5a8"),
    ("bike", "detach", 61156835, "bcb40d4b7eb315e2277322134e75723375536efed050174c77d247ca5d5cb0e8"),
    ("bike", "rung2", 59811619, "9fa289ca8e07fb074e9391f48082b3ab0e465291ae0d286c5309d955c95e2964"),
    ("bike", "rung2id", 48924387, "ae7f0ea5f94306175eb1df36945c53799af13c75391b7a674abb4619c0e6d37d"),
    ("shrub", "baseline", 222762595, "b3001b2d5afca9849bce4a431e18ad7dccbf6aa26ab505e1c1c9700cc3d99bbd"),
    ("shrub", "detach", 229272995, "d5d33bec3fb979716c264365a08a845d784e0bef75188b76c40934b729d1b095"),
    ("shrub", "rung2", 231584611, "7a048eb782420296444186cc33efd49d249943a9bbe342b5b09ba8b613b28a7a"),
    ("shrub", "rung2id", 231083235, "14f0a65a07d9e0f8a96f25ba158d92864fdd52e7c3d3e1b52bb50d4e138bc3cd"),
]

CHUNK = 8 * 2 ** 20
TIMEOUT = 60
TRIES = 3
UA = {"User-Agent": "download_pretrained.py"}


class Ckpt:
    def __init__(self, scene, variant, nbytes, sha256):
        self.scene, self.variant, self.bytes, self.sha256 = scene, variant, nbytes, sha256
        self.model = next(m for m, (_, v) in MODELS.items() if v == variant)
        self.root = MODELS[self.model][0]
        self.asset = f"{scene}_{variant}_seed0.pt"
        self.run_dir = RESULTS / self.root / f"{scene}_{variant}_seed0"
        self.dest = self.run_dir / "ckpts" / f"ckpt_{STEP}.pt"

    @property
    def rel(self):
        return self.dest.relative_to(CODE_ROOT).as_posix()

    def mib(self):
        return self.bytes / 2 ** 20


ALL = [Ckpt(*c) for c in CKPTS]


# ------------------------------------------------------------------ hashing and fetching
def hash_file(path: Path):
    h, n = hashlib.sha256(), 0
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
            n += len(b)
    return n, h.hexdigest()


def state(c: Ckpt) -> str:
    """'ok', 'missing' or 'DIFFERENT' for the file at c.dest."""
    if not c.dest.exists():
        return "missing"
    n, sha = hash_file(c.dest)
    return "ok" if (n, sha) == (c.bytes, c.sha256) else "DIFFERENT"


def fetch(url: str, sink, expected: int, label: str):
    """Stream url into sink(bytes) with retries; returns (bytes, sha256). Progress at each quarter for big files."""
    last = None
    for attempt in range(1, TRIES + 1):
        h, n, marks = hashlib.sha256(), 0, [expected * q // 4 for q in (1, 2, 3)]
        try:
            sink(None)  # reset
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=TIMEOUT) as r:
                for b in iter(lambda: r.read(CHUNK), b""):
                    h.update(b)
                    sink(b)
                    n += len(b)
                    while marks and n >= marks[0] and expected > 50 * 2 ** 20:
                        print(f"    {label}: {n / 2 ** 20:.0f} of {expected / 2 ** 20:.0f} MiB", flush=True)
                        marks.pop(0)
            return n, h.hexdigest()
        except urllib.error.HTTPError as e:  # 404 and the like: retrying will not help
            raise SystemExit(f"[download_pretrained] {url}: HTTP {e.code} {e.reason}")
        except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
            last = e
            print(f"    {label}: attempt {attempt} of {TRIES} failed ({e})", flush=True)
            time.sleep(2 * attempt)
    raise SystemExit(f"[download_pretrained] {url}: gave up after {TRIES} attempts ({last})")


class FileSink:
    """Writes to <dest>.part; reset on each attempt."""

    def __init__(self, path: Path):
        self.path, self.f = path, None

    def __call__(self, b):
        if b is None:
            self.close()
            self.f = open(self.path, "wb")
        else:
            self.f.write(b)

    def close(self):
        if self.f:
            self.f.close()
            self.f = None


# ------------------------------------------------------------------ modes
def select(a, default_all: bool):
    if a.all or (default_all and not a.scenes and not a.models):
        return list(ALL)
    if not a.scenes and not a.models:
        raise SystemExit("[download_pretrained] choose --all, or --scenes and/or --models (see --list)")
    models = {ALIASES.get(m, m) for m in (a.models or MODELS)}
    scenes = set(a.scenes or SCENES)
    return [c for c in ALL if c.scene in scenes and c.model in models]


def mode_list(items):
    print(f"{'scene':6} {'model':8} {'MiB':>6}  {'in place?':9}  file")
    for c in items:
        print(f"{c.scene:6} {c.model:8} {c.mib():6.1f}  {state(c):9}  {c.rel}")
    print(f"{len(items)} checkpoints, {sum(c.bytes for c in items) / 1e9:.2f} GB; release: {BASE_URL}")
    return 0


def mode_download(items, base_url: str, force: bool):
    bad, got, gotb = 0, 0, 0
    total = sum(c.bytes for c in items)
    print(f"[download_pretrained] {len(items)} checkpoints, {total / 2 ** 20:.0f} MiB at most, from {base_url}")
    for c in items:
        if not (c.run_dir / "cfg.json").exists():
            print(f"  FAIL  {c.asset}: no run folder {c.run_dir} (run this inside a clone of the repository)")
            bad += 1
            continue
        s = state(c)
        if s == "ok":
            print(f"  ok    {c.rel} (already in place)")
            continue
        if s == "DIFFERENT" and not force:
            print(f"  FAIL  {c.rel}: a different file is in place (--force replaces it)")
            bad += 1
            continue
        ck = refuse_finished(c.dest.parent, "download_pretrained")
        ck.mkdir(exist_ok=True)
        part = c.dest.with_name(c.dest.name + ".part")
        sink = FileSink(part)
        try:
            n, sha = fetch(base_url + c.asset, sink, c.bytes, c.asset)
        except BaseException:
            sink.close()
            part.unlink(missing_ok=True)
            raise
        sink.close()
        if (n, sha) != (c.bytes, c.sha256):
            part.unlink()
            print(f"  FAIL  {c.asset}: got {n} bytes, sha256 {sha[:16]}..., expected {c.bytes}, {c.sha256[:16]}...")
            bad += 1
            continue
        os.replace(part, c.dest)
        got, gotb = got + 1, gotb + n
        print(f"  new   {c.rel} ({n / 2 ** 20:.1f} MiB, sha256 ok)", flush=True)
    print(f"[download_pretrained] downloaded {got} ({gotb / 2 ** 20:.0f} MiB); "
          f"{len(items) - got - bad} already in place; {bad} failed")
    return 1 if bad else 0


def mode_verify(items):
    counts = {"ok": 0, "missing": 0, "DIFFERENT": 0}
    for c in items:
        s = state(c)
        counts[s] += 1
        if s != "missing":
            print(f"  {s:9} {c.rel}")
    print(f"[download_pretrained] verify: {counts['ok']} ok, {counts['DIFFERENT']} different, "
          f"{counts['missing']} not downloaded (of {len(items)})")
    return 1 if counts["DIFFERENT"] else 0


def mode_check_release(items, base_url: str):
    """Download each selected asset into memory only and compare it with the table; and SHA256SUMS.txt with the table."""
    bad = 0
    buf = []
    n, _ = fetch(base_url + SUMS, lambda b: buf.clear() if b is None else buf.append(b), 0, SUMS)
    listed = {}
    for line in b"".join(buf).decode("utf-8").splitlines():
        if line.strip():
            sha, name = line.split(None, 1)
            listed[name.strip().lstrip("*")] = sha
    want = {c.asset: c.sha256 for c in ALL}
    same = listed == want
    bad += not same
    print(f"  {'ok  ' if same else 'FAIL'}  {SUMS}: {len(listed)} entries, "
          f"{'equal to' if same else 'different from'} this script's table")
    for c in items:
        n, sha = fetch(base_url + c.asset, lambda b: None, c.bytes, c.asset)
        ok = (n, sha) == (c.bytes, c.sha256)
        bad += not ok
        print(f"  {'ok  ' if ok else 'FAIL'}  {c.asset}: {n} bytes, sha256 {sha[:16]}...", flush=True)
    print(f"[download_pretrained] check_release: {len(items) + 1 - bad} ok, {bad} failed")
    return 1 if bad else 0


def mode_stage(items, out: Path):
    """Maintainer: copy the checkpoints in place (each checked against the table) to out/<asset>, and SHA256SUMS.txt."""
    out = refuse_finished(out, "download_pretrained")
    if RESULTS.resolve() in out.parents or out == RESULTS.resolve():
        raise SystemExit(f"[download_pretrained] --stage: refusing to write under results/: {out}")
    if len(items) != len(ALL):
        raise SystemExit("[download_pretrained] --stage writes the whole release: use it without --scenes/--models")
    out.mkdir(parents=True, exist_ok=True)
    for c in items:
        s = state(c)
        if s != "ok":
            raise SystemExit(f"[download_pretrained] --stage: {c.rel} is {s}")
        shutil.copyfile(c.dest, out / c.asset)
        if hash_file(out / c.asset) != (c.bytes, c.sha256):
            raise SystemExit(f"[download_pretrained] --stage: the copy {out / c.asset} does not match")
        print(f"  staged {c.asset} ({c.mib():.1f} MiB)", flush=True)
    with open(out / SUMS, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{c.sha256}  {c.asset}\n" for c in ALL)
    print(f"[download_pretrained] staged {len(items)} checkpoints and {SUMS} in {out}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--list", action="store_true", help="list the checkpoints and whether each is in place")
    g.add_argument("--verify", action="store_true", help="check the checkpoints in place (no network)")
    g.add_argument("--check_release", action="store_true", help="download into memory and compare; writes nothing")
    g.add_argument("--stage", type=Path, metavar="DIR", help="maintainer: write the release's files to DIR")
    ap.add_argument("--all", action="store_true", help="all 20 checkpoints")
    ap.add_argument("--scenes", nargs="+", choices=SCENES)
    ap.add_argument("--models", nargs="+", choices=[*MODELS, *ALIASES])
    ap.add_argument("--force", action="store_true", help="replace a different file in place")
    ap.add_argument("--base_url", default=BASE_URL, help="another location of the release's files (a mirror, file:///)")
    a = ap.parse_args()
    base = a.base_url if a.base_url.endswith("/") else a.base_url + "/"
    if a.list:
        return mode_list(select(a, default_all=True))
    if a.verify:
        return mode_verify(select(a, default_all=True))
    if a.stage:
        return mode_stage(select(a, default_all=True), a.stage)
    if a.check_release:
        return mode_check_release(select(a, default_all=False), base)
    return mode_download(select(a, default_all=False), base, a.force)


if __name__ == "__main__":
    sys.exit(main())
