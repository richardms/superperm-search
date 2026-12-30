"""glue_seeded.py (issue 305, part 2): glue in parts as glue_parts.py does, leaving out the profiles of an earlier
run."""
import functools
import json
import lzma
import sys
from pathlib import Path

import pytest

pytest.importorskip("numba")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "glue"))

import glue_parts as GP  # noqa: E402
import glue_seeded as GS  # noqa: E402

# Put between_ends last again (glue_parts puts it first): it has a walk.py of its own, and
# tests/test_symbol_reinsert.py imports experiments/symbol_reinsert/walk.py by name.
BETWEEN = str(ROOT / "experiments" / "between_ends")
while BETWEEN in sys.path:
    sys.path.remove(BETWEEN)
sys.path.append(BETWEEN)

WORDS = [json.loads(x)["route"] for x in lzma.open(ROOT / "data" / "record_glue" / "words.jsonl.xz", "rt")]
A, B, SIZE = WORDS[:6], WORDS[:40], 2


@functools.lru_cache(maxsize=None)
def plain():
    """The parts as glue_parts glues them, no profile left out."""
    known, parts = set(), []
    for P in range((len(A) + SIZE - 1) // SIZE):
        parts.append(GP.glue_part(A, B, P, SIZE, 10, 10, 8, known))
    return parts


def read(outdir):
    out = []
    for p in GP.part_files(str(outdir)):
        rows = [json.loads(x) for x in open(p)]
        out.append((rows[:-1], rows[-1]))
    return out


def same(s, t):
    return {k: v for k, v in s.items() if k != "seconds"} == {k: v for k, v in t.items() if k != "seconds"}


def test_a_seed_leaves_out_its_profiles_and_nothing_else(tmp_path):
    ref = plain()
    assert all(rows for rows, _ in ref[:2])
    # the seed: the main paths of the first part, and every other one of the second
    seed = [r["route"] for r in ref[0][0]] + [r["route"] for r in ref[1][0][::2]]
    left_out = {GP.profile(r) for r in seed}
    GS.run(A, B, seed, 10, 10, 8, SIZE, str(tmp_path))
    got = read(tmp_path)
    assert len(got) == len(ref)
    orders = {k[:2] for k in left_out}
    for (rows, summ), (ref_rows, ref_summ) in zip(got, ref):
        # the same gluings and routes are counted: a seed leaves main paths out, not gluings
        assert (summ["glued"], summ["routes"], summ["words"]) == (ref_summ["glued"], ref_summ["routes"],
                                                                  ref_summ["words"])
        assert rows == [r for r in ref_rows if GP.profile(r["route"]) not in left_out]
        assert summ["new_paths"] == len(rows)
        new = {GP.profile(r["route"])[:2] for r in rows} - orders
        assert summ["new_orders"] == len(new)
        orders |= new
    assert not got[0][0]
    kept = {GP.profile(r["route"]) for rows, _ in got for r in rows}
    assert kept == {GP.profile(r["route"]) for rows, _ in ref for r in rows} - left_out


def test_a_stopped_run_goes_on_to_the_same_parts(tmp_path):
    seed = [r["route"] for r in plain()[0][0][:5]]
    whole = tmp_path / "whole"
    GS.run(A, B, seed, 10, 10, 8, SIZE, str(whole))
    part = tmp_path / "part"
    GS.run(A[:SIZE * 2], B, seed, 10, 10, 8, SIZE, str(part))     # stopped after two parts
    (part / "part_2.jsonl.tmp").write_text("{\"route\": \"cut off")   # a part being written when it stopped
    GS.run(A, B, seed, 10, 10, 8, SIZE, str(part))
    a, b = read(whole), read(part)
    assert len(a) == len(b) == 3
    assert all(ra == rb and same(sa, sb) for (ra, sa), (rb, sb) in zip(a, b))


def test_the_command_line(tmp_path, monkeypatch):
    for name, words in (("a.txt", A[:2]), ("b.txt", B), ("seed.txt", [])):
        (tmp_path / name).write_text("".join(w + " some words after it\n" for w in words))
    monkeypatch.setattr(sys, "argv", ["glue_seeded.py", *(str(tmp_path / n) for n in ("a.txt", "b.txt", "seed.txt")),
                                      "10", "10", "8", "2", str(tmp_path / "out")])
    GS.main()
    (rows, summ), = read(tmp_path / "out")
    ref_rows, ref_summ = plain()[0]
    assert rows == ref_rows and same(summ, ref_summ)
