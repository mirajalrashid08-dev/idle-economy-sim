"""The player: what they own, how much they have, and how they choose.

``Player`` holds a balance and a count of each generator owned. It can earn
over time and buy a generator when it can afford one.

A ``Strategy`` decides which generator the player saves up for next. The
choice does not have to be affordable yet: the simulation loop (next on the
roadmap) will wait until it is, then buy it. Two strategies are included:

* ``CheapestFirst``: always buy whatever has the lowest next price.
* ``BestPayback``: buy whatever earns back its own price soonest.

Ties go to the generator listed first, so runs are repeatable.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from idlesim.generators import Generator, total_income


@dataclass
class Player:
    """A player's money and possessions at one moment in a run."""

    balance: float = 0.0
    owned: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.balance < 0:
            raise ValueError("balance must be 0 or more")
        # Copy, so a mapping passed in by the caller is never changed.
        self.owned = dict(self.owned)

    def count(self, generator: Generator) -> int:
        """How many copies of ``generator`` the player owns."""
        return self.owned.get(generator.name, 0)

    def next_price(self, generator: Generator) -> float:
        """Price of the player's next copy of ``generator``."""
        return generator.cost.cost(self.count(generator))

    def can_afford(self, generator: Generator) -> bool:
        """Whether the balance covers the next copy of ``generator``."""
        return self.balance >= self.next_price(generator)

    def income(self, generators: Sequence[Generator]) -> float:
        """Currency per second from everything the player owns."""
        return total_income(generators, self.owned)

    def earn(self, seconds: float, generators: Sequence[Generator]) -> None:
        """Let ``seconds`` pass, adding the income they produce."""
        if seconds < 0:
            raise ValueError("seconds must be 0 or more")
        self.balance += self.income(generators) * seconds

    def buy(self, generator: Generator) -> float:
        """Buy one copy of ``generator`` and return what it cost.

        Raises ``ValueError`` if the player cannot afford it, so a bug in a
        strategy or the loop shows up instead of leaving a negative balance.
        """
        price = self.next_price(generator)
        if price > self.balance:
            raise ValueError(
                f"cannot afford {generator.name!r}: costs {price:g}, "
                f"balance is {self.balance:g}"
            )
        self.balance -= price
        self.owned[generator.name] = self.count(generator) + 1
        return price


class Strategy(ABC):
    """Picks the generator a player should save up for next."""

    name: str = "strategy"

    @abstractmethod
    def choose(
        self, generators: Sequence[Generator], player: Player
    ) -> Generator | None:
        """The next generator to buy, or ``None`` if there is nothing to buy."""


def _lowest(
    generators: Sequence[Generator], score: Callable[[Generator], float]
) -> Generator | None:
    # min() keeps the first of equal scores, which gives the tie rule above.
    return min(generators, key=score, default=None)


class CheapestFirst(Strategy):
    """Buy whatever has the lowest next price.

    A common way real players start, and a useful baseline: it spreads
    purchases out and never saves for long.
    """

    name = "cheapest first"

    def choose(
        self, generators: Sequence[Generator], player: Player
    ) -> Generator | None:
        return _lowest(generators, player.next_price)


class BestPayback(Strategy):
    """Buy whatever earns back its own price in the fewest seconds.

    Close to how an experienced player thinks. It ignores how long the
    player must save first, so it can wait a long time for a big purchase.

    With no income the player can never save up, so only what they can
    afford right now is considered.
    """

    name = "best payback"

    def choose(
        self, generators: Sequence[Generator], player: Player
    ) -> Generator | None:
        if player.income(generators) == 0:
            affordable = [g for g in generators if player.can_afford(g)]
            if affordable:
                generators = affordable

        def payback(generator: Generator) -> float:
            return generator.payback_seconds(player.count(generator))

        return _lowest(generators, payback)
