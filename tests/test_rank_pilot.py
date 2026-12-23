import unittest
from itertools import combinations, product

from docs.n7_restrictions import rank_pilot as pilot
from docs.n7_restrictions import weighted_rank as wr


class RankPilotTests(unittest.TestCase):
    def test_no_supports(self):
        self.assertEqual(pilot.loop_control(wr.supports(6)), (-66, 14))

    def test_fixed_paths(self):
        results = pilot.pilot()
        self.assertEqual(len(results), 19)
        self.assertEqual(pilot.comparisons(results), {"agree": 95, "reverse": 23, "tie": 53})
        self.assertEqual(pilot.comparisons(results, True), {"agree": 14, "reverse": 6, "tie": 16})

    def test_bad_certificate(self):
        with self.assertRaises(AssertionError):
            wr.rank_bound([], [{0, 1}], [{0}], {0: 1}, 1, 0, 0, 1)
        with self.assertRaises(AssertionError):
            wr.rank_bound([], [{0, 1}], [{0}], {1: 0.5}, 1, 0, 0, 1)

    def test_partial_main(self):
        # Six classes. A two-mark main and two size-three loops use eight
        # incidences, the tree budget. Vary the last mark and both loops.
        loops = [{0, 1, 2}, {0, 3, 4}, {1, 2, 3}, {1, 3, 4}]
        prefix = [{0}]
        ranks = [pilot.incidence_rank([{0, last}, a, b])
                 for last in range(1, 6) for a, b in combinations(loops, 2)]
        self.assertEqual(min(ranks), 0)
        for digits in product(range(3), repeat=5):
            weights = dict(zip(range(1, 6), digits))
            for L in range(3):
                bound = wr.rank_bound([], loops, prefix, weights, 2, L, 0, 2, remaining=1)
                self.assertLessEqual(bound, min(ranks))
        # Only the missing mark can reach 5. Omitting its allowance would
        # wrongly exclude the completion with last=5 and the first two loops.
        self.assertEqual(wr.rank_bound([], loops, prefix, {5: 1}, 1, 0, 0, 2, remaining=1), 0)
        self.assertEqual(wr.rank_bound([], loops, prefix, {5: 1}, 1, 0, 0, 2), 1)
