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

    def test_distinct_contracted_components(self):
        circles = [list(range(i, i+6)) for i in range(0,720,6)]
        joined = [frozenset((0, 3))]
        separate = [frozenset((0,)), frozenset((3,))]
        for components, count in ((joined, 119), (separate, 120)):
            _, _, _, _, loops = probe.masks({0,3}, circles, [], components)
            self.assertEqual(len(loops), count)


if __name__ == '__main__':
    unittest.main()
