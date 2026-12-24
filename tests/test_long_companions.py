import re
import shutil
import subprocess

import pytest

from docs.n7_restrictions import long_companions as lc


@pytest.fixture(scope="module")
def binary(tmp_path_factory):
    compiler = shutil.which("c++")
    if compiler is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path_factory.mktemp("bin") / "fixed_companion"
    subprocess.run([compiler, "-O2", "-std=c++17", str(lc.HERE / "fixed_companion.cpp"), "-o", str(exe)], check=True)
    return exe


def test_options_and_profiles():
    result = lc.check_options(verbose=False)
    assert result["long"] + result["short"] + result["left"] == 755
    assert {(66, 3), (67, 2), (83, 10), (82, 14)} <= set(result["emptied"])


def test_no_saved_main_path_carries_seven_supports(monkeypatch):
    mains = lc.read_mains()
    assert set(mains) == {(21, 14)} and len(mains[21, 14]) == 861
    companions = {main[0] for main in mains[21, 14]}
    few = [[main for main in mains[21, 14] if main[0] == c][:4] for c in sorted(companions)]
    most = {c: max(lc.short.end_test(*map(frozenset, (lc.short.classes_of(lc.short.walk(word, start=start)[0]),
                                                      lc.short.classes_of(lc.short.walk(c, closed=True)[0]))), 0)[0]
                   for c, _, _, start, word in some) for some in few for c in {some[0][0]}}
    searches = {(21, 14): [(c, 49, 0, 0, k) for c, k in most.items()]}
    monkeypatch.setattr(lc, "read_searches", lambda: searches)
    monkeypatch.setattr(lc, "read_mains", lambda: {(21, 14): sum(few, [])})
    assert 1 <= lc.check_mains(verbose=False) <= 4


def test_a_lost_main_path_is_noticed(monkeypatch):
    mains = lc.read_mains()
    del mains[21, 14][0]                                  # the others keep the largest count of its companion
    monkeypatch.setattr(lc, "read_mains", lambda: mains)
    with pytest.raises(AssertionError, match="a main path is missing"):
        lc.check_options(verbose=False)


def test_the_notes_state_the_computed_counts():
    """The report and the note say how many options and profiles are left.  Those sentences are written by hand,
    and two tables of runs feed them, so they are held against the count of check_options here."""
    result = lc.check_options(verbose=False)
    emptied = result["emptied"]
    short_alone = {p for p, (options, settled) in lc.short.check_profiles(verbose=False).items() if options == settled}
    assert short_alone <= set(emptied)
    with_long = [p for p in emptied if p not in short_alone]
    readme = (lc.HERE / "README.md").read_text()
    left, profiles = result["left"], 173 - len(emptied)
    assert f"they leave {left} options in {profiles} profiles before the Stage 7 peaks" in readme
    # the peak searches remove four more options with a four on the main, which are three whole profiles
    assert f"**{left - 4} options in {profiles - 3} profiles** remain" in readme
    assert (f"Counting its {result['long']} distinct ordinary-main options once gives **{left - 4} options in {profiles - 3} profiles** "
            "after the peaks") in (lc.HERE / "mixed_current.md").read_text()
    note = (lc.HERE / "long_companions.md").read_text()
    assert (f"The short companions settle {result['short']}. So **{result['left']} of the 755 options are left**. "
            f"{len(emptied)} of the 173 profiles have no option left. {len(with_long)} of them needed a long companion, "
            "alone or together with a short one:\n\n" + ", ".join("$(%d,%d)$" % p for p in with_long) + ".\n") in note


def test_nesting_agrees_with_the_plain_test(binary):
    companions = lc.Companions(binary)
    small = [c for _, c in companions.of(17, 14).values()]
    large = list(companions.of(20, 17).values())[:12]
    hits = 0
    for _, classes in large:
        member = lc.np.zeros(720, dtype=bool)
        member[classes] = True
        target = frozenset(lc.CLASSES[c] for c in classes)
        for source in small:
            plain = bool(lc.short.relabellings_into(frozenset(lc.CLASSES[c] for c in source), target))
            assert companions.sets.one_inside(lc.ordered([source]), member) == plain
            hits += plain
        together = companions.sets.one_inside(lc.ordered(small), member)
        assert together == any(companions.sets.one_inside(lc.ordered([source]), member) for source in small)
    assert 0 < hits < len(small) * len(large)


def test_companions_of_some_sizes(binary):
    lc.check_companions(binary, only={(17, 14), (18, 15), (18, 16), (20, 17), (21, 14), (26, 21), (34, 25)}, verbose=False)


def test_a_missing_search_is_noticed(binary, monkeypatch):
    searches = lc.read_searches()
    searches[17, 14][0] = searches[17, 14][1]             # the number of searches stays the same
    monkeypatch.setattr(lc, "read_searches", lambda: searches)
    with pytest.raises(AssertionError, match="not searched"):
        lc.check_companions(binary, only={(17, 14)}, verbose=False)


def test_one_size_searched_again(binary, tmp_path):
    compiler = shutil.which("cc")
    if compiler is None:
        pytest.skip("no C compiler")
    exe = tmp_path / "short"
    subprocess.run([compiler, "-O2", "-o", str(exe), str(lc.HERE / "short_companions.c")], check=True)
    chain = tmp_path / "chain.txt"
    chain.write_text(" ".join(map(str, (0, *lc.short.CHAIN_HOLES))))
    size, prefixes, mains = lc.read_sizes()[37, 27], 0, 0
    lines = lc.jobs(binary, 37, 27)
    assert len(lines) == size["searches"] == 6
    for line in lines:
        word, targets = line.split()
        out = subprocess.run([str(exe), word, targets, "1", "0", str(chain), "0"], env={"FIXMAIN_HALF": "1"},
                             check=True, capture_output=True, text=True).stdout
        prefixes += int(re.search(r"starts 5040, prefixes (\d+)", out)[1])
        mains += int(re.search(r"complete mains (\d+)", out)[1])
    assert (prefixes, mains) == (size["prefixes"], size["complete_mains"])
