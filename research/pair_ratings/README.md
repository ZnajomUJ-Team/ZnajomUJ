# Pair ratings

The [rating guidelines](guidelines.md) define how to compare two answers to the
same survey question. The grades measure similarity of stated preferences,
activities and goals. They do not predict whether two people will get along.
Borderline cases can support several reasonable grades. Interpret small differences
between models cautiously when they depend on just a few such pairs.

- [Calibration](calibration.json) contains 25 agreed grades, including eight examples used in prompt v3.
- [Validation](validation.json) contains 25 more agreed grades. Both sets helped refine the guidelines.

To match a pair to the [survey data](../data/), use `dataset`, `question_id` and
the two answer IDs in either order. The JSON files also include the original
texts for review. IDs such as `p005` are local to a judge run.

The [pair judge experiment](../experiments/pair_judge/README.md) stores raw model
ratings separately. The full reference set is still in progress.
