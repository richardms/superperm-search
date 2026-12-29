"""Issue 182 (docs/symbol_reinsert.md): the stored results of taking symbols out and putting them back.

The strings behind each line are read again from the repository (the record, data/known, data/corpus, the sample
files of data/symbol_reinsert), so every count in the data is checked against its string.  Two lists of uphill
moves at six symbols and one second step of the record are run again."""
from __future__ import annotations

import gzip
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")
pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "symbol_reinsert"))

import control  # noqa: E402
import reinsert  # noqa: E402
import uphill  # noqa: E402

sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))
import nearest  # noqa: E402
from superperm.constructions import recursive_superperm  # noqa: E402
from superperm.corpus import canonical  # noqa: E402

D = ROOT / "data" / "symbol_reinsert"
RECORD = "".join((ROOT / "data" / "n7_5905_rebuilt_from_teodorescu_kernel.txt").read_text().split())


def rows(name):
    op = gzip.open if name.endswith(".gz") else open
    with op(D / name, "rt") as fh:
        return [json.loads(x) for x in fh]


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def corpus_strings():
    """canonical sha -> string, for every string of data/corpus."""
    out = {}
    for d in map(json.loads, open(ROOT / "data" / "corpus" / "index.jsonl")):
        out[d["sha"]] = (d["file"], d["line"])
    lines = {}
    for f in {f for f, _ in out.values()}:
        p = ROOT / "data" / "corpus" / f
        op = gzip.open if f.endswith(".gz") else open
        with op(p, "rt") as fh:
            lines[f] = [x.split()[-1] for x in fh if x.strip()]
    return {h: lines[f][line - 1] for h, (f, line) in out.items()}


def is_superpermutation(t, n):
    want = {"".join(p) for p in itertools.permutations(sorted(set(t)))}
    return len(set(t)) == n and want <= {t[i:i + n] for i in range(len(t) - n + 1)}


def test_every_case_counts_the_copies_of_its_string():
    egan = [x.split()[-1] for x in open(ROOT / "data" / "known" / "egan_7_5906_all83.txt") if x.strip()]
    corpus = corpus_strings()
    n6 = {int(x.split()[0]): x.split()[1] for x in open(D / "n6_sample.txt")}
    n8 = {}
    for name in ("n8_46173.txt.gz", "n8_46174.txt.gz"):
        with gzip.open(D / name, "rt") as fh:
            s = fh.read().strip()
        n8[sha(s)] = s
    seen = set()
    for d in rows("fewest.jsonl") + rows("others.jsonl"):
        if d["source"] == "record":
            s = RECORD
        elif d["source"] == "egan":
            s = egan[d["line"] - 1]
        elif d["source"] == "corpus":
            s = corpus[d["corpus_sha"]]
            assert sha(canonical(s)) == d["corpus_sha"]
        elif d["source"] == "published":
            s = "".join((ROOT / "data" / d["file"]).read_text().split())
        elif d["source"] == "n6":
            s = n6[d["line"]]
        else:
            s = n8[d["sha"]]
        assert sha(s) == d["sha"] and len(s) == d["length"] and s.count(d["z"]) == d["own"]
        key = (d["source"], "result" in d, d["sha"], d["z"])
        assert key not in seen
        seen.add(key)
    assert all(d["result"] == "optimal" for d in rows("fewest.jsonl"))
    assert all(d["status"] == "complete" and d["found"] == 0 for d in rows("others.jsonl"))
    assert {d["z"] for d in rows("fewest.jsonl") if d["source"] == "record"} == set("1234567")


def test_the_uphill_lists_are_complete_and_only_symbol_7_of_the_record_moves():
    summary = {(d["source"], d["z"]): d for d in rows("uphill_moves.jsonl")}
    assert all(d["status"] == "complete" for d in summary.values())
    assert {z: d["moves"] for (src, z), d in summary.items() if src == "record"} == dict(
        zip("1234567", (0, 0, 0, 0, 0, 0, 90)))
    assert {z: d["moves"] for (src, z), d in summary.items() if src == "n6_873"} == dict(
        zip("123456", (0, 0, 0, 0, 22, 94)))
    moves = rows("uphill_strings.jsonl.gz")
    for src in ("record", "n6_873"):
        for z in {z for (s2, z), d in summary.items() if s2 == src and d["moves"]}:
            got = sorted(d["index"] for d in moves if (d["source"], d["z"]) == (src, z))
            assert got == list(range(summary[src, z]["moves"]))


