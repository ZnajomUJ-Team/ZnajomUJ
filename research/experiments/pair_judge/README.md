# Pair judge

The pilot compared agreement with reference grades and consistency across batch sizes.
The selected configuration uses **`gpt-6.1-sol` with high reasoning effort, the
Polish v2 prompt and batches of 100 pairs**. It requests grades without explanations.

**Automated rating requires Codex CLI and a ChatGPT account with Codex access.**
The CLI must be signed in through ChatGPT. Each batch starts a separate session
and counts toward the account's usage limits. `prepare.py` can preview batches
locally without Codex.

## Rate all pairs

Run from the repository root.

```sh
# Preview the first batch locally
python3 research/experiments/pair_judge/prepare.py --split all --batch 1

# Rate all 987 pairs in 10 calls
python3 research/experiments/pair_judge/run.py --split all
```

The full run uses the selected configuration by default. It pairs answers to each
question once, shuffles all pairs with seed 2137 and assigns IDs in that order.
The first nine batches contain 100 pairs each and the last contains 87.
The run scores all pairs from scratch, including the 50 pairs with base ratings
and the 100 pairs from the batch size test. Pilot grades stay out of the input.

Raw results stay local in `research/experiments/pair_judge/results/`, which Git
ignores. Each run starts from the first batch and creates a new file such as
`all_v2_DD-MM-YYYY_HH-MM-SS.json`. After each successful batch, the script saves
the ratings, answer texts, settings, timing and token usage to that file.

## Sample review

After the initial grades were compared with Sol's ratings and disagreements
were reviewed, the final grades matched Sol's on **45 of 47 pairs (95.7%)**.

The sample covers 47 pairs drawn uniformly without replacement from the 937
outside calibration and validation. Sampling uses seed 42 and ignores model
grades and uncertainty flags.

### Review a run

1. After rating all pairs, run `python3 research/experiments/pair_judge/review.py --prepare FILENAME`
   with the filename from your run in `results/`.
2. Open the sample at the path printed by the script. Fill in `grade` and
   `uncertain` using the [rating guidelines](../../pair_ratings/guidelines.md).
3. Run `python3 research/experiments/pair_judge/review.py` to compare your grades
   with the model's ratings.

## Reproducing the pilot

The default split is `calibration`. Both pilot splits default to
`--model gpt-6.1-terra --effort high --prompt v2 --batch-size 25`.

```sh
# Preview a batch locally without calling the model
python3 research/experiments/pair_judge/prepare.py

# Rate 17 calibration pairs
python3 research/experiments/pair_judge/run.py

# Rate 25 validation pairs in batches of 13 and 12
python3 research/experiments/pair_judge/run.py --split validation --batch-size 13
```

## Prompts and pilot

All variants use the [same rating scale](../../pair_ratings/guidelines.md).

| `--prompt`                 | Instruction                     |
| -------------------------- | ------------------------------- |
| [v1](prompts/v1.txt)       | Basic definitions in Polish     |
| [v2](prompts/v2.txt)       | Adds rules for borderline cases |
| [v3](prompts/v3.txt)       | Adds eight rated examples to v2 |
| [v2_en](prompts/v2_en.txt) | English version of v2           |

### Agreement with reference grades

Each variant used the same 17 [calibration pairs](../../pair_ratings/calibration.json),
excluding the eight examples in v3. Both calibration and [validation](../../pair_ratings/validation.json)
informed the rubric, so agreement on these pairs may overestimate performance on new data.
Each score counts exact grade matches in one call. A dash marks an untested combination.

| Model | Effort | Prompt | Reasons | Calibration (17) | Validation (25) |
|---|---|---|---|---:|---:|
| 6.1 Terra | high | v1 | no | 15 | — |
| 6.1 Terra | high | v2 | no | 16 | — |
| 6.1 Terra | high | v3 | no | 15 | — |
| 6.1 Terra | high | v2_en | no | 17 | — |
| 6.1 Terra | high | v2_en | yes | — | 21 |
| 6.1 Terra | high | v2 | yes | 16 | 22 |
| 6.2 Sol | low | v2 | yes | 16 | 23 |
| 6.2 Sol | high | v2 | yes | 17 | 24 |
| 6.1 Sol | high | v2 | yes | 17 | 24, then 23 |
| **6.1 Sol** | **high** | **v2** | **no** | **17** | **23** |

With explanations, 6.1 Sol high matched 23/25 validation grades across two batches of 13 and 12.
Neither requesting explanations nor switching to 6.2 Sol consistently improved agreement.
Without explanations, 6.1 Sol high matched 40/42 grades. Its two validation disagreements were
`p005` (reference 1, model −1) and `p013` (reference 1, model 2).

## Batch size test

```sh
python3 research/experiments/pair_judge/batch_test.py
```

The script runs GPT-6.1 Sol on `high` with the Polish v2 prompt and no explanations.
It uses the same 100 pairs in the same order for batch sizes 25, 50 and 100
(seven calls in total). The sample uses seed 2137 and includes 6–7 pairs per
question, excluding all 50 calibration and validation pairs.

| Pairs per call | Calls | Total input + output tokens | Total time |
|---:|---:|---:|---:|
| 25 | 4 | 61,313 | 94.8 s |
| 50 | 2 | 37,266 | 90.5 s |
| 100 | 1 | 25,194 | 89.7 s |

All three runs produced identical grades for 95 of 100 pairs. This measures consistency across batch
sizes. It does not establish how often the grades are correct. A single batch
of 100 used 59% fewer reported tokens than four batches of 25.

The five disagreements below allow more than one reasonable interpretation. For example,
the theatre answers share an interest but express opposite preferences about
performing and watching.

| Pair ID | Question | 25 | 50 | 100 |
|---|---|---:|---:|---:|
| p032 | theatre | −1 | 1 | 1 |
| p034 | language_exchange | 0 | 0 | 1 |
| p053 | contact_channel | −1 | 0 | 0 |
| p058 | theatre | −1 | 1 | 1 |
| p083 | evening_with_friends | 2 | 2 | 1 |
