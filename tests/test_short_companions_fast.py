"""The two walks of docs/n7_restrictions/short_companions.c must print the same bytes.

Without the forest test (sixth argument 0) the program walks its tree with `recf`; FIXMAIN_PLAIN=1 makes it
use the plain `rec` instead.  Both must visit the same prefixes in the same order, so every line of output is
compared, also the row counts printed when a node cap stops a run.  Needs a C compiler; skipped without one.
"""
import importlib.util
import os
import shutil
import subprocess
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parent.parent / "docs" / "n7_restrictions"
FOUR = "6666[3421]"                    # the four rows of the shortest companion with a join of four
TEN = "6466366463"                     # an ordinary ten-row companion
THIRTEEN = "6646664666466[4231]"       # the 13-row companion of the first run
TWENTY_ONE = "666466646646664666363"   # an ordinary 21-row companion
TWELVE_TARGETS = ",".join(f"{65 + i}:{351 + 5 * i}" for i in range(12))


@pytest.fixture(scope="module")
def short(tmp_path_factory):
    compiler = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not compiler:
        pytest.skip("needs a C compiler")
    folder = tmp_path_factory.mktemp("short_companions")
    exe = folder / "short"
    subprocess.run([compiler, "-O2", "-o", str(exe), str(FOLDER / "short_companions.c")], check=True)
    spec = importlib.util.spec_from_file_location("short_companions", FOLDER / "short_companions.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    table = folder / "chain.txt"
    table.write_text(" ".join(map(str, (0,) + module.CHAIN_HOLES)) + "\n")
    # Not a true bound: every two rows in a row must have a hole.  Unlike the chain row it cuts chains that
    # exist, in short blocks too, so the block bounds on the rows already walked matter in every case with it.
    strict = folder / "strict.txt"
    strict.write_text(" ".join(str(k // 2) for k in range(200)) + "\n")
    # The same with a hole in every single row, so that the newest row is cut by its own block of one.
    stricter = folder / "stricter.txt"
    stricter.write_text(" ".join(str((k + 1) // 2) for k in range(200)) + "\n")

    def run(*args, plain=False, **env):
        full = dict(os.environ, **env)
        full.pop("FIXMAIN_PLAIN", None)
        if plain:
            full["FIXMAIN_PLAIN"] = "1"
        args = [str({"TABLE": table, "STRICT": strict, "STRICTER": stricter}.get(a, a)) for a in args]
        done = subprocess.run([str(exe), *args], capture_output=True, env=full)
        return done.returncode, done.stdout, done.stderr

    return run


CASES = {
    # name: (arguments, environment, expected exit code)
    "no companion, every start mark": (("-", "3:18,4:22,5:27", 1, 0, "-", 0), {}, 0),
    "no companion, chain row, one part in 50": (("-", "12:68,12:67,11:62", 50, 3, "TABLE", 0), {}, 0),
    "a join of four in the companion": ((FOUR, "3:18,4:22,5:27", 20, 3, "TABLE", 0), {}, 0),
    "direction rule, odd and even rows": ((TEN, "7:40,8:45,9:50", 1, 0, "TABLE", 0), {"FIXMAIN_HALF": "1"}, 0),
    "one start mark per orbit": (("6666366663", "9:50,10:55", 40, 3, "TABLE", 0),
                                 {"FIXMAIN_HALF": "1", "FIXMAIN_RELABEL": "1576243"}, 0),
    "long main paths, stopped by the node cap": ((FOUR, "88:474,89:479", 5040, 632, "TABLE", 0, 3_000_000),
                                                 {"FIXMAIN_HALF": "1"}, 2),
    "one start mark by its number": ((FOUR, "88:474,89:479", -1, 632, "TABLE", 0, 1_000_000), {"FIXMAIN_HALF": "1"}, 2),
    "twelve targets": ((TWENTY_ONE, TWELVE_TARGETS, 5040, 20, "TABLE", 0, 3_000_000), {"FIXMAIN_HALF": "1"}, 2),
    "score bounds": ((FOUR, "89:479,90:484,91:489,92:494", 5040, 31, "TABLE", 0, 3_000_000),
                     {"FIXMAIN_HALF": "1", "FIXMAIN_U": "1"}, 2),
    "score bounds that cut": ((THIRTEEN, "83:446,82:441", -1, 120, "-", 0), {"FIXMAIN_HALF": "1", "FIXMAIN_U": "1"}, 0),
    "ceilings only": ((TEN, "85:458,86:463,87:468", 5040, 100, "-", 0), {"FIXMAIN_HALF": "1"}, 0),
    "a table that cuts short blocks": ((TEN, "10:50,11:55", 200, 7, "STRICT", 0), {}, 0),
    "a table that cuts short blocks, direction rule": ((TEN, "10:50,11:55", 200, 9, "STRICT", 0), {"FIXMAIN_HALF": "1"}, 0),
    "a table that cuts single rows": ((TEN, "10:48,11:53", 200, 7, "STRICTER", 0), {}, 0),
    "sampling below a row": ((FOUR, "88:474,89:479", 20, 3, "TABLE", 0, 3_000_000),
                             {"FIXMAIN_HALF": "1", "FIXMAIN_SAMPLE": "16,500"}, 2),
    "start marks logged": (("6666366663", "9:50,10:55", 40, 3, "TABLE", 0), {"FIXMAIN_LOG": "1"}, 0),
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_both_walks_print_the_same(short, name):
    args, env, code = CASES[name]
    fast = short(*args, **env)
    plain = short(*args, plain=True, **env)
    assert fast[0] == plain[0] == code
    assert fast[1] == plain[1] and fast[2] == plain[2]
    assert b"prefixes" in fast[1] or b"NODE CAP" in fast[1]


def test_the_cases_reach_what_they_are_meant_to(short):
    # main paths that share a class with the companion and main paths that do not
    out = short(*CASES["a join of four in the companion"][0])[1]
    assert b" shared=1 " in out and b" shared=0 " in out
    # the direction rule drops main paths
    args, env, _ = CASES["direction rule, odd and even rows"]
    count = lambda text: sum(line.startswith(b"MAIN") for line in text.splitlines())
    assert 0 < count(short(*args, **env)[1]) < count(short(*args)[1])
    # the artificial table leaves main paths
    assert count(short(*CASES["a table that cuts short blocks"][0])[1]) > 1000
    # the orbit rule skips start marks
    args, env, _ = CASES["one start mark per orbit"]
    assert short(*args, **env)[1] != short(*args, FIXMAIN_HALF="1")[1]


def test_prefix_counts_of_the_program_before_the_second_walk(short):
    # counted on 24 December 2026 by the program as it was before `recf` was added
    code, out, _ = short(TEN, "85:458,86:463,87:468", 5040, 4411, "TABLE", 0, FIXMAIN_HALF="1")
    assert code == 0
    assert b"starts 1, prefixes 20870501, deepest row reached 72, complete mains 0" in out
    # The block bounds on the rows already walked cut nothing here that the ban on repeated classes does not
    # cut: the ceilings and the chain row hold for every chain.  The score bounds do not, and beside the
    # 13-row companion they cut 161 prefixes from this start mark (5,367,401 without them on past rows).
    # 5,367,240 is also REFERENCE_PREFIXES of short_companions.py, counted there by a search written in Python.
    args, env, _ = CASES["score bounds that cut"]
    code, out, _ = short(*args, **env)
    assert code == 0
    assert b"starts 1, prefixes 5367240, deepest row reached 83, complete mains 1 (per target: 1 0)" in out


def test_the_forest_test_still_uses_the_plain_walk(short):
    # with the forest test on (sixth argument 7) FIXMAIN_PLAIN changes nothing
    args = (TEN, "85:458", 5040, 4411, "TABLE", 7, 200_000)
    assert short(*args, FIXMAIN_HALF="1") == short(*args, plain=True, FIXMAIN_HALF="1")
