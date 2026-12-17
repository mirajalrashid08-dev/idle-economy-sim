import unittest

from idlesim import (
    BestPayback,
    CheapestFirst,
    ExponentialCost,
    Generator,
    LinearCost,
    Player,
    StopReason,
    simulate,
)

# A flat price of 10 for 1 coin a second keeps the sums easy to check by hand:
# buy at 0 s (income 1), 10 s (income 2), 15 s (income 3), 18.33 s (income 4).
FLAT = Generator("flat", LinearCost(base=10), income=1)

FARM = Generator("farm", ExponentialCost(base=10, growth=1.5), income=2)
MINE = Generator("mine", ExponentialCost(base=100, growth=1.2), income=25)


class LoopTests(unittest.TestCase):
    def test_buys_as_soon_as_it_can(self):
        run = simulate([FLAT], CheapestFirst(), Player(balance=10), until_income=4)
        self.assertEqual([p.time for p in run.purchases[:3]], [0, 10, 15])
        self.assertAlmostEqual(run.purchases[3].time, 18 + 1 / 3)
        self.assertEqual([p.income_after for p in run.purchases], [1, 2, 3, 4])

    def test_stops_at_the_income_goal(self):
        run = simulate([FLAT], CheapestFirst(), Player(balance=10), until_income=3)
        self.assertIs(run.stop_reason, StopReason.INCOME_GOAL)
        self.assertEqual(len(run.purchases), 3)
        self.assertEqual(run.end_time, 15)

    def test_stops_at_the_time_limit_and_keeps_earning(self):
        run = simulate([FLAT], CheapestFirst(), Player(balance=10), until_seconds=12)
        self.assertIs(run.stop_reason, StopReason.TIME_LIMIT)
        self.assertEqual(len(run.purchases), 2)
        self.assertEqual(run.end_time, 12)
        # Two seconds at 2 a second after the purchase at 10 s.
        self.assertEqual(run.player.balance, 4)

    def test_stalls_with_no_income_and_no_money(self):
        run = simulate([FLAT], CheapestFirst(), Player(balance=5), until_seconds=100)
        self.assertIs(run.stop_reason, StopReason.STALLED)
        self.assertEqual(run.purchases, ())

    def test_nothing_to_buy(self):
        run = simulate([], CheapestFirst(), Player(balance=5))
        self.assertIs(run.stop_reason, StopReason.NOTHING_TO_BUY)

    def test_purchase_limit_stops_endless_runs(self):
        run = simulate([FLAT], CheapestFirst(), Player(balance=10), max_purchases=2)
        self.assertIs(run.stop_reason, StopReason.PURCHASE_LIMIT)
        self.assertEqual(len(run.purchases), 2)

    def test_leaves_the_starting_player_alone(self):
        start = Player(balance=10, owned={"flat": 1})
        simulate([FLAT], CheapestFirst(), start, until_income=5)
        self.assertEqual(start.balance, 10)
        self.assertEqual(start.owned, {"flat": 1})

    def test_long_run_survives_float_rounding(self):
        run = simulate(
            [FARM, MINE], BestPayback(), Player(balance=10), max_purchases=400
        )
        self.assertIs(run.stop_reason, StopReason.PURCHASE_LIMIT)
        times = [p.time for p in run.purchases]
        self.assertEqual(times, sorted(times))
        self.assertGreaterEqual(run.player.balance, 0)

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            simulate([FLAT], CheapestFirst(), Player(), until_seconds=-1)
        with self.assertRaises(ValueError):
            simulate([FLAT], CheapestFirst(), Player(), max_purchases=-1)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.run = simulate(
            [FLAT], CheapestFirst(), Player(balance=10), until_income=4
        )

    def test_time_to_income(self):
        self.assertEqual(self.run.time_to_income(3), 15)
        self.assertEqual(self.run.time_to_income(0), 0)
        self.assertIsNone(self.run.time_to_income(100))

    def test_time_to_own(self):
        self.assertEqual(self.run.time_to_own("flat", 2), 10)
        self.assertEqual(self.run.time_to_own("flat", 0), 0)
        self.assertIsNone(self.run.time_to_own("flat", 50))

    def test_counts_what_the_player_started_with(self):
        run = simulate(
            [FLAT], CheapestFirst(), Player(balance=10, owned={"flat": 2}),
            until_income=4,
        )
        self.assertEqual(run.time_to_income(2), 0)
        self.assertEqual(run.time_to_own("flat", 2), 0)

    def test_longest_wait(self):
        gap, purchase = self.run.longest_wait()
        self.assertEqual(gap, 10)
        self.assertEqual(purchase.owned_after, 2)

    def test_longest_wait_with_no_purchases(self):
        run = simulate([FLAT], CheapestFirst(), Player(balance=5))
        self.assertIsNone(run.longest_wait())


class CompareStrategiesTests(unittest.TestCase):
    def test_strategies_reach_the_same_goal_at_different_times(self):
        goal = 500
        runs = [
            simulate([FARM, MINE], strategy, Player(balance=10), until_income=goal)
            for strategy in (CheapestFirst(), BestPayback())
        ]
        times = [run.time_to_income(goal) for run in runs]
        self.assertNotIn(None, times)
        self.assertNotEqual(times[0], times[1])
        self.assertEqual([run.strategy for run in runs], ["cheapest first", "best payback"])


if __name__ == "__main__":
    unittest.main()
