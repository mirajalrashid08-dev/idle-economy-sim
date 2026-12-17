"""idlesim: simulate and balance the economy of an idle or incremental game."""

from idlesim.curves import CostCurve, ExponentialCost, LinearCost, PolynomialCost
from idlesim.generators import Generator, seconds_until_affordable, total_income
from idlesim.player import BestPayback, CheapestFirst, Player, Strategy
from idlesim.simulate import Purchase, Run, StopReason, simulate

__all__ = [
    "BestPayback",
    "CheapestFirst",
    "CostCurve",
    "ExponentialCost",
    "Generator",
    "LinearCost",
    "Player",
    "PolynomialCost",
    "Purchase",
    "Run",
    "StopReason",
    "Strategy",
    "seconds_until_affordable",
    "simulate",
    "total_income",
]
__version__ = "0.1.0"
