"""Check all three-length Stage 7 peak receipts without rerunning a traversal.

With --export DIR also reconstruct the five original worker sources, byte for
byte. The patches are ordinary zero-context unified diffs. This reader accepts
only their one-file, no-context form and never takes paths from the patches.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROWS = (74, 83, 95)
# Starting catalogue size, number of starts of length at most 24.
STARTS = {14: (5081, 24), 13: (11069, 36), 12: (19864, 110),
          11: (651982, 185), 10: (903466, 295)}
HEADER = "rows endpoints eligible survivors"


def raw(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


def patched(source, path):
    lines = source.splitlines(keepends=True)
    patch = raw(path).decode().splitlines(keepends=True)
    assert patch[:2] == ["--- a/worker.cpp\n", "+++ b/worker.cpp\n"]
    out = []
    at, i = 0, 2
    while i < len(patch):
        m = re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n", patch[i])
        assert m, (path, patch[i])
        old, drop, new, add = map(int, m.groups("1"))
        start = old - int(drop > 0)
        assert at <= start <= len(lines)
        out.extend(lines[at:start])
        assert len(out) == new - int(add > 0)
        i += 1
        assert patch[i:i+drop] == ["-" + line for line in lines[start:start+drop]]
        at = start + drop
        i += drop
        for line in patch[i:i+add]:
            assert line.startswith("+")
            out.append(line[1:])
        i += add
    return "".join(out + lines[at:])


def sources():
    files = {13: raw(HERE / "peak13.cpp").decode()}
    for base, peak in [(13, 14), (13, 12), (12, 11), (12, 10)]:
        files[peak] = patched(files[base], HERE / f"peak{base}-to-{peak}.patch")
    return {k: s.encode() for k, s in files.items()}


def counters(lines, totals):
    assert len(lines) == 5 and lines[0] == HEADER
    local = [0, 0, 0]
    for r, line in zip(ROWS, lines[1:4]):
        row, endpoints, eligible, survivors = map(int, line.split())
        assert row == r and endpoints >= eligible >= survivors == 0
        for j, count in enumerate((endpoints, eligible, survivors)):
            totals[r][j] += count
            local[j] += count
    m = re.fullmatch(r"visits (\d+) endpoints (\d+) eligible (\d+) survivors (\d+)", lines[-1])
    assert m and int(m[1]) > 0 and list(map(int, m.groups()[1:])) == local
    return int(m[1]), *local


def verify(data, cpp):
    assert data["weights_sha256"] == sha256(raw(HERE.parent / "weights.hpp")).hexdigest()
    assert data["high_source_sha256"] == sha256(raw(HERE.parent / "peaks.cpp")).hexdigest()
    totals = {r: [0, 0, 0] for r in ROWS}
    high = data["high_stdout"]
    assert high[:2] == ["seeds 3954 nodes 60413767 over20 0 trie 512191",
                        "independent jobs 19068 workers 8"]
    assert high[-1] == "All peak jobs checked"
    runs = {"15-20": [19068, 3954 * 23, *counters(high[2:-1], totals)]}
    parts = {(d["peak"], d["part"]): d for d in data["parts"]}
    assert len(parts) == len(data["parts"]) == 20
    assert set(parts) == {(k, i) for k in STARTS for i in range(4)}
    for k, (n, short) in STARTS.items():
        jobs = n + 22 * short
        acc = [0] * 6
        for i in range(4):
            d = parts[k, i]
            assert sha256(cpp[k]).hexdigest() == d["source_sha256"]
            lines = d["stdout"]
            # The first 23*short jobs each try one join. The rest try all 23.
            size = len(range(i, jobs, 4))
            pairs = 23 * size - 22 * len(range(i, short * 23, 4))
            assert lines[:4] == [
                "Generating positive-prefix catalogue on one worker",
                f"seeds {n} nodes 60413767 over20 0 trie 512191",
                f"peak{k} jobs {jobs} pairs {23*n}",
                f"selected jobs {size} pairs {pairs} workers 8"]
            assert lines[-1] == f"PEAK{k} SHARD {i}/4 ZERO SURVIVORS"
            row = [size, pairs, *counters(lines[4:-1], totals)]
            acc = [x+y for x, y in zip(acc, row)]
        assert acc[:2] == [jobs, 23 * n]
        runs[str(k)] = acc
    assert totals == {74: [1299209, 195468, 0], 83: [135904, 484, 0], 95: [387, 0, 0]}
    assert list(map(sum, zip(*runs.values()))) == [1624830, 36694568, 304829254404, 1435500, 195952, 0]
    return runs, totals


def check(export=None):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    ledger = raw(HERE / "runs.json")
    assert sha256(ledger).hexdigest() == "fc91d9ea54e548fcca74cd46c4d46a0326ccffd098d3c7eda8a89e64456cfa6e"
    cpp = sources()
    runs, totals = verify(json.loads(ledger), cpp)
    if export is not None:
        export.mkdir(parents=True, exist_ok=False)
        for peak, content in cpp.items():
            (export / f"peak{peak}.cpp").write_bytes(content)
        (export / "weights.hpp").write_bytes(raw(HERE.parent / "weights.hpp"))
        (export / "peaks.cpp").write_bytes(raw(HERE.parent / "peaks.cpp"))
    return runs, totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="write verified C++ sources into a new directory")
    runs, totals = check(parser.parse_args().export)
    print("peak jobs pairs visits endpoints eligible survivors")
    for name, row in runs.items():
        print(name, *row)
    print("rows endpoints eligible survivors")
    for r, row in totals.items():
        print(r, *row)
