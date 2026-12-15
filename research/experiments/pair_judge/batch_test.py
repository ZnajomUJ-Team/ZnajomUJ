import json
import random
from itertools import combinations

if __package__:
    from . import prepare
    from .run import run_experiment
else:
    import prepare
    from run import run_experiment


BATCH_SIZES = [25, 50, 100]
SAMPLE_SIZE = 100


def pair_key(pair):
    ids = sorted((pair["answer_a_id"], pair["answer_b_id"]))
    return pair["dataset"], pair["question_id"], *ids


def sample_pairs():
    rng = random.Random(prepare.SEED)
    excluded = set()
    for split in ("calibration", "validation"):
        source = json.loads((prepare.RATINGS / f"{split}.json").read_text(encoding="utf-8"))
        excluded.update(pair_key(pair) for pair in source["pairs"])

    groups = []
    for group in prepare.pair_groups():
        groups.append([pair for pair in group if pair_key(pair) not in excluded])

    # Spread the sample evenly across questions, then mix their order.
    rng.shuffle(groups)
    count, extra = divmod(SAMPLE_SIZE, len(groups))
    sample = []
    for i, group in enumerate(groups):
        sample.extend(rng.sample(group, count + (i < extra)))
    return prepare.shuffle_and_number(sample, rng)


def main():
    pairs = sample_pairs()
    grades = {}
    for size in BATCH_SIZES:
        print(f"Batch size: {size}", flush=True)
        result = run_experiment(
            "v2", pairs, split="batch_test", prompt="v2", batch_size=size,
            model="gpt-6.1-sol", effort="high", reason=False,
        )
        grades[size] = {p["id"]: p["grade"] for p in result["pairs"]}
        batches = result["batches"]
        seconds = sum(b["seconds"] for b in batches)
        print(f"Total time: {seconds:.1f} s")
        if all(b["usage"] for b in batches):
            for field in ("input_tokens", "output_tokens"):
                print(f"{field}: {sum(b['usage'][field] for b in batches)}")

    for a, b in combinations(BATCH_SIZES, 2):
        changed = [pid for pid in grades[a] if grades[a][pid] != grades[b][pid]]
        print(f"{a} vs {b}: {len(pairs) - len(changed)}/{len(pairs)} identical grades")
        if changed:
            print("Different grades:", ", ".join(changed))


if __name__ == "__main__":
    main()
