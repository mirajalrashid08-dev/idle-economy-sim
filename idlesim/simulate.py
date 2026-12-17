"""The simulation loop: play a game forward and record every purchase.

``simulate`` repeats one step until a stop condition is met:

1. Ask the strategy what to buy next.
2. Wait until the player can afford it, earning income meanwhile.
3. Buy it and record the purchase.

The result is a ``Run``: the list of purchases with the time of each, why
the run stopped, and the player at the end. A run answers the questions a
designer asks, such as "how long until income reaches 1,000 a second?"
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum

from idlesim.generators import Generator, seconds_until_affordable
from idlesim.player import Player, Strategy


class StopReason(str, Enum):
    """Why a run ended."""

    TIME_LIMIT = "time limit"
    INCOME_GOAL = "income goal"
    STALLED = "stalled"
    NOTHING_TO_BUY = "nothing to buy"
    PURCHASE_LIMIT = "purchase limit"


@dataclass(frozen=True)
class Purchase:
    """One purchase in a run."""

    time: float
    generator: str
    price: float
    owned_after: int
    income_after: float


@dataclass(frozen=True)
class Run:
    """Everything that happened in one simulation."""

    strategy: str
    start_income: float
    start_owned: Mapping[str, int]
    purchases: tuple[Purchase, ...]
    stop_reason: StopReason
    end_time: float
    player: Player

    def time_to_income(self, income: float) -> float | None:
        """Seconds until income per second first reached ``income``.

        ``None`` means the run never got there.
        """
        if self.start_income >= income:
            return 0.0
        for purchase in self.purchases:
            if purchase.income_after >= income:
                return purchase.time
        return None

    def time_to_own(self, generator: str, count: int) -> float | None:
        """Seconds until the player owned ``count`` of ``generator``."""
        if self.start_owned.get(generator, 0) >= count:
            return 0.0
        for purchase in self.purchases:
            if purchase.generator == generator and purchase.owned_after >= count:
                return purchase.time
        return None

    def longest_wait(self) -> tuple[float, Purchase] | None:
        """The longest gap between two purchases, and the purchase it ended on.

        The first purchase counts its wait from the start of the run.
        """
        longest = None
        previous = 0.0
        for purchase in self.purchases:
            gap = purchase.time - previous
            if longest is None or gap > longest[0]:
                longest = (gap, purchase)
            previous = purchase.time
        return longest


def simulate(
    generators: Sequence[Generator],
    strategy: Strategy,
    start: Player,
    *,
    until_seconds: float | None = None,
    until_income: float | None = None,
    max_purchases: int = 10_000,
) -> Run:
    """Play the game forward from ``start`` using ``strategy``.

    The run stops at the first of these:

    * ``until_seconds`` of game time have passed;
    * income per second reaches ``until_income``;
    * the next purchase can never be afforded (no income and not enough money);
    * the strategy has nothing to buy;
    * ``max_purchases`` purchases, a guard against runs that never end.

    ``start`` is copied, so the caller's player is left as it was.
    """
    if until_seconds is not None and until_seconds < 0:
        raise ValueError("until_seconds must be 0 or more")
    if max_purchases < 0:
        raise ValueError("max_purchases must be 0 or more")

    player = Player(balance=start.balance, owned=start.owned)
    start_income = player.income(generators)
    start_owned = dict(player.owned)
    purchases: list[Purchase] = []
    time = 0.0

    def finish(reason: StopReason) -> Run:
        return Run(
            strategy.name,
            start_income,
            start_owned,
            tuple(purchases),
            reason,
            time,
            player,
        )

    while True:
        income = player.income(generators)
        if until_income is not None and income >= until_income:
            return finish(StopReason.INCOME_GOAL)
        if len(purchases) >= max_purchases:
            return finish(StopReason.PURCHASE_LIMIT)

        target = strategy.choose(generators, player)
        if target is None:
            return finish(StopReason.NOTHING_TO_BUY)

        price = player.next_price(target)
        wait = seconds_until_affordable(price, player.balance, income)
        if math.isinf(wait):
            return finish(StopReason.STALLED)
        if until_seconds is not None and time + wait > until_seconds:
            player.earn(until_seconds - time, generators)
            time = until_seconds
            return finish(StopReason.TIME_LIMIT)

        if wait > 0:
            player.earn(wait, generators)
            # Waiting exactly long enough can leave the balance a hair short
            # after float rounding. The wait was worked out to cover the price.
            player.balance = max(player.balance, price)
        time += wait
        player.buy(target)
        purchases.append(
            Purchase(
                time=time,
                generator=target.name,
                price=price,
                owned_after=player.count(target),
                income_after=player.income(generators),
            )
        )
