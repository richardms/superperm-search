"""The packed part of data/corpus (experiments/gather_corpus/bulk.py): its list agrees with its files, and samples of
the strings are what the list says.  `bulk.py check` checks every string (some minutes)."""
import collections
import hashlib
import json
import lzma
import random
import sys
from pathlib import Path

import pytest

pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "gather_corpus"))
import bulk  # noqa: E402

LISTED = json.loads((CORPUS / "collections.json").read_text())["collections"]
SEVEN = [c for c in LISTED if c["n"] == 7]


def smaller(s, n):
    """Canonical form, written again here so that the test does not lean on the tool."""
    out = []
    for t in (s, s[::-1]):
        names = {}
        out.append("".join(names.setdefault(ch, "123456789AB"[len(names)]) for ch in t))
    return min(out)


def whole(s, n):
    count = 1
    for k in range(2, n + 1):
        count *= k
    return len({w for i in range(len(s) - n + 1) if len(set(w := s[i:i + n])) == n}) == count


def test_the_list_names_every_packed_file_once():
    assert [(c["n"], c["technique"]) for c in LISTED] == [(c.n, c.id) for c in bulk.COLLECTIONS]
    files = [c[k] for c in LISTED for k in ("strings", "list")]
    assert sorted(files) == sorted(p.relative_to(CORPUS).as_posix() for p in CORPUS.rglob("*.lzma"))
    for c in LISTED:
        assert sum(c["by_length"].values()) == c["count"] > 0
        assert c["relation"] in ("new", "near relative") and c["issues"] and c["how"]
        assert (CORPUS / c["strings"]).stat().st_size < 50e6        # GitHub warns from 50 MB


def test_the_names_are_different_and_not_in_the_index():
    seen = {json.loads(x)["sha"] for x in open(CORPUS / "index.jsonl")}
    count = collections.Counter()
    for c in LISTED:
        rows = list(bulk.rows(c))
        assert len(rows) == c["count"]
        assert {str(k): v for k, v in collections.Counter(int(r["length"]) for r in rows).items()} == c["by_length"]
        assert sum(r["loose_form_of"] is not None for r in rows) == c["loose"]
        assert sum(r["published_as"] is not None for r in rows) == c["published"]
        names = {r["name"] for r in rows}
        assert len(names) == len(rows) and not names & seen
        seen |= names
        count[c["n"]] += len(rows)
    assert dict(count) == {7: 301_438, 8: 39_061, 9: 27, 10: 278, 11: 30}


@pytest.mark.parametrize("c", [c for c in SEVEN if c["count"] < 8000], ids=lambda c: c["technique"])
def test_the_strings_of_the_small_files(c):
    """The file has the listed content; a sample of its strings holds every permutation."""
    text = lzma.open(CORPUS / c["strings"]).read()
    assert hashlib.sha256(text).hexdigest() == c["sha256_unpacked"]
    lines, rows = text.decode().splitlines(), list(bulk.rows(c))
    assert len(lines) == len(rows)
    for i in random.Random(7).sample(range(len(lines)), min(12, len(lines))):
        s, r = lines[i], rows[i]
        assert whole(s, 7) and smaller(s, 7) == s and set(s) == set("1234567")
        assert len(s) == int(r["length"]) and hashlib.sha256(s.encode()).hexdigest()[:16] == r["name"]


def test_the_strings_of_nine_symbols():
    got = [s for _, s in bulk.strings(9)]
    assert len(set(got)) == 27 and {len(s) for s in got} == {408_689}
    for s in got[::9]:
        assert whole(s, 9) and smaller(s, 9) == s


@pytest.mark.parametrize("technique, count, length", [
    ("map_elites_plans", 1, 4_034_842), ("two_long_exchanges", 20, 4_034_841),
    ("known_plans_with_a_hook", 3, 4_034_841), ("annealed_plans_with_a_hook", 61, 4_034_841),
    ("every_pair_of_knots", 80, 4_034_841), ("orders_left_alone", 113, 4_034_836)])
