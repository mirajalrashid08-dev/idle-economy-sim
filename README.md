# idle-economy-sim

A small Python tool for balancing the economy of an idle or incremental game.

The goal: describe your upgrades and income in a config file, simulate a
player, and see how long each stage takes and where progress stalls, before
you build any of it in a game engine.

**Status: early.** Only the cost curve models exist so far. See the roadmap.

## What works today

Cost curves answer three questions about an upgrade:

```python
from idlesim import ExponentialCost

generator = ExponentialCost(base=15, growth=1.15)

generator.cost(10)                  # price of the 11th purchase
generator.total_cost(10, 25)        # price of the next 25 purchases
generator.max_affordable(10, 5000)  # how many more 5000 coins buys
```

Three curves are included:

| Curve | Formula | Typical use |
| --- | --- | --- |
| `LinearCost(base, step)` | `base + step * n` | Flat or gently rising prices |
| `ExponentialCost(base, growth)` | `base * growth ** n` | Generators and most upgrades |
| `PolynomialCost(base, exponent)` | `base * (n + 1) ** exponent` | Slower late-game growth |

Linear and exponential curves use closed forms for bulk buying, so "buy max"
does not loop over every purchase.

## Running the tests

Python 3.10 or newer, no other packages needed.

```
python -m unittest
```

## Roadmap

- [x] Cost curves
- [ ] Generators and income per second
- [ ] A player model with buying strategies (cheapest first, best payback)
- [ ] The simulation loop and time-to-reach reports
- [ ] Config files, so a game is described as data
- [ ] Command-line interface
- [ ] Stall detection: flag stages where the wait between purchases is too long
- [ ] Numbers past 1e308

## Licence

MIT. See `LICENSE`.