def test_every_uphill_string_is_the_record_with_symbol_7_moved_and_new():
    W, own = reinsert.without(RECORD, "7")
    # new when found; on 28 December they were gathered into the corpus themselves
    corpus = {e["sha"] for e in map(json.loads, open(ROOT / "data" / "corpus" / "index.jsonl"))
              if e["technique"] != "symbol_reinsert"}
    moves = [d for d in rows("uphill_strings.jsonl.gz") if d["source"] == "record"]
    for d in moves:
        t = d["string"]
        Wt, gaps = reinsert.without(t, "7")
        assert len(t) == 5906 and Wt == W and sha(t) == d["sha"] and sha(canonical(t)) == d["canonical_sha"]
        assert d["removed"] and set(d["removed"]) <= own and len(d["added"]) == len(d["removed"]) + 1
        assert gaps == (own - set(d["removed"])) | set(d["added"])
        assert is_superpermutation(t, 7)
        assert d["canonical_sha"] not in corpus
        assert set(d["second"].values()) <= {"optimal"}
    assert len({d["canonical_sha"] for d in moves}) == len(moves) == 90


def test_the_second_step_counts_the_copies_of_its_string():
    moves = {(d["source"], d["z"], d["index"]): d for d in rows("uphill_strings.jsonl.gz")}
    seen = set()
    for r in rows("uphill_second.jsonl"):
        d = moves[r["source"], r["z"], r["index"]]
        assert r["y"] != r["z"] and d["string"].count(r["y"]) == r["own"] and r["result"] == "optimal"
        assert d["second"][r["y"]] == r["result"]
        seen.add((r["source"], r["z"], r["index"], r["y"]))
    assert len(seen) == sum(len(d["second"]) for d in moves.values())
    n6 = [d for d in moves.values() if d["source"] == "n6_873"]
    assert all(len(d["second"]) == 5 for d in n6)


def test_the_uphill_moves_at_six_symbols_come_out_again():
    s = recursive_superperm(6)
    stored = rows("uphill_strings.jsonl.gz")
    for z in "56":
        found, status, _ = uphill.moves(s, z, 1000, 120)
        want = {d["string"] for d in stored if (d["source"], d["z"]) == ("n6_873", z)}
        assert status == "complete" and {t for t, _, _ in found} == want and all(len(t) == 874 for t in want)


def test_one_second_step_of_the_record_comes_out_again():
    second = [r for r in rows("uphill_second.jsonl") if r["source"] == "record"]
    r = min(second, key=lambda r: r["seconds"])
    (d,) = [d for d in rows("uphill_strings.jsonl.gz") if (d["source"], d["index"]) == ("record", r["index"])]
    got = reinsert.fewest(d["string"], r["y"], 300)
    assert got["result"] == "optimal" and got["own"] == r["own"]


def test_the_windows_found_no_other_placement():
    wins = rows("pairs_record_windows.jsonl")
    assert {"57", "12", "13"} <= {d["pair"] for d in wins}
    assert {d["status"] for d in wins} <= {"complete", "time"} and {d["limit"] for d in wins} <= {30, 600}
    assert all(d["first"]["status"] == "time" for d in wins if d["limit"] == 600)
    for p in sorted({d["pair"] for d in wins}):
        ws = sorted((d["lo"], d["hi"]) for d in wins if d["pair"] == p)
        assert ws[0][0] == 0 and all(b[0] - a[0] == 50 for a, b in zip(ws, ws[1:]))
        W = "".join(c for c in RECORD if c not in p)
        assert ws[-1][1] == len(W)
        words = []
        cur = ""
        for c in RECORD:
            if c in p:
                cur += c
            else:
                words.append(cur)
                cur = ""
        words.append(cur)
        for d in wins:
            if d["pair"] == p:
                assert d["own_inside"] == sum(len(w) for w in words[d["lo"]:d["hi"] + 1])


def test_the_uphill_strings_keep_the_record_s_structure():
    (rec,) = nearest.nearest([RECORD])
    moves = [d for d in rows("uphill_strings.jsonl.gz") if d["source"] == "record"]
    got = nearest.nearest([d["string"] for d in moves[:10]])
    assert rec["apart"] == 0
    for d, r in zip(moves[:10], got):
        assert r["nearest"] == rec["nearest"] == d["census"]["nearest"] and r["apart"] == d["census"]["apart"] <= 1
    assert all(d["census"]["nearest"] == rec["nearest"] and d["census"]["apart"] <= 1 for d in moves)


def test_the_control_comes_out_again():
    ctl = rows("control.jsonl.gz")
    assert {d["n"] for d in ctl} == {5, 6, 7}
    for n in (5, 6, 7):
        rs = sorted((d for d in ctl if d["n"] == n), key=lambda d: d["index"])
        assert len({d["seed"] for d in rs}) == 1 and [d["index"] for d in rs] == list(range(len(rs)))
        rng = random.Random(rs[0]["seed"])
        for d in rs:
            assert control.greedy(n, rng) == d["start_string"]
            assert d["proved"] and d["start"] - d["end"] == d["moves"] >= 0
            assert is_superpermutation(d["end_string"], n) and len(d["end_string"]) == d["end"]
            assert set(d["first"]) == set(d["alt"]) == set(d["start_string"])
    for d in [d for d in ctl if d["n"] == 5][:6]:
        again = control.one(5, d["seed"], d["index"], d["start_string"], 60)
        assert {k: v for k, v in again.items() if k != "seconds"} == {k: v for k, v in d.items() if k != "seconds"}
