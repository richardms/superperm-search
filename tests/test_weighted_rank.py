import unittest
from collections import Counter
from itertools import product

from docs.n7_restrictions import weighted_rank as wr


class WeightedRankTests(unittest.TestCase):
    def test_certificates(self):
        results = wr.check_certificates()
        self.assertEqual(Counter(results.values()), {18: 21, 20: 12, 21: 3, 22: 2, 23: 1})
        companion, _ = wr.walk(wr.START, "6666466662", closed=True)
        supports = [s for s in wr.supports(5).values() if len(s & companion) <= 1]
        saved, extra = set(), set()
        short, further = {}, Counter()
        for (start, word), bound in results.items():
            main, rows = wr.walk(start, word)
            eligible = sum(len(s & main) <= 1 for s in supports)
            if eligible < 7:
                extra.add(frozenset(main))
                further[rows, start, eligible, bound] += 1
            else:
                saved.add(frozenset(main))
                if rows == 73 and start in {"1273546", "1276453", "1764523"}:
                    short[start] = bound
        self.assertEqual((len(saved), len(extra), len(saved | extra)), (16, 3, 19))
        self.assertEqual(further, {(73, "1276453", 6, 18): 5, (75, "1276453", 6, 20): 5,
                                   (75, "1634527", 5, 22): 1})
        self.assertEqual(short, {"1273546": 18, "1276453": 20, "1764523": 18})

    def test_meeting_two_components(self):
        pieces = [{1, 2, 3}]
        self.assertEqual(wr.adjusted_max(pieces, [{1}, {2}], {3: 1}, 3), 1)
        self.assertEqual(wr.adjusted_max(pieces, [{1, 2}], {3: 1}, 3), -2)

    def test_small_choices(self):
        # Six class vertices, four pieces and nine incidences, as required for a tree.
        fixed = [{0, 1}, {2, 3}]
        full = [{0, 1, 2}, {1, 2, 4}]
        loops = [{0, 1}, {0, 4}]
        ranks = []
        for f, loop in product(full, loops):
            # Count components directly, including isolated classes.
            components = [{i} for i in range(6)]
            for piece in fixed + [f, loop]:
                touched = [c for c in components if c & piece]
                components = [c for c in components if not c & piece] + [set.union(*touched)]
            ranks.append(9 - 10 + len(components))
        self.assertEqual(min(ranks), 1)
        for L, y4, y5 in product(range(4), repeat=3):
            bound = wr.rank_bound(full, loops, fixed, {4: y4, 5: y5}, 3, L, 1, 1)
            self.assertLessEqual(bound, min(ranks))
        self.assertEqual(wr.rank_bound(full, loops, fixed, {5: 3}, 3, 1, 1, 1), 1)
