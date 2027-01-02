"""data/corpus/index.jsonl and the strings that experiments/gather_corpus gathered."""
import collections
import hashlib
import importlib.util
import json
import sys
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
    assert len(places) == len(set(places)) == sum(map(len, WORDS.values())) == 7682
    assert all(len(WORDS[f][i - 1]) == e["length"] for (f, i), e in zip(places, INDEX))
    assert len({e["sha"] for e in INDEX}) == len(INDEX)
    assert collections.Counter(e["length"] for e in GATHERED) == {
        5905: 5, 5906: 872, 5907: 2116, 5908: 492, 5909: 550, 5910: 771}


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
    assert sum(e["tree"] for e in GATHERED) == 3980
    for e in trees[::97]:
        s = WORDS[e["file"]][e["line"] - 1]
        assert agrees(e["main_path"], s) or agrees(mirror(e["main_path"]), s)
        if e["technique"] != "crossed_loops" and "whole_3cycles" not in e:
            assert e["length"] == 5908 - e["value"] / 5


def test_the_readme_tables_are_the_lists():
    path = ROOT / "experiments" / "gather_corpus" / "readme_table.py"
    spec = importlib.util.spec_from_file_location("readme_table", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for page in module.PAGES:
        assert module.filled(page) == (CORPUS / page).read_text()
    packed = module.packed()                                        # every collection has its line
    for c in packed:
        assert f"| `{c['technique']}` | {c['how']} |" in (CORPUS / "README.md").read_text()


def test_loose_spellings_name_the_shorter_string():
    """A string longer than the order of its permutations needs (read from either end) says so, and is never "new"."""
    from superperm.route import hamiltonian_route, route_to_string

    loose = 0
    for e in GATHERED:
        s, best = WORDS[e["file"]][e["line"] - 1], None
        for t in (s, s[::-1]):
            text = route_to_string(hamiltonian_route(t))
            best = text if best is None or len(text) < len(best) else best
        name = hashlib.sha256(smaller(best).encode()).hexdigest()[:16] if len(best) < len(s) else None
        assert e.get("loose_form_of") == name, e["sha"]
        assert name is None or e["relation"] != "new"
        loose += name is not None
    assert loose == 157


def test_an_experiment_can_leave_out_its_own_gathered_strings():
    """`stored_strings.contents(path, folder)` drops the corpus's lines gathered from that folder, and only those."""
    sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))
    import stored_strings as SS

    folder = ROOT / "data" / "price_walk"
    index = CORPUS / "index.jsonl"
    entries = [json.loads(x) for x in index.read_text().splitlines()]
    own = [e for e in entries if e.get("source", "").startswith("data/price_walk/")]
    assert len(own) == 12  # of the 32 strings there, those of at most 5,910 letters
    rest = [json.loads(x) for x in SS.contents(index, folder).decode().splitlines()]
    assert rest == [e for e in entries if e not in own]
    for name in {e["file"] for e in own}:
        lines = (CORPUS / name).read_text().splitlines()
        gone = {e["line"] for e in own if e["file"] == name}
        assert SS.contents(CORPUS / name, folder).decode().splitlines() == [
            s for i, s in enumerate(lines, 1) if i not in gone]
    assert SS.contents(index) == index.read_bytes()
