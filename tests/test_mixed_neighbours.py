import pytest

pytest.importorskip("numba")

import json  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "mixed_finish"))

import neighbours  # noqa: E402
from superperm.routes import lay, mirror, parse  # noqa: E402

PALINDROME = "666646664664666466466646666"          # value 15, 27 rows, its own mirror image


def test_the_palindrome_short_cut_loses_nothing():
    assert mirror(PALINDROME) == PALINDROME
    halved = neighbours.around([PALINDROME], 14, 4, 5)
    full = neighbours.around([PALINDROME], 14, 4, 5, halve=False)
    assert halved[0] == full[0] and halved[1] == full[1]
    assert halved[2] < full[2]                       # fewer steps


def test_neighbours_are_main_paths_of_the_stated_value_and_differ_in_one_stretch():
    kept, hist, _ = neighbours.around([PALINDROME], 15, 3, 4, everything=True)
    assert kept and sum(a for a, _ in hist.values()) == len(kept)
    given = parse(PALINDROME)
    for text, (value, nrows, source, at, good) in kept.items():
        k = lay(text, 7, 0)
        assert k is not None and int(k.score) == value >= 15 and nrows == len(parse(text))
        rows = parse(source)
        assert rows[:at - 1] == given[:at - 1] or rows[:at - 1] == parse(mirror(PALINDROME))[:at - 1]
        assert text != PALINDROME and text <= mirror(text)


def test_written_lines_list_every_count_of_3_cycles(tmp_path):
    paths = tmp_path / "p.jsonl"
    paths.write_text(json.dumps(dict(route=PALINDROME)) + "\n")
    out = tmp_path / "n.jsonl"
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "experiments" / "mixed_finish" / "neighbours.py"), str(paths), str(out),
                    "15", "3", "4"], check=True, capture_output=True)
    lines = [json.loads(x) for x in open(out)]
    counts = json.load(open(str(out) + ".counts.json"))
    assert sum(c[3] for c in counts["counts"]) == len({d["route"] for d in lines})
    for d in lines:
        assert d["first_test"] and (d["value"] - d["count"]) % 5 == 0 and d["value"] - d["count"] >= 15


def test_record_replacements_match_restricted_subset(tmp_path):
    import subprocess

    paths = tmp_path / "p.jsonl"
    paths.write_text(json.dumps(dict(route=PALINDROME)) + "\n")

    def run(name, *options):
        out = tmp_path / name
        subprocess.run([sys.executable, neighbours.__file__, str(paths), str(out), "15", "8", "9", "0", "32",
                        *options], check=True, capture_output=True)
        counts = json.loads(Path(str(out) + ".counts.json").read_text())
        lines = [json.loads(line) for line in out.read_text().splitlines()]
        keys = {(d["route"], d["count"]) for d in lines}
        assert len(keys) == len(lines) == counts["lines"]
        return keys, counts

    wide, default = run("wide.jsonl")
    tight, record = run("record.jsonl", "--record")
    assert default["rows"] == [6, 5, 4, 3] and default["joins"] == ["321", "213", "132", "312", "231", "4321"]
    assert record["rows"] == [6, 4, 3] and record["joins"] == ["321", "4321"]
    # This seed already uses only the restricted rows and joins, so the whole output can be filtered.
    assert tight and tight < wide
    assert tight == {(t, b) for t, b in wide
                     if all(n in (6, 4, 3) and j in ("", "321", "4321") for n, j in parse(t))}
