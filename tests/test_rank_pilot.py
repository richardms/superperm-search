import unittest
from itertools import combinations, product

from docs.n7_restrictions import rank_pilot as pilot
from docs.n7_restrictions import weighted_rank as wr


class RankPilotTests(unittest.TestCase):
    def test_no_supports(self):
        self.assertEqual(pilot.loop_control(wr.supports(6)), (-66, 14))

    def test_fixed_loops_need_one_main_class_per_component(self):
        """Issue #51. Fix all loops of the known 5,905 tree before choosing the main.

        Deleting the main vertex from the incidence tree leaves each of its
        neighbours in a separate component. Conversely, joining the main once
        to each component reconnects the forest without a cycle. Include isolated
        classes as singleton components. This checks incidence only, not the
        existence of a legal path through the chosen classes.
        """
        loops = wr.supports(6)
        main, *fixed = pilot.known_tree(loops)
        components = [{c} for c in set.union(*loops.values())]
        for loop in fixed:
            touched = [part for part in components if part & loop]
            self.assertEqual(len(touched), len(loop))  # no cycle
            components = [part for part in components if not part & loop]
            components.append(set.union(*touched))

        uncovered = [part for part in components if len(part) == 1]
        self.assertEqual((len(fixed), len(uncovered), len(components)), (66, 380, 390))
        self.assertEqual(len(main), 720 - 5 * len(fixed))
        for part in components:
            self.assertEqual(len(main & part), 1)

    def test_live_cover_and_nonuniform_bound(self):
        loops = wr.supports(6)
        main, *tree = pilot.known_tree(loops)
        outside = set.union(*loops.values()) - main
        eligible = [loops[k] for k in sorted(loops) if len(main & loops[k]) <= 1]

        # One unit per target. Each eligible loop can pay for at most one.
        targets = set("""
            1234657 1237645 1245673 1247536 1247635 1263475 1265734 1267435 1274653 1324675
            1326457 1327654 1342675 1345762 1347562 1354276 1362745 1372456 1425376 1425763
            1435627 1435672 1452367 1456327 1457362 1462357 1465372 1467523 1476253 1532764
            1534762 1536427 1536724 1537426 1543267 1546732 1547236 1564372 1573246 1576342
            1624375 1624537 1642735 1645723 1647532 1653247 1672345 1674253 1724365 1726453
            1726543 1745263 1745326 1754263 1754362 1756324 1762354 1763245
        """.split())
        self.assertTrue(targets <= outside)
        self.assertEqual(len(targets), 58)
        self.assertEqual(max(len(s & targets) for s in eligible), 1)

        # Matching cover, with no requirement that the loops form a tree.
        missing = outside.copy()
        cover = []
        while missing:
            loop = max(eligible, key=lambda s: len(s & missing))
            self.assertTrue(loop & missing)
            missing -= loop
            cover.append(loop)
        self.assertEqual(len(cover), len(targets))
        self.assertEqual(pilot.incidence_rank([main] + cover), 6)

        # With b=1 and B=66 the numerator is -8. Exercise both sides
        # of the rounding boundary without clipping the raw result.
        weights = dict.fromkeys(targets, 1)
        for penalty, expected in [(3, -2), (7, -1), (8, 0)]:
            self.assertEqual(wr.adjusted_max(loops.values(), [main], weights, penalty), 1)
            self.assertEqual(wr.rank_bound([], loops.values(), [main], weights,
                                           1, penalty, 0, len(tree)), expected)

    def test_positive_loop_bound(self):
        # A two-mark main and three size-six loops meet the tree budget for
        # 17 classes. Each target has an eligible supplier, but no eligible
        # loop covers two. The ineligible loop covers all four at cost one.
        main = {0, 1}
        loops = [{0, 2, 6, 7, 8, 9}, {0, 3, 10, 11, 12, 13},
                 {1, 4, 13, 14, 15, 16}, {1, 5, 6, 10, 14, 15}, {0, 1, 2, 3, 4, 5}]
        weights = dict.fromkeys([2, 3, 4, 5], 1)
        self.assertEqual(wr.rank_bound([], loops, [main], weights, 1, 2, 0, 3), 0)
        self.assertEqual(wr.rank_bound([], loops, [main], weights, 1, 3, 0, 3), 1)
        ranks = [pilot.incidence_rank([main, *choice]) for choice in combinations(loops, 3)]
        self.assertEqual(min(ranks), 1)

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
