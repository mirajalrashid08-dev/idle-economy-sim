"""Cost curves: how the price of an upgrade grows as you buy more of it.

Every curve answers three questions:

* ``cost(owned)``: the price of the next purchase when you already own
  ``owned`` of the upgrade.
* ``total_cost(owned, count)``: the price of the next ``count`` purchases.
* ``max_affordable(owned, budget)``: how many purchases ``budget`` pays for.

Prices are plain floats, so very large numbers lose precision and overflow
near 1e308. That is fine for early and mid game balancing.
"""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass


def _check_count(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} must be 0 or more, got {value}")


class CostCurve(ABC):
    """Base class. Subclasses must define ``cost``.

    The defaults for ``total_cost`` and ``max_affordable`` walk one purchase
    at a time. Subclasses override them when a closed form exists.
    """

    @abstractmethod
    def cost(self, owned: int) -> float:
        """Price of the next purchase when ``owned`` are already bought."""

    def total_cost(self, owned: int, count: int) -> float:
        """Price of buying ``count`` more, starting from ``owned``."""
        _check_count("owned", owned)
        _check_count("count", count)
        return math.fsum(self.cost(owned + i) for i in range(count))

    def max_affordable(self, owned: int, budget: float) -> int:
        """Largest number of purchases that ``budget`` covers."""
        _check_count("owned", owned)
        count = 0
        remaining = budget
        while True:
            price = self.cost(owned + count)
            if price > remaining:
                return count
            remaining -= price
            count += 1

    def _settle(self, owned: int, budget: float, guess: int) -> int:
        """Fix a closed-form guess that float rounding left one or two off."""
        count = max(guess, 0)
        while count > 0 and self.total_cost(owned, count) > budget:
            count -= 1
        while self.total_cost(owned, count + 1) <= budget:
            count += 1
        return count


@dataclass(frozen=True)
class LinearCost(CostCurve):
    """``cost(n) = base + step * n``. Each purchase costs ``step`` more."""

    base: float
    step: float = 0.0

    def __post_init__(self) -> None:
        if self.base <= 0:
            raise ValueError("base must be greater than 0")
        if self.step < 0:
            raise ValueError("step must be 0 or more")

    def cost(self, owned: int) -> float:
        _check_count("owned", owned)
        return self.base + self.step * owned

    def total_cost(self, owned: int, count: int) -> float:
        _check_count("owned", owned)
        _check_count("count", count)
        # Sum of an arithmetic series.
        return count * self.base + self.step * (
            owned * count + count * (count - 1) / 2
        )

    def max_affordable(self, owned: int, budget: float) -> int:
        _check_count("owned", owned)
        if budget < self.cost(owned):
            return 0
        if self.step == 0:
            guess = int(budget // self.base)
        else:
            # Solve a*k^2 + b*k - budget = 0 for k.
            a = self.step / 2
            b = self.base + self.step * owned - a
            guess = int((-b + math.sqrt(b * b + 4 * a * budget)) / (2 * a))
        return self._settle(owned, budget, guess)


@dataclass(frozen=True)
class ExponentialCost(CostCurve):
    """``cost(n) = base * growth ** n``. The usual idle-game curve."""

    base: float
    growth: float

    def __post_init__(self) -> None:
        if self.base <= 0:
            raise ValueError("base must be greater than 0")
        if self.growth <= 1:
            raise ValueError(
                "growth must be greater than 1 (use LinearCost for a flat price)"
            )

    def cost(self, owned: int) -> float:
        _check_count("owned", owned)
        return self.base * self.growth**owned

    def total_cost(self, owned: int, count: int) -> float:
        _check_count("owned", owned)
        _check_count("count", count)
        # Sum of a geometric series.
        return self.cost(owned) * (self.growth**count - 1) / (self.growth - 1)

    def max_affordable(self, owned: int, budget: float) -> int:
        next_price = self.cost(owned)
        if budget < next_price:
            return 0
        ratio = budget * (self.growth - 1) / next_price + 1
        guess = int(math.log(ratio) / math.log(self.growth))
        return self._settle(owned, budget, guess)


@dataclass(frozen=True)
class PolynomialCost(CostCurve):
    """``cost(n) = base * (n + 1) ** exponent``. Slower than exponential."""

    base: float
    exponent: float

    def __post_init__(self) -> None:
        if self.base <= 0:
            raise ValueError("base must be greater than 0")
        if self.exponent < 0:
            raise ValueError("exponent must be 0 or more")

    def cost(self, owned: int) -> float:
        _check_count("owned", owned)
        return self.base * (owned + 1) ** self.exponent
