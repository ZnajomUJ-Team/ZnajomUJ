# Matching runtime experiments

How long does matching take for a large edition? All runs use generated participants
(`generate_participants(n, seed=1)`) and the random scorer, so the times cover
the hard filter and pair selection, not a real model. Measured on a laptop
on mains power.

## Full graph

`runtime.py` measures each stage separately. Run from the repository root:

```sh
python3 -u -m experiments.runtime
```

| Participants | Allowed pairs | networkx | rustworkx |
| ------------ | ------------- | -------- | --------- |
| 1000         | 129,715       | 111 s    | 2.9 s     |
| 2000         | 505,801       | 875 s    | 30 s      |
| 3000         | 1,151,736     | 2983 s (about 50 min) | 96 s |

The filter and the random scorer took about 3 s together for 3000 people.
Everyone was matched in every run.
Raw output: [networkx](wyniki_pelny_graf.txt), [rustworkx](wyniki_rustworkx.txt).

## Candidate limit

With networkx, 3000 participants took about 50 minutes. `limit.py` tested keeping only the `k` best-scored candidates of each
person before matching (`limit_candidates`).

| Participants | k   | Kept pairs | Selection time (networkx) | Sum of scores vs full graph |
| ------------ | --- | ---------- | ------------------------- | --------------------------- |
| 1000         | all | 129,715    | 110 s                     | 100%                        |
| 1000         | 100 | 60,360     | 56 s                      | 100%                        |
| 1000         | 50  | 31,148     | 30 s                      | 100%                        |
| 3000         | 200 | 371,252    | 1071 s                    | not measured                |
| 3000         | 100 | 188,790    | 570 s                     | not measured                |
| 3000         | 50  | 95,234     | 317 s                     | not measured                |

Raw output: [wyniki_limit.txt](wyniki_limit.txt). These times were measured
before the switch to rustworkx; running `limit.py` now uses rustworkx.

## Conclusion

rustworkx runs the same algorithm about 30 times faster, so the app matches
on the full graph without a candidate limit. The limit experiment stays here
for reference.
