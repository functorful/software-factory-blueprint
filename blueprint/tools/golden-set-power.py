"""How large a drop in acceptance can a golden task set see?

Paired design: the setup in force and the changed setup run the same tasks, k tries each. The change breaks a share of the
tasks outright and leaves the rest alone. Task pass rates are drawn from a Beta distribution fitted to P2's 20 tasks on the
mid tier (3 tries each, accepted by the gates). Prints the smallest drop found with 80% power by a one-sided 5% test over
task differences. Stdlib only. Run: python3 golden-set-power.py
"""
import math
import random

SUCCESSES = [3, 3, 3, 2, 3, 3, 3, 3, 3, 3, 0, 3, 1, 3, 3, 3, 2, 0, 3, 3]  # P2 part A, T2, of 3 tries
MEAN = 0.85
REPEATS = 3000
T95 = {20: 1.729, 30: 1.699, 60: 1.671, 100: 1.660}

rng = random.Random(7)
m = sum(SUCCESSES) / (3 * len(SUCCESSES))
within = sum(1.5 * (s / 3) * (1 - s / 3) for s in SUCCESSES) / len(SUCCESSES)
rho = (m * (1 - m) - within) / (m * (1 - m))
size = (1 - rho) / rho


def rate(k: int, p: float) -> float:
    return sum(rng.random() < p for _ in range(k)) / k


def power(tasks: int, k: int, broken: float) -> float:
    hits = 0
    for _ in range(REPEATS):
        d = []
        for _ in range(tasks):
            p = rng.betavariate(MEAN * size, (1 - MEAN) * size)
            d.append(rate(k, p) - rate(k, 0.0 if rng.random() < broken else p))
        mean = sum(d) / tasks
        sd = math.sqrt(sum((x - mean) ** 2 for x in d) / (tasks - 1))
        hits += sd > 0 and mean / (sd / math.sqrt(tasks)) > T95[tasks]
    return hits / REPEATS


print(f"P2 fit: mean {m:.2f}, within-task variance {within:.3f}, share of variance between tasks {rho:.2f}")
for tasks, k in [(20, 3), (30, 2), (30, 5), (60, 1), (60, 2), (60, 5), (100, 1), (100, 3)]:
    lo, hi = 0.0, 1.0
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if power(tasks, k, mid) >= 0.8 else (mid, hi)
    print(f"{tasks:4d} tasks x {k}: {tasks * k:4d} tries per arm, smallest drop {100 * hi * MEAN:4.1f} points, "
          f"false alarms {100 * power(tasks, k, 0):.1f}%")
