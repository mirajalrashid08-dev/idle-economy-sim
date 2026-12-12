import math
import unittest

from idlesim import CostCurve, ExponentialCost, LinearCost, PolynomialCost

CURVES = [
    LinearCost(base=10),
    LinearCost(base=10, step=2.5),
    ExponentialCost(base=15, growth=1.15),
    ExponentialCost(base=4, growth=2),
    PolynomialCost(base=5, exponent=2),
    PolynomialCost(base=3, exponent=0),
]


def brute_total(curve: CostCurve, owned: int, count: int) -> float:
    return math.fsum(curve.cost(owned + i) for i in range(count))


class CostTests(unittest.TestCase):
    def test_linear_cost(self):
        curve = LinearCost(base=10, step=2)
        self.assertEqual(curve.cost(0), 10)
        self.assertEqual(curve.cost(5), 20)

    def test_exponential_cost(self):
        curve = ExponentialCost(base=4, growth=2)
        self.assertEqual(curve.cost(0), 4)
        self.assertEqual(curve.cost(3), 32)

    def test_polynomial_cost(self):
        curve = PolynomialCost(base=5, exponent=2)
        self.assertEqual(curve.cost(0), 5)
        self.assertEqual(curve.cost(2), 45)

    def test_cost_never_goes_down(self):
        for curve in CURVES:
            with self.subTest(curve=curve):
                prices = [curve.cost(n) for n in range(50)]
                self.assertEqual(prices, sorted(prices))


class TotalCostTests(unittest.TestCase):
    def test_buying_nothing_is_free(self):
        for curve in CURVES:
            with self.subTest(curve=curve):
                self.assertEqual(curve.total_cost(7, 0), 0)

    def test_closed_forms_match_adding_up(self):
        for curve in CURVES:
            for owned in (0, 1, 13):
                for count in (1, 2, 10, 75):
                    with self.subTest(curve=curve, owned=owned, count=count):
                        expected = brute_total(curve, owned, count)
                        self.assertTrue(
                            math.isclose(
                                curve.total_cost(owned, count),
                                expected,
                                rel_tol=1e-9,
                            )
                        )

    def test_known_geometric_sum(self):
        # 4 + 8 + 16 + 32 = 60
        self.assertEqual(ExponentialCost(base=4, growth=2).total_cost(0, 4), 60)


class MaxAffordableTests(unittest.TestCase):
    def test_nothing_when_too_poor(self):
        for curve in CURVES:
            with self.subTest(curve=curve):
                self.assertEqual(curve.max_affordable(0, curve.cost(0) / 2), 0)
                self.assertEqual(curve.max_affordable(0, 0), 0)

    def test_exact_budget_buys_it(self):
        curve = ExponentialCost(base=4, growth=2)
        self.assertEqual(curve.max_affordable(0, 60), 4)
        self.assertEqual(curve.max_affordable(0, 59.99), 3)

    def test_flat_price(self):
        self.assertEqual(LinearCost(base=10).max_affordable(3, 95), 9)

    def test_answer_is_the_largest_affordable(self):
        # Budgets end in .37 so they never sit exactly on a total.
        for curve in CURVES:
            for owned in (0, 4, 30):
                for budget in (12.37, 250.37, 9_999.37, 1_234_567.37):
                    with self.subTest(curve=curve, owned=owned, budget=budget):
                        count = curve.max_affordable(owned, budget)
                        self.assertLessEqual(
                            brute_total(curve, owned, count), budget
                        )
                        self.assertGreater(
                            brute_total(curve, owned, count + 1), budget
                        )


class ValidationTests(unittest.TestCase):
    def test_bad_curve_settings(self):
        bad = [
            lambda: LinearCost(base=0),
            lambda: LinearCost(base=10, step=-1),
            lambda: ExponentialCost(base=-5, growth=1.1),
            lambda: ExponentialCost(base=10, growth=1),
            lambda: PolynomialCost(base=0, exponent=2),
            lambda: PolynomialCost(base=5, exponent=-1),
        ]
        for make in bad:
            with self.assertRaises(ValueError):
                make()

    def test_bad_arguments(self):
        curve = ExponentialCost(base=15, growth=1.15)
        with self.assertRaises(ValueError):
            curve.cost(-1)
        with self.assertRaises(ValueError):
            curve.total_cost(0, -3)
        with self.assertRaises(TypeError):
            curve.cost(1.5)
        with self.assertRaises(TypeError):
            curve.total_cost(True, 2)


if __name__ == "__main__":
    unittest.main()
