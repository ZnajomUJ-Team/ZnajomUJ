# Qwen3-Embedding baseline

In the [first test](results/batch_size_8.xlsx), all three Qwen models ranked a hiking answer closest to the same sentence with “nie” added. The baseline experiment tested how often the models ranked a shared preference above similar wording across three synthetic datasets in Polish.

## Method

Each model encoded the answer text alone, with an empty prompt and a batch size of 8. The script normalized the embeddings and calculated cosine similarity for every pair of answers to the same question. The 0.6B and 4B models used their default precision. The 8B model used INT8 quantization except for the `gate_proj`, `up_proj` and `down_proj` projections in each block.

The three datasets contain 52 expected rankings. Each compares one answer with two alternatives. A ranking counts as correct when the alternative marked as closer scores higher than the other. Other answers to the question can still score above both.

| Dataset                                              | What it tests                                              | 0.6B      | 4B        | 8B (mixed precision) |
| ---------------------------------------------------- | ---------------------------------------------------------- | --------- | --------- | -------------------- |
| [Preferences](results/preferences_v1_res.xlsx)       | Planning, availability and choices about meeting people    | 12/24     | 10/24     | 10/24                |
| [Interests](results/interests_v1_res.xlsx)           | Short hobby names, descriptions and multiple interests     | 6/13      | 6/13      | 6/13                 |
| [Informal style](results/informal_style_v1_res.xlsx) | Slang, spelling and different ways to describe an activity | 5/15      | 7/15      | 8/15                 |
| **Total**                                            |                                                            | **23/52** | **23/52** | **24/52**            |

With two choices per comparison, random guessing would get 26 out of 52 right on average. The three configurations scored lower than that.

## What stood out

- **Shared wording sometimes outweighed opposite preferences.** In `making_plans`, the 8B model scored “Lubię mieć ustalony termin kilka dni wcześniej” and its negation at **0.805**. A differently worded answer in favour of planning ahead scored **0.707**. In `first_meeting`, two people mentioned the same café and concert but wanted to go to different places first. Their answers scored **0.841**, above an answer agreeing on a quiet place to talk (**0.572**).
- **Short answers sometimes clustered across topics.** For “spacer? 🙋”, the three nearest answers for 8B were “planszuwki”, “planszówki” and “wspólne gotowanko!!”. All three models ranked “planszówki” above a full sentence about going for a walk. Length may play a part, but this example also changes the wording and style. In another case, all three correctly linked a long story about a walk to a shorter answer about walking.
- **The models could pick up more than one interest.** One person wrote about reading crime novels in winter and going running when the days get longer. All three models ranked both reading crime novels and running above playing guitar. All three also ranked “łazimy po mieście bez celu” closer to the same phrase without Polish characters than to an answer about live music.

A high score alone is weak evidence that two people would choose the same activity. The rankings measure similarity of stated preferences and roles. People with complementary goals may also be a good match. For example, someone who wants to practise Spanish might benefit from meeting someone offering to teach it. The experiment included no feedback from actual participants.

Next, we want to try adding the survey question, a short instruction, and then both, keeping the model and rankings fixed. After that we can test a reranker that reads both answers together.

## Performance

On an RTX 5080, the 8B model with mixed INT8 precision and batch size 8 encoded 1,000 short answers to one question in **7.75 seconds**. Computing all pairwise cosine similarities on the CPU took another **8.48 milliseconds**. Both times are medians of three runs after warm-up. Loading the model took **15.09 seconds** once at startup. [Benchmark results](../embedding_performance/results/benchmark_20261201_005009_250409.xlsx)

Run the benchmark from the repository root with the research environment.

```sh
research/.venv/bin/python -m research.experiments.embedding_performance.run
```

## Reproduce the results

Follow the “Getting started” section in the [research README](../../README.md) to set up the environment. In [run.py](run.py), set `DATASET_ID` to `preferences_v1`, `interests_v1` or `informal_style_v1` and keep `BATCH_SIZES = [8]`. Run once per dataset from the repository root. The recorded runs used CUDA.

```sh
research/.venv/bin/python -m research.experiments.qwen_embedding_baseline.run
```

Each run writes `results/<DATASET_ID>_res.xlsx`. Running the same dataset again replaces that file. The `run` sheet records the model revisions and settings. In `expected_rankings`, a positive `difference` means the expected order held. The `k_nearest` and `matrix` sheets show the selected model, 8B in these runs.
