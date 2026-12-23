"""Regression cases for the independent symmetry checks and the CP depth bound."""
import importlib.util
import unittest

from experiments.sym_chains import optima_symmetry, verify_sym


class SymmetryValidation(unittest.TestCase):
    def test_order_of_relabelling(self):
        self.assertEqual(optima_symmetry.orders("121121", 2), [])
        self.assertEqual(optima_symmetry.orders("121", 2), [2])

    def test_cyclic_letters(self):
        # Same permutation order, but the first cost is odd and the second has uneven spacing.
        for word in ("1231221321", "12312121321"):
            with self.subTest(word=word):
                self.assertIsNone(verify_sym.symmetry(word, 2, 3))
        self.assertIsNotNone(verify_sym.symmetry("121", 2, 2))

    @unittest.skipUnless(importlib.util.find_spec("ortools"), "requires OR-Tools")
    def test_shallow_model_cannot_prove_infeasibility(self):
        from experiments.sym_chains.cp_route import cp_settle

        with self.assertRaisesRegex(ValueError, "at least 4"):
            cp_settle("444", 5, max_depth=1)
        self.assertEqual(cp_settle("444", 5, workers=1)[0], "works")
