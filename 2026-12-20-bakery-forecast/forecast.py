"""Backtest next-day baking quantities on simulated daily demand."""
from random import Random
from statistics import mean


def demand(days=140, seed=42):
    rng = Random(seed)
    for day in range(days):
        weekend = day % 7 >= 5
        yield 40 + 24 * weekend + rng.randint(-9, 9)


def order(history, shortage=3, waste=1):
    """Minimize empirical cost over the last eight matching weekdays."""
    if shortage <= 0 or waste <= 0 or len(history) < 7:
        raise ValueError("Need positive costs and at least one week")
    sample = sorted(history[-7::-7][:8])
    for rank, value in enumerate(sample, 1):
        if rank * (shortage + waste) >= shortage * len(sample):
            return value


def evaluate(series, policy, start=56):
    excess = missed = 0
    for day in range(start, len(series)):
        delta = policy(series[:day]) - series[day]
        excess += max(delta, 0)
        missed += max(-delta, 0)
    return excess, missed, excess + 3 * missed


if __name__ == "__main__":
    sales = list(demand())
    print("policy       excess  missed  cost")
    for name, policy in [("weekly mean", lambda h: round(mean(h[-7:]))),
                         ("last week", lambda h: h[-7]),
                         ("weekday q75", order)]:
        excess, missed, cost = evaluate(sales, policy)
        print(f"{name:12} {excess:6} {missed:7} {cost:5}")
