import unittest

from docs.n7_restrictions import loop_partition as lp


class LoopPartitionTests(unittest.TestCase):
    def test_live_tree_survives(self):
        loops = lp.wr.supports(6)
        main, *tree = lp.pilot.known_tree(loops)
        outside = set.union(*tree) - main
        problem, forced = lp.reduce_problem(outside, dict(enumerate(tree)))
        self.assertTrue(lp.has_partition(*problem))
        self.assertEqual(len(problem[0]) + 5 * len(forced), len(outside))

    def test_disconnected_partition_is_not_a_tree(self):
        # A and B can each take the other shared class as parent.
        main = {0}
        loops = {"A": {1, 2, 3, 4, 5, 6}, "B": {1, 2, 7, 8, 9, 10}}
        problem, _ = lp.reduce_problem(set(range(1, 11)), loops)
        self.assertTrue(lp.has_partition(*problem))
        self.assertEqual(lp.pilot.incidence_rank([main, *loops.values()]), 1)

    def test_forced_parent_and_empty_column(self):
        # Even though every class has a supplier, both anchored loops need child 1.
        loops = {"A": {0, 1, 2, 3, 4, 5}, "B": {0, 1, 6, 7, 8, 9},
                 "C": {0, 1, 2, 3, 4, 10}}
        problem, _ = lp.reduce_problem(set(range(1, 11)), loops)
        self.assertFalse(lp.has_partition(*problem))

    def test_exact_cover_branches(self):
        outside = set(range(6))
        triangles = [{0, 1}, {0, 2}, {1, 2}, {3, 4}, {3, 5}, {4, 5}]
        self.assertFalse(lp.has_partition(outside, triangles))
        self.assertTrue(lp.has_partition(outside, triangles + [{1, 5}]))
