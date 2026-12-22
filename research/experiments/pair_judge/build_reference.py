import json

if __package__:
    from . import prepare, review
else:
    import prepare
    import review


REFERENCE = prepare.RATINGS / "reference"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def index_pairs(pairs):
    indexed = {}
    for pair in pairs:
        key = prepare.pair_key(pair)
        if key in indexed or key[2] == key[3]:
            raise ValueError(f"Duplicate or self-pair: {key}")
        indexed[key] = pair
    return indexed


def check_rating(pair, original):
    # Calibration and validation may present the answers in reverse order.
    key = prepare.pair_key(pair)
    answers = {original["answer_a_id"]: original["answer_a"], original["answer_b_id"]: original["answer_b"]}
    if pair["question"] != original["question"] or any(
        pair[field] != answers[pair[field + "_id"]] for field in ("answer_a", "answer_b")
    ):
        raise ValueError(f"Question or answers changed: {key}")
    if type(pair["grade"]) is not int or pair["grade"] not in review.GRADES:
        raise ValueError(f"Invalid grade: {key}")
    if not isinstance(pair["uncertain"], bool):
        raise ValueError(f"Invalid uncertainty flag: {key}")
    if pair.get("tag") is not None and (pair["tag"] != "different_role" or pair["grade"] != 0):
        raise ValueError(f"Invalid role tag: {key}")


def build_reference():
    sample = read_json(review.SAMPLE)
    result = read_json(review.RESULTS / sample["source_run"])
    run = result["run"]
    rubric = result["rubric"]
    originals = index_pairs(pair for group in prepare.pair_groups() for pair in group)
    ratings = index_pairs(result["pairs"])
    if run["split"] != "all" or ratings.keys() != originals.keys():
        raise ValueError("Expected one model rating for every pair in the four datasets")
    for key, rating in ratings.items():
        check_rating(rating, originals[key])

    sources = {}
    for data, source, count in (
        (read_json(prepare.RATINGS / "calibration.json"), "base", 25),
        (read_json(prepare.RATINGS / "validation.json"), "base", 25),
        (sample, "review", review.SAMPLE_SIZE),
    ):
        if data["rubric"] != rubric or len(data["pairs"]) != count:
            raise ValueError(f"Unexpected rubric or pair count for {source}")
        for pair in data["pairs"]:
            key = prepare.pair_key(pair)
            if key not in ratings or key in sources:
                raise ValueError(f"Unknown or repeated pair in {source}: {key}")
            check_rating(pair, originals[key])
            # The review form captures grades and uncertainty but omits role tags.
            if source == "review" and pair["grade"] == 0 and "tag" not in pair:
                pair["tag"] = ratings[key].get("tag")
            ratings[key] = pair
            sources[key] = source

    datasets = {}
    for key, original in originals.items():
        dataset, question_id = key[:2]
        rating = ratings[key]
        row = {"a": original["answer_a_id"], "b": original["answer_b_id"], "grade": rating["grade"]}
        if key in sources:
            row["source"] = sources[key]
        if rating["uncertain"]:
            row["uncertain"] = True
        if rating.get("tag"):
            row["tag"] = rating["tag"]
        datasets.setdefault(dataset, {}).setdefault(question_id, []).append(row)

    return {
        dataset: {
            "dataset": dataset,
            "rubric": rubric,
            "model": run["model"],
            "prompt": run["prompt"],
            "questions": questions,
        }
        for dataset, questions in datasets.items()
    }


def format_reference(data):
    # Keep one pair per line so individual grade changes are easy to review.
    lines = ["{"]
    for field in ("dataset", "rubric", "model", "prompt"):
        lines.append(f'  "{field}": {json.dumps(data[field], ensure_ascii=False)},')
    lines.append('  "questions": {')
    groups = []
    for question_id, pairs in data["questions"].items():
        rows = ",\n".join("      " + json.dumps(pair, ensure_ascii=False) for pair in pairs)
        groups.append(f'    {json.dumps(question_id, ensure_ascii=False)}: [\n{rows}\n    ]')
    lines.extend([",\n".join(groups), "  }", "}"])
    return "\n".join(lines) + "\n"


def main():
    datasets = build_reference()
    REFERENCE.mkdir(parents=True, exist_ok=True)
    for dataset, data in datasets.items():
        path = REFERENCE / f"{dataset}.json"
        path.write_text(format_reference(data), encoding="utf-8")
        count = sum(len(pairs) for pairs in data["questions"].values())
        print(f"{dataset}: {count} pairs")


if __name__ == "__main__":
    main()
