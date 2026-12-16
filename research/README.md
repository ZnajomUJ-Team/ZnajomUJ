# ZnajomUJ research

This directory contains experiments on how to score survey answers for participant matching and how long those calculations take.

## Getting started

The research environment is separate from the Django app and uses Python 3.13. Run these commands from the repository root.

```sh
python3.13 -m venv research/.venv
research/.venv/bin/python -m pip install -r research/requirements.txt
```

## Directory layout

- [`data/`](data/) contains experiment inputs.
- [`pair_ratings/`](pair_ratings/README.md) contains the shared rating guidelines and reference set for pairs of answers.
- [`experiments/`](experiments/) contains the experiment scripts and results.
- [`tools/`](tools/) contains shared helpers for loading, validating and exporting data.

## Experiments

1. [Qwen3-Embedding baseline](experiments/qwen_embedding_baseline/README.md) – tests whether Polish survey answers that express the same preference score higher than answers that share wording or a topic.
2. [Embedding performance benchmark results](experiments/embedding_performance/results/benchmark_20261201_005009_250409.xlsx) – encoding and comparison times for 100, 500 and 1,000 participants answering one question.
3. [Qwen3-Embedding prompts](experiments/qwen_embedding_prompts/README.md) – compares how instructions affect answer rankings.
4. [Pair judge](experiments/pair_judge/README.md) – compares model ratings with the base ratings and tests consistency across batch sizes.

