"""data/corpus/index.jsonl and the strings that experiments/gather_corpus gathered."""
import collections
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus"
INDEX = [json.loads(x) for x in open(CORPUS / "index.jsonl")]
GATHERED = [e for e in INDEX if e["file"].startswith("gathered/")]
WORDS = {str(f.relative_to(CORPUS)): f.read_text().split() for f in CORPUS.rglob("strings_*.txt")}


def smaller(s):
    """Canonical form, written again here so that the test does not lean on the package."""
    out = []
    for t in (s, s[::-1]):
        names = {}
        out.append("".join(names.setdefault(ch, str(len(names) + 1)) for ch in t))
    return min(out)


def test_the_index_names_every_string_once():
    places = [(e["file"], e["line"]) for e in INDEX]
    assert len(places) == len(set(places)) == sum(map(len, WORDS.values())) == 6278
    assert all(len(WORDS[f][i - 1]) == e["length"] for (f, i), e in zip(places, INDEX))
    assert len({e["sha"] for e in INDEX}) == len(INDEX)
    assert collections.Counter(e["length"] for e in GATHERED) == {
        5905: 5, 5906: 469, 5907: 1686, 5908: 240, 5909: 385, 5910: 617}


def test_every_gathered_string_is_whole_and_in_canonical_form():
    for e in GATHERED:
        s = WORDS[e["file"]][e["line"] - 1]
        assert set(s) == set("1234567")
        assert len({s[i:i + 7] for i in range(len(s) - 6) if len(set(s[i:i + 7])) == 7}) == 5040
        assert smaller(s) == s and hashlib.sha256(s.encode()).hexdigest()[:16] == e["sha"]


def test_every_string_has_a_technique_and_a_family():
    assert all(e["technique"] and e["how"] and e["found"] and e["family"] for e in INDEX)
    assert all(e["relation"] in ("new", "near relative", "re-reading") and e["source"] for e in GATHERED)
    assert {e["technique"] for e in INDEX if e not in GATHERED} == {"published", "more_trees"}
    published = {x.split()[0] for x in open(ROOT / "data/cross_finish/strings_5905_reached.txt")}
    assert all(e["sha"] in published and "published_as" in e for e in INDEX if e["length"] == 5905)


def test_the_main_paths_give_the_strings():
    pytest.importorskip("ortools")
    import sys
    sys.path.insert(0, str(ROOT / "experiments" / "gather_corpus"))
    from gather import agrees
    from superperm.routes import mirror
    trees = [e for e in INDEX if e["tree"]]
    assert sum(e["tree"] for e in GATHERED) == 2869
    for e in trees[::97]:
        s = WORDS[e["file"]][e["line"] - 1]
        assert agrees(e["main_path"], s) or agrees(mirror(e["main_path"]), s)
        if e["technique"] != "crossed_loops" and "whole_3cycles" not in e:
            assert e["length"] == 5908 - e["value"] / 5


def test_the_readme_table_is_the_index():
    path = ROOT / "experiments" / "gather_corpus" / "readme_table.py"
    spec = importlib.util.spec_from_file_location("readme_table", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.table() in (CORPUS / "README.md").read_text()
