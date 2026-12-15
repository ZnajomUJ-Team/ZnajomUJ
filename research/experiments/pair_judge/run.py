import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

if __package__:
    from . import prepare
else:
    import prepare

RESULTS_DIR = prepare.HERE / "results"
PILOT_MODEL = "gpt-6.1-terra"
FULL_MODEL = "gpt-6.1-sol"
REASONING_EFFORT = "high"
TIMEOUT_SECONDS = 600


def output_schema(include_reason):
    fields = {
        "id": {"type": "string"},
        "grade": {"type": "integer", "enum": [-1, 0, 1, 2]},
        "uncertain": {"type": "boolean"},
        "tag": {"type": ["string", "null"], "enum": ["different_role", None]},
    }
    if include_reason:
        fields["reason"] = {"type": "string"}

    rating = {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"ratings": {"type": "array", "items": rating}},
        "required": ["ratings"],
        "additionalProperties": False,
    }


def validate_ratings(result, batch):
    ratings = result["ratings"]
    ratings_by_id = {rating["id"]: rating for rating in ratings}
    expected_ids = {pair["id"] for pair in batch}
    if len(ratings) != len(batch) or ratings_by_id.keys() != expected_ids:
        raise ValueError("Missing, duplicate or unexpected pair IDs")

    for rating in ratings:
        if rating["tag"] == "different_role" and rating["grade"] != 0:
            raise ValueError(f"Invalid grade for {rating['id']} with different_role")

    return [{**pair, **ratings_by_id[pair["id"]]} for pair in batch]


def run_codex(prompt, schema, model, effort, env):
    command = [
        "codex", "exec", "--ephemeral", "--ignore-user-config",
        "--sandbox", "read-only", "--skip-git-repo-check",
        "--disable", "shell_tool", "--disable", "multi_agent",
        "-c", 'web_search="disabled"', "-c", 'forced_login_method="chatgpt"',
        "--model", model, "-c", f'model_reasoning_effort="{effort}"',
        "--json", "--output-schema", "schema.json", "-o", "result.json", "-",
    ]

    # Keep the repository and the reference grades out of the working directory.
    with TemporaryDirectory() as directory:
        path = Path(directory)
        (path / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
        process = subprocess.run(
            command, input=prompt, cwd=path, env=env, encoding="utf-8",
            capture_output=True, timeout=TIMEOUT_SECONDS,
        )
        events = [json.loads(line) for line in process.stdout.splitlines() if line.strip()]
        errors = [event for event in events if event["type"] in ("error", "turn.failed")]
        if process.returncode or errors:
            raise RuntimeError(f"Codex failed: {errors[-1] if errors else process.stderr.strip()}")

        completed = None
        for event in events:
            if event["type"] == "turn.completed":
                completed = event
            elif event["type"].startswith("item."):
                item_type = event["item"]["type"]
                if item_type not in ("reasoning", "agent_message"):
                    raise ValueError(f"Unexpected Codex activity: {item_type}")
        if completed is None:
            raise RuntimeError("Codex did not complete the turn")

        result = json.loads((path / "result.json").read_text(encoding="utf-8"))
        return result, completed.get("usage")


def run_experiment(rubric, pairs, *, split, prompt, batch_size, model, effort, reason):
    instruction = (prepare.PROMPTS / f"{prompt}.txt").read_text(encoding="utf-8")
    batches = [pairs[i:i + batch_size] for i in range(0, len(pairs), batch_size)]
    schema = output_schema(reason)

    env = os.environ.copy()
    env.pop("CODEX_API_KEY", None)
    env.pop("OPENAI_API_KEY", None)
    login = subprocess.run(["codex", "login", "status"], env=env, capture_output=True, encoding="utf-8")
    if login.returncode or "Logged in using ChatGPT" not in login.stdout + login.stderr:
        raise RuntimeError("Log in to Codex with ChatGPT before running the judge")
    version = subprocess.check_output(["codex", "--version"], env=env, encoding="utf-8").strip()

    run = {
        "mode": "codex_exec",
        "split": split,
        "pair_count": len(pairs),
        "prompt": prompt,
        "instruction": instruction,
        "include_reason": reason,
        "batch_size": batch_size,
        "model": model,
        "reasoning_effort": effort,
        "codex_version": version,
    }
    if split in ("all", "batch_test"):
        run["seed"] = prepare.SEED
        run["datasets"] = prepare.DATASETS
    results = {"rubric": rubric, "run": run, "batches": [], "pairs": []}
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{split}_{prompt}_{datetime.now():%d-%m-%Y_%H-%M-%S}"
    output_path = RESULTS_DIR / f"{name}.json"
    suffix = 2
    while output_path.exists():
        output_path = RESULTS_DIR / f"{name}_{suffix}.json"
        suffix += 1
    print(output_path, flush=True)

    for number, batch in enumerate(batches, start=1):
        print(f"Batch {number}/{len(batches)} ({len(batch)} pairs)", flush=True)
        message = prepare.build_prompt(instruction, batch, reason)
        started_at = datetime.now()
        start = perf_counter()
        result, usage = run_codex(message, schema, model, effort, env)
        seconds = perf_counter() - start
        results["pairs"].extend(validate_ratings(result, batch))
        results["batches"].append({
            "number": number,
            "ids": [pair["id"] for pair in batch],
            "time": started_at.isoformat(),
            "seconds": seconds,
            "usage": usage,
        })

        # Keep previous batches intact if a write fails.
        temporary_path = output_path.with_suffix(".tmp")
        data = json.dumps(results, ensure_ascii=False, indent=2)
        temporary_path.write_text(data + "\n", encoding="utf-8")
        temporary_path.replace(output_path)
        print(f"Saved {len(results['pairs'])}/{len(pairs)} ratings ({seconds:.1f} s)", flush=True)
    return results


def main():
    parser = prepare.create_parser()
    parser.description = "Rate survey answer pairs using Codex CLI with ChatGPT login."
    parser.add_argument("--model", help=f"Defaults to {FULL_MODEL} for all and {PILOT_MODEL} for pilot splits")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh"], default=REASONING_EFFORT)
    args = prepare.parse_args(parser)
    if args.model is None:
        args.model = FULL_MODEL if args.split == "all" else PILOT_MODEL

    rubric, pairs = prepare.load_pairs(args.split)
    run_experiment(rubric, pairs, **vars(args))


if __name__ == "__main__":
    main()
