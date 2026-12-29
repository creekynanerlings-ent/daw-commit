"""How fast history search is in a big project (not run in CI).

Builds a project with many versions of a large Live Set (the test sets'
tracks copied over and over), each version changing one track's volume, then
times reading history, the first search and a later one, and working out
every version's summary.

    uv run python scripts/bench_search.py --versions 500 --size-mb 30 --dir /tmp/bench
    uv run python scripts/bench_search.py --dir /tmp/bench --reuse   # time again, same project

The project is kept in --dir (delete it when done: it takes about
versions x size / 8 of disk).
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import random
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from dawcommit.als.als import LiveSet  # noqa: E402
from dawcommit.cli import main as climain  # noqa: E402
from dawcommit.project import Repo  # noqa: E402

LIVE = os.path.join(ROOT, "upstream", "r3v", "testdata", "live")


def big_set(size_mb: float) -> LiveSet:
    """The biggest test set, its tracks copied (with new ids) until its XML is about size_mb."""
    s = LiveSet.load(os.path.join(LIVE, "Split-B.als"))
    tracks = s.tracks_elem()
    originals = list(tracks.children)
    next_id = max(int(t.id) for t in s.tracks()) + 1
    start = len(s.xml())
    per_round = len(LiveSet(tracks).xml())  # (the tracks' share: one more copy of them adds about this much)
    for i in range(max(0, round((size_mb * 1_000_000 - start) / per_round * len(originals)))):
        t = originals[i % len(originals)].clone()
        t.set("Id", str(next_id))
        name = t.find("Name/EffectiveName")
        if name is not None:
            name.set("Value", f"{name.attr('Value')} {next_id}")
        tracks.append(t)
        next_id += 1
    return s


def volume(t) -> object:
    return t.elem.find("DeviceChain/Mixer/Volume/Manual")


def build(folder: str, versions: int, size_mb: float) -> str:
    if os.path.exists(folder):
        shutil.rmtree(folder)
    root = os.path.join(folder, "Big Song Project")
    os.makedirs(os.path.join(root, "Ableton Project Info"))
    os.environ["R3V_AUTHOR"] = "bench"
    s = big_set(size_mb)
    path = os.path.join(root, "Big Song.als")
    s.save(path)
    r = Repo.init(root)
    rng = random.Random(1)
    tracks = [t for t in s.tracks() if volume(t) is not None]
    words = ["kick", "snare", "bass", "pad", "vocal", "chorus", "drop", "bridge", "mix", "reese"]
    t0 = time.perf_counter()
    for n in range(versions):
        if n:
            v = volume(rng.choice(tracks))
            v.set("Value", str(round(rng.uniform(0.1, 1.0), 4)))
            s.save(path)
        r.snapshot(f"Take {n}: {rng.choice(words)} {rng.choice(words)}")
        if n % 50 == 0:
            print(f"  {n}/{versions} versions ({time.perf_counter() - t0:.0f}s)", flush=True)
    print(f"built {versions} versions of a {len(s.xml()) / 1e6:.1f} MB set in {time.perf_counter() - t0:.0f}s")
    return root


def dcm(root: str, *args: str) -> tuple[float, dict]:
    out = io.StringIO()
    t = time.perf_counter()
    with contextlib.redirect_stderr(io.StringIO()):
        code = climain.main(["-C", root, *args, "--json"], stdout=out)
    took = time.perf_counter() - t
    assert code == 0, out.getvalue()[:500]
    return took, json.loads(out.getvalue())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--versions", type=int, default=500)
    ap.add_argument("--size-mb", type=float, default=30)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--reuse", action="store_true", help="time the project already in --dir")
    ap.add_argument("--fresh-cache", action="store_true", help="delete the summaries cache first")
    a = ap.parse_args()
    os.environ["DCM_CONFIG_DIR"] = os.path.join(a.dir, "config")
    root = os.path.join(a.dir, "Big Song Project") if a.reuse else build(a.dir, a.versions, a.size_mb)
    cache = os.path.join(root, ".r3v", "summaries.json")
    if a.fresh_cache or not a.reuse:
        with contextlib.suppress(FileNotFoundError):
            os.remove(cache)
    took, r = dcm(root, "log", "--all", "-n", "1000")
    print(f"history ({len(r['result']['versions'])} versions): {took:.2f}s")
    took, r = dcm(root, "log", "--all", "-n", "1000", "--search", "reese bass")
    print(f"first search: {took:.2f}s ({len(r['result']['versions'])} found)")
    took, r = dcm(root, "log", "--all", "-n", "1000", "--search", "kick")
    print(f"later search: {took:.2f}s ({len(r['result']['versions'])} found)")
    if any(c == "summaries" for c in climain.COMMANDS):
        took, _ = dcm(root, "summaries")
        print(f"all summaries (dcm summaries): {took:.1f}s")
    took, r = dcm(root, "log", "--all", "-n", "1000", "--search", "down")
    print(f"search with every summary cached: {took:.2f}s ({len(r['result']['versions'])} found)")


if __name__ == "__main__":
    main()
