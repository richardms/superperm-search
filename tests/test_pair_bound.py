"""Fixed examples and integer-only checks for issue 246."""
import importlib.util
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'experiments/pair_bound/pair_probe.py'
spec = importlib.util.spec_from_file_location('pair_probe', SOURCE)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class FixedPairs(unittest.TestCase):
    def test_inventory_and_two_integer_witnesses(self):
        cases, _, circles, supports = probe.verify()
        self.assertEqual((len(cases), len(circles), len(supports)), (38, 840, 504))

    def test_parent_is_subtracted_only_on_an_untouched_loop(self):
        # A six-ring loop pays the least of its weights. A loop with one
        # fixed endpoint projects to five indices and pays no further debit.
        q = [2, 3, 4, 5, 6, 7]
        full = [list(range(6))]
        for loops, expected in ((full, 25), ([list(range(5))], 20)):
            r = probe.evaluate(q, 36, [(0, 1)], full, full, [], loops, 0)
            self.assertEqual(r['loop'], expected)

    def test_parent_debit_for_untouched_and_projected_support(self):
        q = list(range(2, 32))
        circles = [list(range(i, i+6)) for i in range(0, 30, 6)]
        for n, debit in ((30, 2), (29, 0)):
            result = probe.evaluate(q, 36, [(0, 0)], circles, circles, [range(n)], [], 1)
            self.assertEqual(result['old'], sum(q[:n]))
            self.assertEqual(result['new'], sum(q[:n]) - debit)

    def test_row_masks_match_all_contiguous_runs(self):
        circles = [list(range(i, i+6)) for i in range(0, 720, 6)]
        for components in (({0, 3},), ({1, 2}, {4, 5}), ({1}, {5}), ({0, 4}, {3})):
            fixed = set.union(*components)
            free, _, rows, _, _ = probe.masks(fixed, circles, [], components)
            # Restrict the comparison to the first circle. Enumerate even
            # short rows, including those crossing the end of the array.
            actual = {frozenset(free[i] for i in row) for row in rows
                      if row and all(free[i] < 6 for i in row)}
            longest = set()
            for start in range(6):
                legal = []
                for length in range(1, 7):
                    run = {(start+j) % 6 for j in range(length)}
                    if all(len(run & c) <= 1 for c in components):
                        legal.append(frozenset(run - fixed))
                if legal[-1]:
                    longest.add(legal[-1])
                for run in legal:
                    self.assertTrue(any(run <= mask for mask in actual))
            self.assertEqual(actual, longest)

    def test_distinct_contracted_components(self):
        circles = [list(range(i, i+6)) for i in range(0,720,6)]
        joined = [frozenset((0, 3))]
        separate = [frozenset((0,)), frozenset((3,))]
        for components, count in ((joined, 119), (separate, 120)):
            _, _, _, _, loops = probe.masks({0,3}, circles, [], components)
            self.assertEqual(len(loops), count)


if __name__ == '__main__':
    unittest.main()
