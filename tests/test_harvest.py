"""Tests of the tools of issue 216: `lagrange_sweep.py --known` (classes excluded when met, not forbidden up front)
and `stored_strings.py` (the classes of one length that the data writes out)."""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("pysat")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "experiments" / "region_control"))
sys.path.insert(0, str(ROOT / "experiments" / "region_walk"))

import lagrange_sweep as sweep  # noqa: E402
import region  # noqa: E402
import stored_strings  # noqa: E402

RECORD = ROOT / "data" / "n7_5905_rebuilt_from_teodorescu_kernel.txt"


def lines(path):
    return [json.loads(x) for x in path.read_text().splitlines()]


def test_known_classes_are_blocked_when_met_instead_of_forbidden(tmp_path):
    pub = sweep.RL.published()
    rec = RECORD.read_text().split()[0]
    known_all, known_rec = tmp_path / "pub.txt", tmp_path / "rec.txt"
    known_all.write_text("".join(k + "\n" for k in pub))
    known_rec.write_text(rec + "\n")
    outs = {k: tmp_path / f"{k}.jsonl" for k in ("reach", "all", "rec")}
    head = ["sweep", str(RECORD), "8", "5905", "120"]
    tail = ["--novel", "3", "--worker", "0", "--workers", "240"]
    sweep.main(head + [str(outs["reach"])] + tail)
    sweep.main(head + [str(outs["all"])] + tail + ["--known", str(known_all)])
    sweep.main(head + [str(outs["rec"])] + tail + ["--known", str(known_rec)])
    reach, every, alone = (lines(outs[k]) for k in ("reach", "all", "rec"))
    cycles = sorted(region.neighbours(7))[::240]
    assert [r["cycle"] for r in reach] == [r["cycle"] for r in every] == [r["cycle"] for r in alone] == cycles
    assert every[0]["known"] == sweep.RL.sha("\n".join(sorted(set(pub))))
    assert alone[0]["known"] == sweep.RL.sha(sweep.N.canon(rec))
    canon_rec = sweep.N.canon(rec)
    for a, b, c in zip(reach, every, alone):
        # without --known the lines read as before
        assert "known" not in a
        # the same answer as forbidding the published strings: nothing forbidden, the record met and blocked
        assert a["status"] == b["status"] == "none" and b["found"] == []
        assert b["forbidden"] == b["expressible"] == 0 and b["again"] >= 1
        # with only the record known, other published strings that the region holds come out as found
        assert c["forbidden"] == 0 and c["again"] >= 1
        assert all(sweep.N.canon(s) in set(pub) and sweep.N.canon(s) != canon_rec for s in c["found"])
        if a["expressible"] == 1:  # the region can spell the record alone
            assert c["status"] == "none" and c["found"] == []
    # resuming: the same known classes skip every region; others, or none, stop the tool
    sweep.main(head + [str(outs["all"])] + tail + ["--known", str(known_all)])
    assert len(lines(outs["all"])) == len(cycles)
    for args in (tail + ["--known", str(known_rec)], tail):
        with pytest.raises(AssertionError, match="other settings"):
            sweep.main(head + [str(outs["all"])] + args)
    with pytest.raises(AssertionError, match="other settings"):
        sweep.main(head + [str(outs["reach"])] + tail + ["--known", str(known_all)])
    with pytest.raises(AssertionError, match="--known goes with --novel"):
        sweep.main(head + [str(tmp_path / "x.jsonl"), "--known", str(known_all)])


def test_around_takes_the_known_classes_too(tmp_path):
    pub = sweep.RL.published()
    known = tmp_path / "pub.txt"
    known.write_text("".join(k + "\n" for k in pub))
    out = tmp_path / "around.jsonl"
    sweep.main(["around", "published", "8", "5905", "120", str(out), "--every", "360", "--novel", "2", "--known",
                str(known), "--worker", "0", "--workers", "98"])
    nb = sorted(region.neighbours(7))
    rows = lines(out)
    assert [(r["a"], r["cycle"]) for r in rows] == [(0, nb[0]), (49, nb[0])]
    for r in rows:
        assert r["status"] == "none" and r["forbidden"] == 0 and r["again"] >= 1
        assert r["known"] == sweep.RL.sha("\n".join(sorted(set(pub))))


def test_stored_strings_lists_each_class_written_out_once(tmp_path):
    rec = RECORD.read_text().split()[0]
    other = rec[::-1].translate(str.maketrans("12", "21"))  # read backwards, two symbols swapped: the same class
    data = tmp_path / "data"
    (data / "a").mkdir(parents=True)
    (data / "a" / "x.txt").write_text(f"{rec}\nnot a superpermutation: {'1' * len(rec)}\n")
    with gzip.open(data / "a" / "y.jsonl.gz", "wt") as fh:
        fh.write(json.dumps({"s": other, "t": "1234567" * 3}) + "\n")
    keys = stored_strings.stored(len(rec), root=tmp_path)
    assert keys == [sweep.N.canon(rec)]
    assert stored_strings.stored(len(rec), root=tmp_path, skip=[data / "a" / "x.txt", data / "a" / "y.jsonl.gz"]) == []
    # the repository's own data: the 98 older published classes of 5,905, the family of W-0500,
    # and the two further classes in the packed plan archive
    family = ROOT / "data" / "corpus" / "n7" / "launay_family.txt.lzma"
    archive = ROOT / "data" / "corpus" / "n7" / "plan_archive.txt.lzma"
    everything = set(stored_strings.stored(5905))
    published = set(sweep.RL.published())
    assert published < everything and len(everything) == 98 + 21990 + 2
    assert set(stored_strings.stored(5905, skip=[family, archive])) == published


def test_stored_strings_reads_each_element_of_an_npz_array(tmp_path):
    """Elements of the same length must not run together (review of #218): ['121', '212'] are two strings of 3, both
    superpermutations of 2 symbols and one class; rows of a one-byte array likewise."""
    import numpy as np
    (tmp_path / "data").mkdir()
    np.savez(tmp_path / "data" / "u.npz", words=np.array(["121", "212"]))
    assert stored_strings.stored(3, n=2, root=tmp_path) == ["121"]
    rec = RECORD.read_text().split()[0]
    rows = np.frombuffer((rec + rec[::-1]).encode(), np.uint8).reshape(2, len(rec))
    np.savez(tmp_path / "data" / "b.npz", rows=rows, names=np.array([b"x", b"y"]))
    assert stored_strings.stored(len(rec), root=tmp_path) == [sweep.N.canon(rec)]


@pytest.mark.parametrize("dtype", ["U3", "S3"])
def test_stored_strings_preserves_npz_string_array_elements(tmp_path, dtype):
    """Codex's test (PR #219): two neighbouring elements, relabellings of one class, must not make a string of 6."""
    import numpy as np
    data = tmp_path / "data"
    data.mkdir()
    np.savez(data / "x.npz", words=np.array([["121", "212"]], dtype=dtype))
    assert stored_strings.stored(3, n=2, root=tmp_path) == ["121"]
    assert stored_strings.stored(6, n=2, root=tmp_path) == []


def test_stored_strings_keeps_raw_archive_member(tmp_path):
    """Codex's test (PR #219): a member that is not an array is still read as text."""
    import zipfile
    data = tmp_path / "data"
    data.mkdir()
    with zipfile.ZipFile(data / "raw.npz", "w") as z:
        z.writestr("words.txt", "121 212")
    assert stored_strings.stored(3, n=2, root=tmp_path) == ["121"]
