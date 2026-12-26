"""Issue 77: the structure of a string and the census of the stored strings by structure."""
import collections
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("ortools")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "structure_census"))
sys.path.insert(0, str(ROOT / "experiments" / "cross_finish"))

from cross import loops_of  # noqa: E402
from structure import classes, shared, steps2, walked  # noqa: E402
from superperm.corpus import relabel_from_start  # noqa: E402

DATA = ROOT / "data" / "structure_census"


def egan():
    return [x.split()[0] for x in open(ROOT / "data" / "known" / "egan_7_5906_all83.txt") if x.strip()]


def test_steps_of_a_string_of_egan():
    w = relabel_from_start(egan()[0])
    c = steps2(w)
    assert sorted(np.flatnonzero(c == 6).tolist()) == loops_of(w)        # loops take all six steps
    profile = collections.Counter(c.tolist())
    # the first string of the file is on the 20 rows 56664666466466646665: 122 loops, 14 rows of 6, 2 of 5, 4 of 4
    assert (profile[6], profile[5], profile[4], profile[3]) == (122, 14, 2, 4)
    assert int(c.sum()) == 122 * 6 + 14 * 5 + 2 * 4 + 4 * 3
    assert int(walked(w).sum()) == 138


def test_renaming_and_direction_do_not_matter():
    ws = egan()[:3]
    renamed = ws[0].translate(str.maketrans("1234567", "3715246"))
    X = np.array([walked(w) for w in (ws[0], ws[0][::-1], renamed, ws[1], ws[2])])
    S = shared(X)
    assert S[0, 0] == S[0, 1] == S[0, 2] == S[1, 2] == X[0].sum()
    assert (S == S.T).all() and S[0, 3] < X[0].sum()


def test_re_readings_against_earlier_sources():
    """A loop read as a row of five preserves membership, but a final 366 can change it."""
    with gzip.open(ROOT / "data/carry_finish/strings_carry.jsonl.gz", "rt") as f:
        rows = [json.loads(x) for x in f]
    with np.load(DATA / "walked.npz") as d:
        earlier = d["source"] != "issue 75 re-readings"
        Y = np.unpackbits(d["walked"][earlier], axis=1).astype(bool)
    X = np.array([walked(r["string"]) for r in rows])
    distances = np.maximum.outer(X.sum(1), Y.sum(1)) - shared(X, Y)
    assert collections.Counter((r["length"], int(v)) for r, v in zip(rows, distances.min(1))) == {
        (5906, 0): 4, (5907, 0): 19, (5907, 1): 5,
    }


def test_classes():
    S = np.array([[10, 10, 6, 1], [10, 10, 6, 1], [6, 6, 10, 2], [1, 1, 2, 10]])
    size = np.array([10, 10, 10, 10])
    assert classes(S, size, apart=0).tolist() == [0, 0, 1, 2]
    assert classes(S, size, apart=4).tolist() == [0, 0, 0, 1]
    assert classes(S, size, part=0.1).tolist() == [0, 0, 0, 0]


def test_the_census():
    rows = [json.loads(x) for x in gzip.open(DATA / "strings.jsonl.gz", "rt")]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["length"]].append(r)
    assert {k: len(v) for k, v in by.items()} == {5905: 98, 5906: 522, 5907: 1645}
    # the 98 published strings of 5,905: eight structures, one family, never more than 18 walked 2-cycles apart
    same = collections.Counter(r["same"] for r in by[5905])
    assert sorted(same.values()) == [4, 4, 10, 10, 10, 10, 25, 25]
    assert len({r["share90"] for r in by[5905]}) == 1 and all(r["nearest"] == 0 for r in by[5905])
    assert {r["walked"] for r in by[5905]} == {122, 124, 126}
    # 5,906: the record's structure with small damage, and Egan's family far from it
    fam = collections.Counter(r["share50"] for r in by[5906])
    assert sorted(fam.values(), reverse=True)[:2] == [256, 254]
    near = {r["source"]: min(x["nearest_5905"] for x in by[5906] if x["source"] == r["source"]) for r in by[5906]}
    assert near["issue 50 record-type"] <= 1 and near["Egan 5,906"] >= 75
    d = np.load(DATA / "walked.npz")
    assert d["walked"].shape == (len(rows), 105) and list(d["sha"]) == [r["sha"] for r in rows]
    # Distinguish identical walked sets from near matches in the harvest.
    for length, expected in [(5906, {0: 43, 1: 73, 87: 3}), (5907, {0: 15, 1: 29, 2: 2, 65: 3, 87: 25})]:
        distances = [r["nearest_5905"] for r in by[length] if r["source"] == "issue 49 annealer harvest"]
        assert collections.Counter(distances) == expected


def test_strings_of_a_harvest_file(tmp_path):
    from nearest import nearest
    from structure import strings_in

    a, b = egan()[:2]
    harvest, empty = tmp_path / "harvest.txt", tmp_path / "empty.txt"
    harvest.write_text(f"{len(a)} 23 {a}\n\n{b} with a note\n5906 17\n")        # length, distance, string
    empty.write_text("5906 17\n")
    assert strings_in([harvest, empty]) == [a, b]
    with pytest.raises(SystemExit, match="no string"):
        strings_in([empty])
    for r in nearest([a, b]):                                                    # both are in the census
        assert r["length"] == r["nearest_length"] == 5906 and r["apart"] == 0


def test_six_symbols():
    import json

    import six_symbols as six
    s = json.load(open(ROOT / "data" / "structure_census" / "six_symbols.json"))
    assert s["strings"] == 45116 and s["structures"] == 6191 and s["own_mirror_image"] == 4
    assert s["different_up_to_renaming_and_direction"] == 22560
    assert s["pairs_apart_median"] == 13 and s["pairs_apart_largest"] == 19
    assert s["groups"]["share 75%"]["classes"] == 1 and s["groups"]["at most 2 apart"]["classes"] == 5278
    z = np.load(ROOT / "data" / "structure_census" / "six_symbols.npz")
    assert len(z["structure"]) == 45116 and int(z["structure"].max()) == 6190 and int(z["strings"].sum()) == 45116
    # the stored distance to the nearest other structure, for a few structures, from the stored walked sets
    R = np.unpackbits(z["walked"], axis=1)[:, :144].astype(bool)
    M = six.loop_maps(6)
    pick = np.array([0, 1, 2, 1000, 3000, 6190])
    S = six.shared(R[pick], M, R).astype(np.int32)
    size = R.sum(1)
    D = np.maximum(size[pick][:, None], size[None, :]) - S
    D[np.arange(len(pick)), pick] = 99
    assert (D.min(1) == z["nearest"][pick]).all()
    # a structure does not change when the string is renamed and read backwards
    assert (six.structures(np.vstack([R[5], R[5][M[777]]]), M) == 0).all()
