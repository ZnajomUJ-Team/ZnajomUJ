import argparse
import json
import random
from itertools import combinations
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"
RATINGS = HERE.parents[1] / "pair_ratings"
PROMPTS = HERE / "prompts"
DATASETS = ["preferences_v1", "interests_v1", "informal_style_v1", "preferences_check_v1"]
SEED = 2137
TEXT_FIELDS = ("question", "answer_a", "answer_b")
ID_FIELDS = ("dataset", "question_id", "answer_a_id", "answer_b_id")


def pair_groups():
    for dataset in DATASETS:
        source = json.loads((DATA / f"{dataset}.json").read_text(encoding="utf-8"))
        for question in source["questions"]:
            pairs = []
            for a, b in combinations(question["answers"], 2):
                pairs.append({
                    "dataset": dataset,
                    "question_id": question["id"],
                    "question": question["text"],
                    "answer_a_id": a["id"],
                    "answer_a": a["text"],
                    "answer_b_id": b["id"],
                    "answer_b": b["text"],
                })
            yield pairs


def shuffle_and_number(pairs, rng):
    rng.shuffle(pairs)
    return [{"id": f"p{i:03}", **pair} for i, pair in enumerate(pairs, start=1)]


def pair_key(pair):
    ids = sorted((pair["answer_a_id"], pair["answer_b_id"]))
    return pair["dataset"], pair["question_id"], *ids


def agreed_pairs():
    pairs = []
    for split in ("calibration", "validation"):
        source = json.loads((RATINGS / f"{split}.json").read_text(encoding="utf-8"))
        pairs.extend(source["pairs"])
    return pairs


def example_key(pair):
    return pair["question"], *sorted((pair["answer_a"], pair["answer_b"]))


def load_pilot(split):
    # Each worked example in v3 occupies one JSON line. Hold them out for all variants.
    examples = {
        example_key(json.loads(line))
        for line in (PROMPTS / "v3.txt").read_text(encoding="utf-8").splitlines()
        if line.startswith("{")
    }
    if len(examples) != 8:
        raise ValueError("Expected eight distinct worked examples in v3.txt")

    source = json.loads((RATINGS / f"{split}.json").read_text(encoding="utf-8"))
    pairs = []
    for i, pair in enumerate(source["pairs"], start=1):
        if example_key(pair) in examples:
            continue
        # IDs refer to the original row within this split, even after re-batching.
        pairs.append({"id": f"p{i:03}", **{k: pair[k] for k in ID_FIELDS + TEXT_FIELDS}})
    if len(pairs) != len(source["pairs"]) - (8 if split == "calibration" else 0):
        raise ValueError("Check overlap between prompt examples and the pilot sets")
    return source["rubric"], pairs


def load_pairs(split):
    if split == "all":
        pairs = [pair for group in pair_groups() for pair in group]
        return "v2", shuffle_and_number(pairs, random.Random(SEED))
    return load_pilot(split)


def build_prompt(instruction, batch, include_reason):
    pairs = [{k: pair[k] for k in ("id", *TEXT_FIELDS)} for pair in batch]
    data = {"include_reason": include_reason, "pairs": pairs}
    return instruction + "\n" + json.dumps(data, ensure_ascii=False) + "\n"


def create_parser():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--prompt",
        choices=["v1", "v2", "v3", "v2_en"],
        default="v2",
    )
    parser.add_argument("--split", choices=["calibration", "validation", "all"], default="calibration")
    parser.add_argument("--batch-size", type=int, help="Defaults to 100 for all and 25 for pilot splits")
    parser.add_argument("--reason", action="store_true", help="Request a short reason")
    return parser


def parse_args(parser):
    args = parser.parse_args()
    if args.batch_size is None:
        args.batch_size = 100 if args.split == "all" else 25
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")
    return args


def main():
    parser = create_parser()
    parser.add_argument("--batch", type=int, default=1, help="1-based batch number")
    args = parse_args(parser)
    if args.batch < 1:
        parser.error("--batch must be positive")

    _, pairs = load_pairs(args.split)
    start = (args.batch - 1) * args.batch_size
    if start >= len(pairs):
        parser.error(f"Batch out of range for {len(pairs)} pairs")
    batch = pairs[start : start + args.batch_size]
    instruction = (PROMPTS / f"{args.prompt}.txt").read_text(encoding="utf-8")
    print(build_prompt(instruction, batch, args.reason), end="")


if __name__ == "__main__":
    main()
