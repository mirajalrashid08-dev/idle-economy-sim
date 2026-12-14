"""Generators: things a player buys that produce currency every second.

A generator has a name, a cost curve and the income each copy produces.
This module also holds the two sums the simulator will lean on most:
how much a set of generators earns per second, and how long a player
has to wait before they can afford a price.
"""

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from idlesim.curves import CostCurve


@dataclass(frozen=True)
class Generator:
    """One kind of income source, for example a farm or a factory.

    ``income`` is the currency per second that each owned copy produces.
    """

    name: str
    cost: CostCurve
    income: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name must be a non-empty string")
        if not isinstance(self.cost, CostCurve):
            raise TypeError("cost must be a CostCurve")
        if self.income <= 0:
            raise ValueError("income must be greater than 0")

    def income_at(self, owned: int) -> float:
        """Currency per second from ``owned`` copies."""
        _check_owned(self.name, owned)
        return self.income * owned

    def payback_seconds(self, owned: int) -> float:
        """Seconds until the next copy has earned back its own price.

        Lower is better. Comparing this across generators is the usual way
        to decide what to buy next.
        """
        return self.cost.cost(owned) / self.income


def _check_owned(name: str, owned: int) -> None:
    if isinstance(owned, bool) or not isinstance(owned, int):
        raise TypeError(f"owned count for {name!r} must be an int")
    if owned < 0:
        raise ValueError(f"owned count for {name!r} must be 0 or more")


def total_income(generators: Iterable[Generator], owned: Mapping[str, int]) -> float:
    """Currency per second from every generator the player owns.

    ``owned`` maps a generator's name to how many the player has. A generator
    missing from ``owned`` counts as zero. A name in ``owned`` that matches no
    generator is an error, because it is nearly always a typo.
    """
    by_name: dict[str, Generator] = {}
    for generator in generators:
        if generator.name in by_name:
            raise ValueError(f"two generators are both named {generator.name!r}")
        by_name[generator.name] = generator

    unknown = sorted(set(owned) - set(by_name))
    if unknown:
        raise KeyError(f"no generator named {unknown[0]!r}")

    return math.fsum(
        generator.income_at(owned.get(name, 0)) for name, generator in by_name.items()
    )


def seconds_until_affordable(price: float, balance: float, income: float) -> float:
    """Seconds a player must wait before ``balance`` reaches ``price``.

    Returns 0 when they can already afford it, and ``math.inf`` when they
    cannot and nothing is coming in.
    """
    if price < 0:
        raise ValueError("price must be 0 or more")
    if income < 0:
        raise ValueError("income must be 0 or more")
    if balance >= price:
        return 0.0
    if income == 0:
        return math.inf
    return (price - balance) / income
