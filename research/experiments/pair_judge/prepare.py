import argparse
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
RATINGS = HERE.parents[1] / "pair_ratings"
PROMPTS = HERE / "prompts"
TEXT_FIELDS = ("question", "answer_a", "answer_b")
ID_FIELDS = ("dataset", "question_id", "answer_a_id", "answer_b_id")


def pair_key(pair):
    return pair["question"], *sorted((pair["answer_a"], pair["answer_b"]))


def load_pilot(split):
    # Each worked example in v3 occupies one JSON line. Hold them out for all variants.
    examples = {
        pair_key(json.loads(line))
        for line in (PROMPTS / "v3.txt").read_text(encoding="utf-8").splitlines()
        if line.startswith("{")
    }
    if len(examples) != 8:
        raise ValueError("Expected eight distinct worked examples in v3.txt")

    source = json.loads((RATINGS / f"{split}.json").read_text(encoding="utf-8"))
    pairs = []
    for i, pair in enumerate(source["pairs"], start=1):
        if pair_key(pair) in examples:
            continue
        # IDs refer to the original row within this split, even after re-batching.
        pairs.append({"id": f"p{i:03}", **{k: pair[k] for k in ID_FIELDS + TEXT_FIELDS}})
    if len(pairs) != len(source["pairs"]) - (8 if split == "calibration" else 0):
        raise ValueError("Check overlap between prompt examples and the pilot sets")
    return source["rubric"], pairs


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
    parser.add_argument("--split", choices=["calibration", "validation"], default="calibration")
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--reason", action="store_true", help="Request a short reason")
    return parser


def main():
    parser = create_parser()
    parser.add_argument("--batch", type=int, default=1, help="1-based batch number")
    args = parser.parse_args()
    if args.batch_size < 1 or args.batch < 1:
        parser.error("--batch-size and --batch must be positive")

    _, pairs = load_pilot(args.split)
    start = (args.batch - 1) * args.batch_size
    if start >= len(pairs):
        parser.error(f"Batch out of range for {len(pairs)} pairs")
    batch = pairs[start : start + args.batch_size]
    instruction = (PROMPTS / f"{args.prompt}.txt").read_text(encoding="utf-8")
    print(build_prompt(instruction, batch, args.reason), end="")


if __name__ == "__main__":
    main()