def test_the_strings_of_ten_symbols(technique, count, length):
    names = [r["name"] for r in bulk.rows(next(c for c in LISTED if c["technique"] == technique))]
    got = [s for _, s in bulk.strings(10, [technique])]
    assert len(set(got)) == count and {len(s) for s in got} == {length}
    assert [hashlib.sha256(s.encode()).hexdigest()[:16] for s in got] == names
    for s in got[::max(7, count // 3)]:
        assert bulk.is_whole(s, 10) and bulk.canonical(s, 10) == s


def test_the_strings_of_eleven_symbols():
    """Stored as steps.  All of them are read, and the first one is checked for completeness."""
    c = next(c for c in LISTED if c["technique"] == "one_long_chain")
    names, digest, k = [r["name"] for r in bulk.rows(c)], hashlib.sha256(), 0
    for k, (_, s) in enumerate(bulk.strings(11), 1):
        line = s.encode()
        assert len(line) == 43_929_494 and hashlib.sha256(line).hexdigest()[:16] == names[k - 1]
        digest.update(line + b"\n")
        if k == 1:
            assert set(s) == set("123456789AB") and bulk.canonical(s, 11) == s and bulk.is_whole(s, 11)
    assert k == len(names) == 30 and digest.hexdigest() == c["sha256_unpacked"]


def test_steps_written_by_hand():
    """The classic string of four symbols in the Detour format: by the rule alone, and step by step."""
    s = "123412314231243121342132413214321"
    word = s.translate(str.maketrans("1234", "abcd")).encode()
    head, end = b"Detour\x01\x04abcd\x00\x01abcd", b"\x00" + hashlib.sha256(word).digest()
    rule = head + bytes([23]) + end
    lengths = [1, 1, 1, 2, 1, 1, 1, 2, 1, 1, 1, 3, 1, 1, 1, 2, 1, 1, 1, 2, 1, 1, 1]
    steps = head + b"".join(bytes([0, {1: 3, 2: 4, 3: 6}[k]]) for k in lengths) + b"\x00" + end
    assert bulk.undetour(rule) == (s, len(rule)) and bulk.undetour(rule + steps, len(rule)) == (s, len(rule + steps))
    with pytest.raises(AssertionError):
        bulk.undetour(rule[:-1] + bytes([rule[-1] ^ 1]))


def test_every_string_of_one_length():
    """Both parts of the corpus together give as many strings as the readme says."""
    got = list(bulk.of_length(5905))
    assert len(got) == len(set(got)) == 21_999 and {len(s) for s in got} == {5905}
    assert all(bulk.canonical(s, 7) == s for s in got[:200])
    assert [len(s) for s in bulk.of_length(46_174)] == [46_174]


def test_the_reader_and_the_checks_of_the_tool():
    names = {t for t, _ in bulk.strings(7, ["third_hop", "sideways_5905"])}
    assert names == {"third_hop", "sideways_5905"}
    s = next(bulk.strings(7, ["third_hop"]))[1]
    assert bulk.is_whole(s, 7) and not bulk.is_whole(s[:-1], 7) and not bulk.is_loose(s, 7)
    assert not bulk.is_whole(s[:-1] + "8", 7) and not bulk.is_whole("1234568", 7)       # a letter that is no symbol
    turned = s[::-1].translate(str.maketrans("1234567", "3456712"))
    assert bulk.canonical(turned, 7) == s
    # the index says which gathered strings are longer than the order of their permutations needs
    from gather import read_index
    some = [e for e in read_index() if e["file"].startswith("gathered/")][::40]
    loose = [e for e in read_index() if "loose_form_of" in e][::20]
    assert loose and all(bulk.is_loose(e["string"], 7) == ("loose_form_of" in e) for e in some + loose)
