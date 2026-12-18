# Qwen3-Embedding prompts

**Preliminary results.** On the original 52 comparisons, Qwen3-Embedding-4B improved from **23/52** without a prompt to **40/52** with either v8 or v10. Both variants passed all six additional controls but failed all six comparisons where similar wording favoured the opposite preference.

## Method

All answers were encoded independently using the same prefix, without the survey question. The runs used batches of 8, normalized embeddings and cosine similarity. The 8B model used mixed INT8 precision as in the [baseline](../qwen_embedding_baseline/README.md). The original baseline runs used an earlier research environment.

Each comparison starts with one answer (`anchor`) and two alternatives. The margin is `cosine(anchor, higher) − cosine(anchor, lower)`. A positive margin means the model ranked the expected answer higher. Another answer to the same question can still outrank both.

## Original 52 comparisons

The table shows correct rankings out of 52 across [preferences](../../data/preferences_v1.json) (24), [interests](../../data/interests_v1.json) (13) and [informal style](../../data/informal_style_v1.json) (15). All answers are synthetic.

| Variant | Prefix focus or format | 0.6B | 4B | 8B |
|---|---|---:|---:|---:|
| base | No prefix | 23 | 23 | 24 |
| v1 | General meaning, no trailing space | 29 | 29 | 30 |
| v1_with_space | General meaning, trailing space | 29 | 30 | 30 |
| v2 | Preferences, negation and role | 30 | 34 | 35 |
| v2_pl | Polish translation of v2 | 29 | 38 | **38** |
| v2_w_newline | Line break before `Query:` in v2 | 29 | 34 | 34 |
| v3 | Interests and attitudes | 24 | 24 | 29 |
| v4 | Contradictions and negation | 23 | 25 | 28 |
| v5 | Meaning over shared wording | 28 | 30 | 29 |
| v6 | Compatible interests | 23 | 29 | 30 |
| v7 | Only `Query:` and a space | 25 | 24 | 26 |
| v8 | Main choice vs alternatives | 33 | **40** | 36 |
| v9 | Attitude toward each option | 27 | 34 | 37 |
| v10 | Personal actions and roles | **34** | **40** | **38** |
| v11 | v5 with the v2 format | 30 | 34 | 30 |

- **Choice and role.** On 4B, v8 corrected six errors from v2 and kept every correct ranking, while v10 corrected nine and lost three. The median margin rose from **+0.026** with v2 to **+0.064** with v8 and **+0.063** with v10. All three still scored 0/3 on `first_meeting`.
- **Language.** Translating v2 into Polish improved the 4B and 8B totals by four and three respectively. The 0.6B total fell by one.
- **Formatting.** Adding a space after `Query:` in v1 changed three 4B decisions, for a net gain of one. Variants v3–v6 omit the `Instruct:` and `Query:` labels, so differences from v2 can reflect both wording and format.
- **Scores and rankings.** With `v1_with_space`, 8B cosine scores rose for 872 of 927 pairs compared with the baseline, yet the total improved by only six rankings. In `making_plans`, the margin for the paraphrase over the negation rose from **−0.097** to **+0.056**. The three nearest answers to “spacer? 🙋” shifted from board games and cooking to walking.

## Additional preference checks

[Six new scenarios](../../data/preferences_check_v1.json) each use the same anchor for two comparisons. In the **control**, the answer with similar wording agrees with the anchor. In the **hard comparison**, the answer with similar wording reverses the preference and competes against a paraphrase that preserves it.

All 45 model and prefix combinations, including the baseline, scored **6/6 on controls**. Only 4B with v11 scored **1/6** on the hard comparisons. Its one success was `quiet_study`. The other 44 combinations scored **0/6**. These runs reuse the same six scenarios.

For example, in `outing_order` the anchor proposes lunch before rollerblading. With v8, 4B scored the paraphrase that kept this order at **0.781** and the near-copy that reversed it at **0.954**. The resulting margin was **−0.173**.

The original 52 comparisons guided prompt selection. The additional checks suggest that the higher totals still depend heavily on wording. Evaluating the closest answers against pair ratings is the next step.

## Reproduce a run

By default, [run.py](run.py) uses `v2_w_newline` on all four datasets. Set `PROMPT` to the desired prefix and update `OUTPUT_FILE_NAME` to match, for example `f"{DATASET_ID}_prompt_v8.xlsx"`.

<details>
<summary>Exact Python prefixes from the recorded runs</summary>

```python
base = ""
v1 = "Instruct: Represent the meaning of this Polish survey response for comparison with other responses. Query:"
v1_with_space = "Instruct: Represent the meaning of this Polish survey response for comparison with other responses. Query: "
v2 = "Instruct: Represent what the respondent wants, avoids, or considers important in this Polish survey response. Preserve negation, priorities, and the respondent's role. Query: "
v2_pl = "Instruct: Reprezentuj to, czego respondent chce, czego unika lub co uważa za ważne w tej polskiej odpowiedzi ankietowej. Zachowaj negację, priorytety i rolę respondenta. Query: "
v2_w_newline = "Instruct: Represent what the respondent wants, avoids, or considers important in this Polish survey response. Preserve negation, priorities, and the respondent's role.\nQuery: "
v3 = "Represent the person's expressed interests, preferences and attitudes. "
v4 = "Represent the person's preferences, distinguishing agreement from contradiction and preserving the meaning of negation. "
v5 = "Represent the underlying meaning of the response rather than its surface wording, prioritizing shared preferences over lexical overlap. "
v6 = "Retrieve responses expressing compatible interests, expectations and social preferences. "
v7 = "Query: "
v8 = "Instruct: Represent the respondent's preferred choice in this Polish survey response. Distinguish their main preference from alternatives they mention, postpone, or reject. Query: "
v9 = "Instruct: Represent each activity or option in this Polish survey response together with the respondent's attitude toward it: wanting, accepting, avoiding, or rejecting it. Query: "
v10 = "Instruct: Represent what the respondent personally does, wants to do, or offers to do in this Polish survey response. Preserve their role in each activity and who benefits from it. Query: "
v11 = "Instruct: Represent the underlying meaning of the response rather than its surface wording, prioritizing shared preferences over lexical overlap. Query: "
```

</details>

Run from the repository root with the [research environment](../../README.md).

```sh
research/.venv/bin/python -m research.experiments.qwen_embedding_prompts.run
```

Each run writes one workbook per dataset to `results/` and overwrites matching filenames. The `run` sheet records the prefix and model settings. The `expected_rankings` sheet contains the margins for all three models. The `k_nearest` and `matrix` sheets cover the selected model, currently 8B.
