# Pair ratings

The [rating guidelines](guidelines.md) define how to compare two answers to the
same survey question. The grades measure similarity of stated preferences,
activities and goals. They do not predict whether two people will get along.
Borderline cases can support several reasonable grades. Interpret small differences
between models cautiously when they depend on just a few such pairs.

## Reference set

The four files cover all 987 unordered pairs of answers to the same question.
Use them to evaluate embeddings, rerankers and other methods for scoring answer similarity.

| Dataset | Pairs |
|---|---:|
| [Preferences](reference/preferences_v1.json) | 224 |
| [Interests](reference/interests_v1.json) | 378 |
| [Informal style](reference/informal_style_v1.json) | 325 |
| [Additional preference checks](reference/preferences_check_v1.json) | 60 |

Each file records the dataset, rubric, judge model and prompt version.
`questions` maps each question ID to a list of pairs. Within a question,
`a` and `b` identify answers in the matching [survey dataset](../data/).
Each pair appears once in dataset order. The grade applies in both directions.

```json
{"a": "a1", "b": "a2", "grade": -1}
```

Omitted fields default to `source: "llm"`, `uncertain: false` and `tag: null`.
The `different_role` tag marks complementary roles with grade 0.

| Grade source | Pairs | Meaning |
|---|---:|---|
| `llm` | 890 | Model grade without further review |
| `base` | 50 | Base ratings from [calibration](calibration.json) and [validation](validation.json) |
| `review` | 47 | Final grades from the [sample review](../experiments/pair_judge/README.md#sample-review) |

The source records the stage that supplied the final grade, even if the grade stayed the same.
For reviewed pairs, the review supplies the uncertainty flag and the model supplies
any role tag if the final grade is 0.

## Rebuild

After [rating all pairs and reviewing the sample](../experiments/pair_judge/README.md),
run `python3 research/experiments/pair_judge/build_reference.py` from the repository
root. The script uses the run selected by the review sample and replaces the four
reference files. Only rebuilding requires those local inputs.
