from collections import Counter
from pathlib import Path

from superperm.structure import structure, two_cycle_members

DATA = Path(__file__).resolve().parent.parent / "data"

# kernel -> number of strings, as named in the source files of the 83 known 5,906 strings
EXPECTED_KERNELS = {
    "56664666466466646665": 2, "66466466466644666466466466": 2, "666366466646646664663666": 1,
    "6664664666446664664666": 9, "666466646646664666": 52, "666646646636636646646666": 8,
    "666646664466646666": 9,
}


def test_two_cycle_members():
    members = two_cycle_members((6, (0, 1, 2, 3, 4, 5)))
    assert len(set(members)) == 6


def test_known_5906_strings_decode_to_their_kernels():
    seen = Counter()
    for s in (DATA / "known" / "egan_7_5906_all83.txt").read_text().split():
        st = structure(s)
        seen[st.kernel_string()] += 1
        assert st.problems == () and st.is_tree
        assert st.score == 10 and st.predicted_excess == st.excess == 141
        assert len(st.kernel_one_cycles) + 5 * len(st.tree_two_cycles) == 720
        assert st.heavy_jumps == {3: len(st.kernel_digits) - 1}
    assert seen == EXPECTED_KERNELS


def test_formula_on_earlier_records():
    egan_5908 = structure((DATA / "known" / "5908-egan.txt").read_text().split()[0])
    assert (egan_5908.kernel_string(), egan_5908.score, egan_5908.excess) == ("5", 0, 143)
    assert egan_5908.predicted_excess == 143 and len(egan_5908.tree_two_cycles) == 143 and egan_5908.is_tree
    s5907 = structure((DATA / "known" / "5907-jupiter.txt").read_text().split()[0])
    assert s5907.kernel_string() == "6" * 20 and s5907.heavy_jumps == {3: 16, 4: 3}
    assert s5907.score == 5 and s5907.predicted_excess == s5907.excess == 142 and s5907.is_tree
