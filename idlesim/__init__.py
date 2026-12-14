"""idlesim: simulate and balance the economy of an idle or incremental game."""

from idlesim.curves import CostCurve, ExponentialCost, LinearCost, PolynomialCost
from idlesim.generators import Generator, seconds_until_affordable, total_income

__all__ = [
    "CostCurve",
    "ExponentialCost",
    "Generator",
    "LinearCost",
    "PolynomialCost",
    "seconds_until_affordable",
    "total_income",
]
__version__ = "0.1.0"
