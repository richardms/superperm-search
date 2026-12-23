import shutil
import subprocess

import pytest

from docs.n7_restrictions import published_tables as pt


def test_comparison_with_published_tables():
    pt.compare()


def test_table_is_monotone():
    for row in pt.CHAIN:
        assert row == sorted(row)
    for lower, upper in zip(pt.CHAIN, pt.CHAIN[1:]):
        assert all(a <= b for a, b in zip(lower, upper))


def test_dense_companion_attains_ring_row():
    word, codes = "4666466646664666", ",".join(["321"] * 16)
    assert 6 * 16 - len(pt.closed(word, codes)) == 8
    assert pt.RING[8] == 16


def test_programs(tmp_path):
    compiler = shutil.which("c++")
    if compiler is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path / "fixed_companion"
    subprocess.run([compiler, "-O2", "-std=c++17", str(pt.HERE / "fixed_companion.cpp"), "-o", str(exe)], check=True)
    pt.check_binary(exe)
    for part, parts in (("0", "0"), ("0", "-1"), ("-1", "1"), ("1", "1"), ("5040", "5041")):
        run = subprocess.run([str(exe), str(pt.TABLE), "mains", "30", "20", "67", part, parts],
                             input="", capture_output=True, text=True, timeout=20)
        assert run.returncode and "PART" in run.stderr and not run.stdout


def test_replay_with_capacity(tmp_path):
    compiler = shutil.which("c++")
    if compiler is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path / "replay"
    subprocess.run([compiler, "-O2", "-std=c++17", str(pt.HERE / "replay.cpp"), "-o", str(exe)], check=True)

    def run(*options):
        out = subprocess.run([str(exe), "5904", "2", "21", "23", *options],
                             check=True, capture_output=True, text=True).stdout
        parts = out.splitlines()[-1].split()[1:]
        return dict(zip(parts[::2], map(int, parts[1::2])))

    plain = run()
    capped = run("--capacity", str(pt.TABLE))
    assert capped.pop("prefixes") < plain.pop("prefixes")
    assert capped == plain
