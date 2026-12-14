import time

from matching.generator import generate_participants
from matching.matcher import allowed_pairs, select_pairs
from matching.scoring import random_scorer

def limit_candidates(scored_pairs, k):
    """Keep only the k best-scored candidates of each person.

    A pair is kept if it is among the k best pairs of at least one
    of its two people. Returns the kept pairs in their original order.
    """
    by_person = {}
    for pair in scored_pairs:
        by_person.setdefault(pair.a_id, []).append(pair)
        by_person.setdefault(pair.b_id, []).append(pair)
    kept = set()
    for person_pairs in by_person.values():
        best = sorted(person_pairs, key=lambda p: p.score, reverse=True)[:k]
        kept.update(best)
    return [pair for pair in scored_pairs if pair in kept]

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
