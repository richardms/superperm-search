"""Every main path of the record's make with no symmetry asked for (experiments/every_path, docs/every_path.md)."""
from __future__ import annotations

import gzip
import itertools
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "every_path"))

pytest.importorskip("numba")

import allpaths  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

PURE = (["321", "4321"], [6, 4, 3])


def plain(mmax, vmin, joins, rows):
    """All main paths of at most mmax rows and value vmin or more, by `lay` alone: {text: value}."""
    out = {}
    for m in range(1, mmax + 1):
        for ds in itertools.product(rows, repeat=m):
            for js in itertools.product(joins, repeat=m - 1):
                value = sum(ds) - 5 * m - sum(5 * (len(j) - 3) for j in js)
                if value < vmin or (720 - sum(ds)) % 5:
                    continue
                text = str(ds[0]) + "".join(("" if j == "321" else f"[{j}]") + str(d) for j, d in zip(js, ds[1:]))
                try:
                    laid = lay(text, 7, 0)
                except Exception:
                    continue
                if laid is not None and len(set(laid.cycles)) == len(laid.cycles) == sum(ds):
                    out[text] = value
    return out


def first_test(text):
    from superperm.forest import settle
    return settle(text, 7, 0, 0)[0] != "dead"


@pytest.mark.parametrize("mmax,vmin,joins,rows", [(6, -5, *PURE), (5, -10, ["321", "312", "4321", "4231"], [6, 5, 3])])
def test_the_list_is_the_plain_enumeration(mmax, vmin, joins, rows):
    found, counts, _ = allpaths.grow(mmax, vmin, joins, rows, keep_all=True)
    want = plain(mmax, vmin, joins, rows)
    assert {t: v for t, v, _, _ in found} == want
    assert sum(a for a, _ in counts.values()) == len(want)
    for text, _, _, good in found[::7]:
        assert good == first_test(text), text


def test_the_parts_make_the_whole():
    whole = {t for t, *_ in allpaths.grow(12, -2, *PURE)[0]}
    parts = [t for p in range(3) for t, *_ in allpaths.grow(12, -2, *PURE, part=p, nparts=3)[0]]
    assert len(parts) == len(set(parts)) and set(parts) == whole


def test_the_bound_is_met_by_a_main_path_and_never_passed():
    gain = allpaths.gains(*PURE, 16, exact_to=16)
    assert gain[:13] == [0, 1, 2, 3, 4, 5, 5, 5, 6, 7, 7, 7, 8]
    for k in (5, 9, 12):
        values = [v for _, v, m, _ in allpaths.grow(k, gain[k] - 1, *PURE, keep_all=True, gain=list(range(k + 1)),
                                                    any_value=True)[0]]
        assert max(values) == gain[k]
    # with the loose bound "one for every row" the list is the same
    a = {t for t, *_ in allpaths.grow(14, 6, *PURE, keep_all=True, any_value=True)[0]}
    b = {t for t, *_ in allpaths.grow(14, 6, *PURE, keep_all=True, any_value=True, gain=list(range(15)))[0]}
    assert a == b and len(a) > 100


def test_every_listed_palindrome_is_in_the_list():
    """The palindromes of issue 102 with at most 36 rows that pass the first test are in the list (but for those
    with a row of 2 in the middle, which this make has not), and the list holds the mirror image of each of its
    main paths."""
    found = {t: v for t, v, _, good in allpaths.grow(36, 15, *PURE)[0] if good}
    assert len(found) == 10584
    with gzip.open(ROOT / "data" / "long_palindromes" / "verdicts_pure.jsonl.gz", "rt") as fh:
        pal = [json.loads(x) for x in fh]
    short = [r["route"] for r in pal if r["rows"] <= 36 and "2" not in r["route"].replace("[4321]", "")]
    assert len(short) == 34 and all(t in found for t in short)
    for text in list(found)[::97]:
        assert mirror(text) in found
    assert sum(1 for t in found if mirror(t) == t) == len(short)


DATA = ROOT / "data" / "every_path"


def stored(name):
    head = json.loads((DATA / f"counts_{name}.json").read_text())
    with gzip.open(DATA / f"verdicts_{name}.jsonl.gz", "rt") as fh:
        return head, [json.loads(x) for x in fh]


def test_stored_list_of_value_20():
    """Every main path of value 20 or more with at most 58 rows: 164,070 pass the first test, all are dead."""
    from superperm.forest import settle
    head, lines = stored("value20_to_58_rows")
    assert (head["mmax"], head["vmin"], head["joins"], head["rows"]) == (58, 20, ["321", "4321"], [6, 4, 3])
    assert (head["listed"], head["first_test"], head["kept"], head["palindromes"]) == (49138234, 328121, 164070, 19)
    assert (head["dead"], head["works"], head["open"]) == (164070, 0, 0)
    assert len(lines) == 164070 and {r["result"] for r in lines} == {"dead"}
    assert min(r["rows"] for r in lines) == 40 and sum(r["value"] == 25 for r in lines) == 1
    at_40 = [r for r in lines if r["rows"] == 40]
    assert len(at_40) == 2 and all(r["value"] == 20 and not r["palindrome"] for r in at_40)
    assert head["gain"][27] == 15 and head["gain"][40] == 20 and head["gain"][54] == 25
    # the short end again, with the lister
    again = {min(t, mirror(t)) for t, _, _, good in allpaths.grow(47, 20, *PURE)[0] if good}
    assert again == {r["route"] for r in lines if r["rows"] <= 47} and len(again) == 485
    # the palindromes among them are the palindromes of value 20 of issue 102
    with gzip.open(ROOT / "data" / "long_palindromes" / "verdicts_pure.jsonl.gz", "rt") as fh:
        pal = {r["route"] for r in map(json.loads, fh) if r["value"] >= 20 and r["rows"] <= 58}
    assert {r["route"] for r in lines if r["palindrome"]} == pal
    for r in lines[::9001]:
        assert mirror(r["route"]) >= r["route"]
        assert settle(r["route"], 7, 0, 100_000)[0] == "dead"


def test_complete_part_numbers(tmp_path):
    from experiments.every_path.collect import collect

    # Zero passes leave no mirror pairs to reveal a missing part.
    kept = tmp_path / "kept.jsonl"
    kept.write_text("")
    files = []
    for i, part in enumerate((0, 1, 0, 2)):
        path = tmp_path / f"counts{i}.json"
        path.write_text(json.dumps(dict(part=part, nparts=2, mmax=8, vmin=5, joins=["321"], rows=[6, 4, 3],
                                        gain=[0, 1, 2, 3, 4, 5, 5, 5, 6], nodes=1, seconds=1, counts=[[8, 5, 1, 0]])))
        files.append(path)
    head, lines = collect([], kept, [files[1], files[0]])
    assert head["listed"] == 2 and not lines
    for other in files[2:]:
        with pytest.raises(ValueError, match="part number"):
            collect([], kept, [files[0], other])
