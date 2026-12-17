import unittest

from idlesim import (
    BestPayback,
    CheapestFirst,
    ExponentialCost,
    Generator,
    LinearCost,
    Player,
)

# Farm: cheap, weak. Mine: dearer, but pays back faster at first.
FARM = Generator("farm", ExponentialCost(base=10, growth=1.5), income=2)
MINE = Generator("mine", ExponentialCost(base=100, growth=1.2), income=25)
GENERATORS = [FARM, MINE]


class PlayerTests(unittest.TestCase):
    def test_starts_with_nothing(self):
        player = Player()
        self.assertEqual(player.balance, 0)
        self.assertEqual(player.count(FARM), 0)
        self.assertEqual(player.income(GENERATORS), 0)

    def test_does_not_change_the_callers_mapping(self):
        owned = {"farm": 1}
        player = Player(balance=100, owned=owned)
        player.buy(FARM)
        self.assertEqual(owned, {"farm": 1})
        self.assertEqual(player.count(FARM), 2)

    def test_buy_takes_the_price_and_adds_a_copy(self):
        player = Player(balance=40)
        self.assertEqual(player.buy(FARM), 10)
        self.assertEqual(player.buy(FARM), 15)
        self.assertEqual(player.balance, 15)
        self.assertEqual(player.count(FARM), 2)
        self.assertEqual(player.next_price(FARM), 22.5)

    def test_cannot_buy_without_the_money(self):
        player = Player(balance=99)
        self.assertFalse(player.can_afford(MINE))
        with self.assertRaises(ValueError):
            player.buy(MINE)
        self.assertEqual(player.balance, 99)
        self.assertEqual(player.count(MINE), 0)

    def test_exact_balance_is_enough(self):
        player = Player(balance=100)
        self.assertTrue(player.can_afford(MINE))
        player.buy(MINE)
        self.assertEqual(player.balance, 0)

    def test_earn_adds_income_over_time(self):
        player = Player(balance=5, owned={"farm": 3, "mine": 1})
        player.earn(10, GENERATORS)
        self.assertEqual(player.balance, 5 + (3 * 2 + 25) * 10)

    def test_bad_values(self):
        with self.assertRaises(ValueError):
            Player(balance=-1)
        with self.assertRaises(ValueError):
            Player().earn(-1, GENERATORS)
        with self.assertRaises(KeyError):
            Player(owned={"frm": 1}).income(GENERATORS)


class CheapestFirstTests(unittest.TestCase):
    def test_picks_the_lowest_price(self):
        self.assertIs(CheapestFirst().choose(GENERATORS, Player()), FARM)

    def test_switches_once_the_cheap_one_gets_dear(self):
        # Seven farms put the next one at about 171, above a mine's 100.
        player = Player(owned={"farm": 7})
        self.assertIs(CheapestFirst().choose(GENERATORS, player), MINE)

    def test_nothing_to_buy(self):
        self.assertIsNone(CheapestFirst().choose([], Player()))


class BestPaybackTests(unittest.TestCase):
    def test_picks_the_fastest_payback_not_the_cheapest(self):
        # Farm pays back in 10 / 2 = 5 s, mine in 100 / 25 = 4 s.
        self.assertIs(BestPayback().choose(GENERATORS, Player()), MINE)

    def test_follows_payback_as_prices_rise(self):
        # Two mines: the third costs 144, so 5.76 s. The first farm is still 5 s.
        player = Player(owned={"mine": 2})
        self.assertIs(BestPayback().choose(GENERATORS, player), FARM)

    def test_with_no_income_only_considers_what_it_can_afford(self):
        # The mine pays back faster but 10 coins and no income never reach it.
        self.assertIs(BestPayback().choose(GENERATORS, Player(balance=10)), FARM)
        # With income coming in, saving up for the mine is fine.
        player = Player(balance=10, owned={"farm": 1})
        self.assertIs(BestPayback().choose(GENERATORS, player), MINE)

    def test_ties_go_to_the_first_listed(self):
        a = Generator("a", LinearCost(base=10), income=1)
        b = Generator("b", LinearCost(base=20), income=2)
        self.assertIs(BestPayback().choose([a, b], Player()), a)
        self.assertIs(BestPayback().choose([b, a], Player()), b)

    def test_nothing_to_buy(self):
        self.assertIsNone(BestPayback().choose([], Player()))


class StrategiesDisagreeTests(unittest.TestCase):
    def test_same_start_different_choice(self):
        # The point of having more than one: they lead to different runs.
        player = Player()
        self.assertIsNot(
            CheapestFirst().choose(GENERATORS, player),
            BestPayback().choose(GENERATORS, player),
        )


if __name__ == "__main__":
    unittest.main()
