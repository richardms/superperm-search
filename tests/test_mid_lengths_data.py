"""The stored results of issues 147 and 149 (data/mid_lengths, docs/mid_lengths.md): every main path of the record's
make (rows of 6, 4 and 3, joins 321 and [4321]) of value 15 or more with 41 to 52 rows, and how each was decided."""
from __future__ import annotations

import collections
import gzip
import json
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")
pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for sub in ("every_path", "powers", "mid_lengths", "sat_finish"):
    sys.path.insert(0, str(ROOT / "experiments" / sub))

import allpaths  # noqa: E402
from fast_settle import fast_settle  # noqa: E402
from powers import join_codes  # noqa: E402
from superperm.forest import settle  # noqa: E402
from superperm.routes import lay, mirror  # noqa: E402

DATA = ROOT / "data" / "mid_lengths"
JOINS, ROWS = join_codes("321,4321"), [6, 4, 3]


def counts(name):
    return json.loads((DATA / f"counts_value15_to_{name}_rows.json").read_text())


def summary(span="41_to_50"):
    return json.loads((DATA / f"verdicts_value15_{span}_rows.json").read_text())


def lines(name, span="41_to_50"):
    with gzip.open(DATA / f"{name}_value15_{span}_rows.jsonl.gz", "rt") as fh:
        return [json.loads(x) for x in fh]


def table(c):
    return {(m, v): (a, b) for m, v, a, b in c["counts"]}


def allpaths_rows(text):
    return sum(ch.isdigit() for ch in re.sub(r"\[\d+\]", "", text))


def test_the_stored_counts_begin_like_a_fresh_list():
    _, fresh, _ = allpaths.grow(40, 15, JOINS, ROWS, count_only=True)
    fresh = {k: tuple(v) for k, v in fresh.items() if v[0]}
    for name in ("48", "50", "52"):
        assert {k: v for k, v in table(counts(name)).items() if k[0] <= 40} == fresh


def test_the_two_listings_agree_up_to_48_rows():
    a, b = table(counts("48")), table(counts("50"))
    assert {k: v for k, v in a.items()} == {k: v for k, v in b.items() if k[0] <= 48}
    assert counts("48")["gain"] == counts("50")["gain"][:49]


def test_the_third_listing_agrees_with_the_second_up_to_50_rows():
    a, b = table(counts("50")), table(counts("52"))
    assert a == {k: v for k, v in b.items() if k[0] <= 50}
    assert counts("50")["gain"] == counts("52")["gain"][:51]
    assert counts("52")["nparts"] == len(counts("52")["parts"]) == 1024


def test_every_kept_main_path_is_one_of_a_mirror_pair_of_passers():
    s = summary()["by_rows"]
    passing = collections.Counter()
    for (m, v), (_, b) in table(counts("50")).items():
        passing[m] += b
    for r in range(41, 51):
        d = s[str(r)]
        assert 2 * d["kept"] - d["palindromes"] == passing[r]
        assert d["kept"] == sum(d.get(f"value_{v}", 0) for v in (15, 20, 25))
    kept48 = sum(s[str(r)]["kept"] for r in range(41, 49))
    kept50 = sum(s[str(r)]["kept"] for r in (49, 50))
    assert (kept48, kept50) == (counts("48")["kept"], counts("50")["kept"])


def test_every_kept_main_path_has_a_verdict():
    s = summary()
    hard = lines("hard")
    assert len(hard) == sum(b["open_after_1000"] for b in s["bands"].values())
    assert len({d["route"] for d in hard}) == len(hard)
    for r, d in s["by_rows"].items():
        settled = d["dead_1000"] + d.get("dead_100000", 0) + d.get("sat_dead", 0)
        later = d.get("sat_open", 0)
        assert settled + later == d["kept"]
        assert d.get("sat300_dead", 0) + d.get("sat300_open", 0) == later
    c = collections.Counter(d["result"] for d in hard)
    assert "works" not in c
    by = collections.Counter((d["rows"], d["tool"], d["result"]) for d in hard)
    for r, d in s["by_rows"].items():
        r = int(r)
        assert by[(r, "settle", "dead")] == d.get("dead_100000", 0)
        assert by[(r, "sat", "dead")] == d.get("sat_dead", 0)


def test_the_fast_set_up_finishes_every_known_main_path_of_5905():
    known = [json.loads(x) for x in open(ROOT / "data" / "never_hop" / "known_5905_paths.jsonl")]
    known = [d for d in known if "route" in d]
    assert len(known) == 91
    for d in known:
        res, loops, steps = fast_settle(d["route"], 200_000)
        assert res == "works" and steps < 5_000


