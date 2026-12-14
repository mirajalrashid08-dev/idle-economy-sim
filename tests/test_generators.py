import math
import unittest

from idlesim import (
    ExponentialCost,
    Generator,
    LinearCost,
    seconds_until_affordable,
    total_income,
)

FARM = Generator("farm", ExponentialCost(base=10, growth=1.5), income=2)
MINE = Generator("mine", ExponentialCost(base=100, growth=1.2), income=15)


class GeneratorTests(unittest.TestCase):
    def test_income_scales_with_copies(self):
        self.assertEqual(FARM.income_at(0), 0)
        self.assertEqual(FARM.income_at(7), 14)

    def test_payback_is_price_over_income(self):
        self.assertEqual(FARM.payback_seconds(0), 5)
        # The second farm costs 15, so it takes 7.5 seconds to pay back.
        self.assertEqual(FARM.payback_seconds(1), 7.5)

    def test_payback_gets_worse_as_prices_rise(self):
        times = [MINE.payback_seconds(n) for n in range(20)]
        self.assertEqual(times, sorted(times))

    def test_bad_settings(self):
        curve = LinearCost(base=10)
        with self.assertRaises(ValueError):
            Generator("", curve, income=1)
        with self.assertRaises(ValueError):
            Generator("farm", curve, income=0)
        with self.assertRaises(TypeError):
            Generator("farm", 10, income=1)

    def test_bad_owned_count(self):
        with self.assertRaises(ValueError):
            FARM.income_at(-1)
        with self.assertRaises(TypeError):
            FARM.income_at(2.5)


class TotalIncomeTests(unittest.TestCase):
    def test_adds_up_every_generator(self):
        self.assertEqual(total_income([FARM, MINE], {"farm": 3, "mine": 2}), 36)

    def test_missing_generator_counts_as_zero(self):
        self.assertEqual(total_income([FARM, MINE], {"mine": 1}), 15)
        self.assertEqual(total_income([FARM, MINE], {}), 0)

    def test_unknown_name_is_an_error(self):
        with self.assertRaises(KeyError):
            total_income([FARM, MINE], {"frm": 3})

    def test_duplicate_names_are_an_error(self):
        clone = Generator("farm", LinearCost(base=1), income=1)
        with self.assertRaises(ValueError):
            total_income([FARM, clone], {"farm": 1})


class WaitTests(unittest.TestCase):
    def test_no_wait_when_already_affordable(self):
        self.assertEqual(seconds_until_affordable(50, balance=50, income=0), 0)
        self.assertEqual(seconds_until_affordable(50, balance=80, income=3), 0)

    def test_wait_is_shortfall_over_income(self):
        self.assertEqual(seconds_until_affordable(100, balance=40, income=12), 5)

    def test_waits_forever_with_no_income(self):
        self.assertEqual(seconds_until_affordable(100, balance=40, income=0), math.inf)

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            seconds_until_affordable(-1, balance=0, income=1)
        with self.assertRaises(ValueError):
            seconds_until_affordable(10, balance=0, income=-1)


if __name__ == "__main__":
    unittest.main()
