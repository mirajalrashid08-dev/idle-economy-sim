# idle-economy-sim

A small Python tool for balancing the economy of an idle or incremental game.

The goal: describe your upgrades and income in a config file, simulate a
player, and see how long each stage takes and where progress stalls, before
you build any of it in a game engine.

**Status: early.** You can describe a game in Python and simulate a player
through it. Config files and a command line come next. See the roadmap.

## What works today

### Cost curves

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

### Generators

A generator is something the player buys that earns currency every second.

```python
from idlesim import ExponentialCost, Generator, seconds_until_affordable, total_income

farm = Generator("farm", ExponentialCost(base=10, growth=1.5), income=2)
mine = Generator("mine", ExponentialCost(base=100, growth=1.2), income=15)

owned = {"farm": 3, "mine": 2}
income = total_income([farm, mine], owned)   # 36 per second

farm.payback_seconds(3)   # seconds for the 4th farm to earn back its price
seconds_until_affordable(mine.cost.cost(2), balance=40, income=income)
```

`payback_seconds` is the number to compare when deciding what to buy next:
the generator with the shortest payback is usually the better purchase.

### The player and buying strategies

A `Player` holds a balance and what they own. A strategy decides what they
save up for next.

```python
from idlesim import BestPayback, CheapestFirst, Player

player = Player(balance=50)
player.buy(farm)                  # returns the price paid
player.earn(30, [farm, mine])     # 30 seconds of income

CheapestFirst().choose([farm, mine], player)  # lowest next price
BestPayback().choose([farm, mine], player)    # fastest to earn its price back
```

The two strategies often disagree, which is the point: running the same game
with each shows how much a player's choices change the pace. Ties go to the
generator listed first, so results are repeatable. Write your own by
subclassing `Strategy` and defining `choose`.

### Running a simulation

`simulate` plays the game forward: it asks the strategy what to buy, waits
until the player can afford it, buys it and records the time.

```python
from idlesim import BestPayback, CheapestFirst, Player, simulate

for strategy in (CheapestFirst(), BestPayback()):
    run = simulate([farm, mine], strategy, Player(balance=10), until_income=500)
    gap, purchase = run.longest_wait()
    print(strategy.name, run.time_to_income(500), len(run.purchases), gap)
```

With the farm and mine above, best payback reaches 500 a second after about
522 seconds and 47 purchases. Cheapest first takes about 589 seconds and 51
purchases, as it keeps buying farms that are cheap but slow to pay back.
Both end up waiting close to a minute between late purchases, which is the
kind of slowdown a designer would want to see before players do.

A run stops at a time limit (`until_seconds`), an income goal
(`until_income`), when the next purchase can never be afforded, or after
`max_purchases`. `run.stop_reason` says which. Reports on a run:

| Method | Answers |
| --- | --- |
| `time_to_income(x)` | When did income first reach `x` a second? |
| `time_to_own(name, n)` | When did the player own `n` of a generator? |
| `longest_wait()` | The longest gap between two purchases |

## Running the tests

Python 3.10 or newer, no other packages needed.

```
python -m unittest
```

## Roadmap

- [x] Cost curves
- [x] Generators and income per second
- [x] A player model with buying strategies (cheapest first, best payback)
- [x] The simulation loop and time-to-reach reports
- [ ] Config files, so a game is described as data
- [ ] Command-line interface
- [ ] Stall detection: flag stages where the wait between purchases is too long
- [ ] Numbers past 1e308

## Licence

MIT. See `LICENSE`.
