"""Artificial lists only. Never read artifacts or instantiate scorers."""
from dataclasses import replace
from fractions import Fraction
from itertools import product
from unittest import TestCase

from experiments.diversity_v1.rule import (
    Slot, bottom_four_fifths, exposure, opportunity_floor, required_swaps, swap,
)


def fixture(**updates):
    # Descending indexes ensure earlier rank wins even with a larger catalog index.
    return tuple(replace(Slot(20-i, f"credit {i}", i in (11, 12)),
                         **updates.get(str(i), {})) for i in range(1, 21))


class SyntheticRule(TestCase):
    def test_exhaustive_boundaries(self):
        for native, t10, t11, t12 in product(range(21), (False, True), (False, True), (False, True)):
            before = fixture(**{"10": dict(tail=t10), "11": dict(tail=t11), "12": dict(tail=t12)})
            target = None
            if not t10:
                if native >= 11 and t11:
                    target = 10
                elif native >= 12 and t12:
                    target = 11
            expected = list(before)
            if target is not None:
                expected[9], expected[target] = before[target], before[9]
            after = swap(before, native)
            self.assertEqual(after, tuple(expected))
            self.assertEqual(before[:9], after[:9])
            self.assertEqual(before[native:], after[native:])
            self.assertCountEqual(before, after)
            self.assertEqual(swap(before, native), after)
            self.assertEqual(swap(after, native), after)
            for k in (5, 10, 20):
                gain = exposure(after, k) - exposure(before, k)
                self.assertEqual(gain, Fraction(int(k == 10 and target is not None), 10))

    def test_credit_at_nine_blocks_first_candidate(self):
        a = fixture(**{"11": dict(credit="  CrEDIT  9 ")})
        self.assertEqual(swap(a, 12)[9], a[11])
        self.assertEqual(swap(a, 11), a)

    def test_both_credits_repeated(self):
        a = fixture(**{"11": dict(credit="credit 1"), "12": dict(credit="credit 9")})
        self.assertEqual(swap(a, 20), a)

    def test_unknown_credits(self):
        for credit in (None, "", "   "):
            a = fixture(**{"10": dict(credit=credit)})
            self.assertEqual(swap(a, 20), a)
            b = fixture(**{"11": dict(credit=credit)})
            self.assertEqual(swap(b, 12)[9], b[11])
            self.assertEqual(swap(b, 11), b)
            c = fixture(**{"1": dict(credit=credit)})
            self.assertEqual(swap(c, 20)[9], c[10])

    def test_no_promotion_from_thirteen(self):
        a = fixture(**{"11": dict(tail=False), "12": dict(tail=False), "13": dict(tail=True)})
        self.assertEqual(swap(a, 20), a)

    def test_input_rejection(self):
        for args in (dict(eligible=False), dict(index=-1), dict(index=0), dict(tail=None)):
            with self.assertRaises(ValueError):
                swap(fixture(**{"11": args}), 20)
        for bad in (-1, 21, True, 10.5):
            with self.assertRaises(ValueError):
                swap(fixture(), bad)
        with self.assertRaises(ValueError):
            swap(fixture()[:-1], 19)

    def test_tail_count_ties(self):
        self.assertEqual(bottom_four_fifths((4, 2, 4, 1, 4, 9)), {0, 1, 2, 3})
        self.assertEqual(bottom_four_fifths((1,)*5), {0, 1, 2, 3})
        for bad in ((), (-1,), (True,)):
            with self.assertRaises(ValueError):
                bottom_four_fifths(bad)

    def test_no_pooling(self):
        for r, n in ((27, 29), (29, 27), (28, 28), (0, 0)):
            status = opportunity_floor({"V-R": (138, r), "V-N": (138, n)})
            self.assertEqual(status, {"V-R": r >= 28, "V-N": n >= 28})
        self.assertEqual(opportunity_floor({"V-R": (135, 27), "V-N": (141, 28)}),
                         {"V-R": True, "V-N": False})

    def test_exact_floor(self):
        self.assertEqual(required_swaps(138), 28)
        for n in range(1, 501):
            swaps = required_swaps(n)
            self.assertLess(Fraction(swaps-1, 10*n), Fraction(2, 100))
            self.assertGreaterEqual(Fraction(swaps, 10*n), Fraction(2, 100))

    def test_invalid_support(self):
        for n in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                required_swaps(n)
        for counts in ({"V-R": (138, 28)}, {"V-R": (3, 4), "V-N": (10, 2)}):
            with self.assertRaises(ValueError):
                opportunity_floor(counts)
