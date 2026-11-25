import time

from matching.generator import generate_participants
from matching.matcher import allowed_pairs, limit_candidates, select_pairs
from matching.scoring import random_scorer

QUALITY_SIZE = 1000
TIME_SIZE = 3000
LIMITS = [200, 100, 50]


def run(n, k):
    """Measure matching for n participants with limit k (None = full graph).

    Returns the sum of scores of the chosen pairs.
    """
    participants = generate_participants(n, seed=1)
    pairs = allowed_pairs(participants)
    scored = random_scorer(participants, pairs)

    start = time.perf_counter()
    if k is not None:
        scored = limit_candidates(scored, k)
    limit_time = time.perf_counter() - start

    start = time.perf_counter()
    chosen = select_pairs(scored)
    select_time = time.perf_counter() - start

    unmatched = n - 2 * len(chosen)
    total = sum(pair.score for pair in chosen)
    print(n, k, len(scored), len(chosen), unmatched, round(total, 2),
          round(limit_time, 2), round(select_time, 2))
    return total


def main():
    print("osoby | k | pary po limicie | wybrane pary | bez pary"
          " | suma wyników | limit [s] | dobieranie [s]")

    # jakość: porównanie z pełnym grafem
    full_total = run(QUALITY_SIZE, None)
    for k in LIMITS:
        total = run(QUALITY_SIZE, k)
        print("    ", round(100 * total / full_total, 2),
              "% sumy z pełnego grafu")

    # czas: docelowa wielkość edycji
    for k in LIMITS:
        run(TIME_SIZE, k)


if __name__ == "__main__":
    main()
