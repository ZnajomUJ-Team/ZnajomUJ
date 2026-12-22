import argparse
import json
import random
from collections import Counter

if __package__:
    from . import prepare
else:
    import prepare


RESULTS = prepare.HERE / "results"
SAMPLE = prepare.RATINGS / "review" / "sample.json"
SAMPLE_SIZE = 47
SEED = 42
GRADES = (-1, 0, 1, 2)
FIELDS = ("id", "dataset", "question_id", "question", "answer_a_id", "answer_a", "answer_b_id", "answer_b")


def load_run(filename):
    source = json.loads((RESULTS / filename).read_text(encoding="utf-8"))
    pairs = {prepare.pair_key(pair): pair for pair in source["pairs"]}
    expected = {prepare.pair_key(pair) for group in prepare.pair_groups() for pair in group}
    if source["run"]["split"] != "all" or pairs.keys() != expected or len(pairs) != len(source["pairs"]):
        raise ValueError("Expected a complete --split all run with one rating per pair")
    return source["rubric"], pairs


def create_sample(filename):
    rubric, ratings = load_run(filename)
    excluded = {prepare.pair_key(pair) for pair in prepare.base_pairs()}
    pool = sorted(ratings.keys() - excluded)
    selected = random.Random(SEED).sample(pool, SAMPLE_SIZE)
    pairs = []
    for key in selected:
        pair = {field: ratings[key][field] for field in FIELDS}
        pairs.append({**pair, "grade": None, "uncertain": False})

    sample = {"rubric": rubric, "source_run": filename, "seed": SEED, "pairs": pairs}
    SAMPLE.parent.mkdir(parents=True, exist_ok=True)
    with SAMPLE.open("x", encoding="utf-8") as file:
        json.dump(sample, file, ensure_ascii=False, indent=2)
        file.write("\n")
    print(f"Sampled {len(pairs)} of {len(pool)} pairs. Fill in the grades in {SAMPLE}")


def report(pairs, ratings):
    matrix = Counter()
    disagreements = []
    for pair in pairs:
        model = ratings[prepare.pair_key(pair)]
        matrix[pair["grade"], model["grade"]] += 1
        if pair["grade"] != model["grade"]:
            disagreements.append((pair, model))

    total = len(pairs)
    matches = total - len(disagreements)
    errors = [abs(pair["grade"] - model["grade"]) for pair, model in disagreements]
    print(f"Exact agreement: {matches}/{total} ({matches / total:.1%})")
    print(f"Mean absolute error: {sum(errors) / total:.3f}")
    print(f"Grades at least two points apart: {sum(error >= 2 for error in errors)}")
    print("\nConfusion matrix (rows: you, columns: model)")
    print("     " + "".join(f"{grade:5}" for grade in GRADES))
    for grade in GRADES:
        print(f"{grade:5}" + "".join(f"{matrix[grade, other]:5}" for other in GRADES))

    print("\nDisagreements by model uncertainty")
    for flag in (True, False):
        count = sum(ratings[prepare.pair_key(p)]["uncertain"] == flag for p in pairs)
        wrong = sum(model["uncertain"] == flag for _, model in disagreements)
        rate = f"{wrong}/{count} ({wrong / count:.1%})" if count else "no pairs"
        print(f"uncertain={flag}: {rate}")

    for pair, model in disagreements:
        print(f"\n{pair['id']} | {pair['question']}")
        print(f"A: {pair['answer_a']}\nB: {pair['answer_b']}")
        print(f"You: {pair['grade']} (uncertain={pair['uncertain']})")
        print(f"Model: {model['grade']} (uncertain={model['uncertain']})")


def compare():
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    pairs = sample["pairs"]
    if len(pairs) != SAMPLE_SIZE or len({prepare.pair_key(p) for p in pairs}) != SAMPLE_SIZE:
        raise ValueError(f"Expected {SAMPLE_SIZE} distinct review pairs")
    for pair in pairs:
        grade = pair["grade"]
        if grade is not None and (type(grade) is not int or grade not in GRADES):
            raise ValueError(f"Invalid grade for {pair['id']}")
        if not isinstance(pair["uncertain"], bool):
            raise ValueError(f"Invalid uncertainty flag for {pair['id']}")
    missing = [pair["id"] for pair in pairs if pair["grade"] is None]
    if missing:
        print(f"{len(missing)} grades missing. Next unrated pair: {missing[0]}")
        return

    _, ratings = load_run(sample["source_run"])
    base_grades = {prepare.pair_key(p): p["grade"] for p in prepare.base_pairs()}
    for pair in pairs:
        key = prepare.pair_key(pair)
        if key in base_grades or any(pair[field] != ratings[key][field] for field in FIELDS):
            raise ValueError(f"Unexpected review pair: {pair['id']}")
    matches = sum(ratings[key]["grade"] == grade for key, grade in base_grades.items())
    print(f"Calibration and validation: {matches}/{len(base_grades)}")
    print("\nRandom sample")
    report(pairs, ratings)


def main():
    parser = argparse.ArgumentParser(description="Prepare or compare a blind review of pair ratings.")
    parser.add_argument("--prepare", metavar="FILENAME", help="Sample a full run from results/")
    args = parser.parse_args()
    if args.prepare and SAMPLE.exists():
        parser.error(f"Refusing to overwrite {SAMPLE}")
    if not args.prepare and not SAMPLE.exists():
        parser.error("Use --prepare FILENAME to create the sample first")
    try:
        if args.prepare:
            create_sample(args.prepare)
        else:
            compare()
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