def test_the_sample_comes_out_again():
    sample = lines("sample")
    assert len(sample) == sum((b["kept"] + 999) // 1000 for b in summary()["bands"].values())
    for d in sample[:: max(1, len(sample) // 120)]:
        text = d["route"]
        assert text <= mirror(text) and (text == mirror(text)) == d["palindrome"]
        assert int(lay(text, 7, 0).score) == d["value"] and allpaths_rows(text) == d["rows"]
        res, _, steps = fast_settle(text, 1000)
        assert (res, steps) == (d["result"], d["steps"])


def test_quick_deaths_are_deaths_for_settle_too():
    quick = [d for d in lines("sample") if d["result"] == "dead" and d["steps"] <= 20]
    for d in quick[:: max(1, len(quick) // 25)]:
        assert settle(d["route"], 7, 0, 100_000)[0] == "dead"


def test_some_hard_cases_come_out_again():
    from satfin import finish
    hard = lines("hard")
    by_settle = sorted((d for d in hard if d["tool"] == "settle"), key=lambda d: d["steps"])
    for d in by_settle[:: max(1, len(by_settle) // 8)][:8]:
        if d["steps"] <= 20_000:
            res, _, steps = fast_settle(d["route"], 100_000)
            assert (res, steps) == ("dead", d["steps"])
    by_sat = sorted((d for d in hard if d["tool"] == "sat"), key=lambda d: d["sat_seconds"])
    for d in by_sat[:3]:
        assert finish(d["route"], "full", 60)["result"] == "dead"


def test_every_kept_main_path_of_51_and_52_rows_is_one_of_a_mirror_pair_of_passers():
    s = summary("51_to_52")["by_rows"]
    assert sorted(s) == ["51", "52"]
    passing = collections.Counter()
    for (m, v), (_, b) in table(counts("52")).items():
        passing[m] += b
    for r in (51, 52):
        d = s[str(r)]
        assert 2 * d["kept"] - d["palindromes"] == passing[r]
        assert d["kept"] == sum(d.get(f"value_{v}", 0) for v in (15, 20, 25))
    assert sum(s[r]["kept"] for r in s) == counts("52")["kept"]


def test_every_kept_main_path_of_51_and_52_rows_is_dead():
    s = summary("51_to_52")
    t, fields = s["totals"], s["part_fields"]
    col = {k: [q[i] for q in s["parts"]] for i, k in enumerate(fields)}
    assert col["part"] == list(range(1024))
    assert sum(col["kept"]) == t["kept"] == counts("52")["kept"]
    assert sum(col["open_after_1000"]) == t["open_after_1000"]
    assert sum(col["open_after_100000"]) == t["open_after_100000"] == sum(col["sat_dead"]) == t["sat"]["dead"]
    assert set(t["sat"]) == {"dead"} and t["sat300_cases"] == 0
    for d in s["by_rows"].values():
        assert d["dead_1000"] + d.get("dead_100000", 0) + d.get("sat_dead", 0) == d["kept"]
    hard = lines("hard", "51_to_52")
    assert len(hard) == t["open_after_1000"] and len({d["route"] for d in hard}) == len(hard)
    assert {d["result"] for d in hard} == {"dead"}
    by = collections.Counter((d["rows"], d["tool"]) for d in hard)
    for r, d in s["by_rows"].items():
        assert by[(int(r), "settle")] == d.get("dead_100000", 0)
        assert by[(int(r), "sat")] == d.get("sat_dead", 0)


def test_the_sample_of_51_and_52_rows_comes_out_again():
    s = summary("51_to_52")
    sample = lines("sample", "51_to_52")
    k = s["part_fields"].index("kept")
    assert len(sample) == sum((q[k] + 999) // 1000 for q in s["parts"])
    for d in sample[:: max(1, len(sample) // 60)]:
        text = d["route"]
        assert text <= mirror(text) and (text == mirror(text)) == d["palindrome"]
        assert int(lay(text, 7, 0).score) == d["value"] and allpaths_rows(text) == d["rows"]
        res, _, steps = fast_settle(text, 1000)
        assert (res, steps) == (d["result"], d["steps"])


def test_some_hard_cases_of_51_and_52_rows_come_out_again():
    from satfin import finish
    hard = lines("hard", "51_to_52")
    by_settle = sorted((d for d in hard if d["tool"] == "settle"), key=lambda d: d["steps"])
    for d in by_settle[:: max(1, len(by_settle) // 8)][:8]:
        if d["steps"] <= 20_000:
            res, _, steps = fast_settle(d["route"], 100_000)
            assert (res, steps) == ("dead", d["steps"])
    by_sat = sorted((d for d in hard if d["tool"] == "sat"), key=lambda d: d["sat_seconds"])
    for d in by_sat[:2] + by_sat[len(by_sat) // 2:len(by_sat) // 2 + 1]:
        assert finish(d["route"], "full", 60)["result"] == "dead"
