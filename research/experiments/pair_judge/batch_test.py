import json
import random
from itertools import combinations

if __package__:
    from .prepare import RATINGS
    from .run import run_experiment
else:
    from prepare import RATINGS
    from run import run_experiment


DATASETS = ["preferences_v1", "interests_v1", "informal_style_v1", "preferences_check_v1"]
BATCH_SIZES = [25, 50, 100]
SAMPLE_SIZE = 100
SEED = 2137


def sample_pairs():
    rng = random.Random(SEED)
    excluded = set()
    for split in ("calibration", "validation"):
        source = json.loads((RATINGS / f"{split}.json").read_text(encoding="utf-8"))
        for pair in source["pairs"]:
            ids = sorted((pair["answer_a_id"], pair["answer_b_id"]))
            excluded.add((pair["dataset"], pair["question_id"], *ids))

    groups = []
    for dataset in DATASETS:
        path = RATINGS.parent / "data" / f"{dataset}.json"
        for question in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            pairs = []
            for a, b in combinations(question["answers"], 2):
                key = (dataset, question["id"], *sorted((a["id"], b["id"])))
                if key not in excluded:
                    pairs.append({
                        "dataset": dataset,
                        "question_id": question["id"],
                        "question": question["text"],
                        "answer_a_id": a["id"],
                        "answer_a": a["text"],
                        "answer_b_id": b["id"],
                        "answer_b": b["text"],
                    })
            groups.append(pairs)

    # Spread the sample evenly across questions, then mix their order.
    rng.shuffle(groups)
    count, extra = divmod(SAMPLE_SIZE, len(groups))
    sample = []
    for i, group in enumerate(groups):
        sample.extend(rng.sample(group, count + (i < extra)))
    rng.shuffle(sample)
    return [{"id": f"p{i:03}", **pair} for i, pair in enumerate(sample, start=1)]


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
