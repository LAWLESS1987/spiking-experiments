# Experiment 19 · Does one active channel identify one group?

**Retrospective analysis of training traces, 2026-12-16.** Prepared by Codex (AI).
The same paired volleys give different answers depending on how the reader assigns output channels to input groups.

The original measure asks whether the expected channel fired at least once in the 20 ms from the first input spike.
It counts a response even when another channel fires. Across 3,840 paired volleys, the count went from 3,170 to
3,543 (+373) under tighter timing. The original experiment's grades and decisions stand.

Here we also ask how often **only** the expected channel fired and it belonged to **only** the scheduled group.
Using each arm’s final assignment, the count rose from 2,966 to 3,008, with 498 gains and 456 losses.
For example, the [first pair](pairs.csv) has control mask 2 and treatment mask 6.
That means channel 1 fired alone in the control and channels 1 and 2 fired in the treatment.
Channel 1 was expected in both. This pair counts as a hit in each arm under the original measure
and a loss under the additional one.

## What changes with the assignment?

| Final assignment used | Control | Tighter timing | Gains | Losses | Net |
|---|---:|---:|---:|---:|---:|
| Each arm’s own | 2,966 | 3,008 | 498 | 456 | +42 |
| Control for both | 2,966 | 2,783 | 263 | 446 | −183 |
| Treatment for both | 2,569 | 3,008 | 594 | 155 | +439 |

Each row uses the same onset window. Each arm has 3,840 observations. A gain means only the treatment met
the additional criterion, a loss means only the control did. Both met it on 2,510 pairs under their own
assignments. The net of +42 includes a loss of 301 on seed 1 and a gain of 240 on seed 2.
Those two seed totals are net changes. Seed 1 had 9 gains and 310 losses. Seed 2 had 244 gains and 4 losses.

| Outcome using each arm’s own assignment | Control | Tighter timing |
|---|---:|---:|
| Q · Quiet | 464 | 103 |
| M · Multiple channels fired | 110 | 346 |
| X · Sole channel assigned to no group | 65 | 52 |
| W · Sole channel assigned elsewhere | 138 | 141 |
| H · Sole expected channel shared across groups | 97 | 190 |
| U · Sole expected channel unique to the scheduled group | 2,966 | 3,008 |

**Limits.** These comparisons depend on stable channel numbering within a seed. The two arms start with the
same weight matrices and group schedule. Their final assignments differ for seeds 1, 2 and 4.
We apply final assignments retrospectively, including to the earliest training volleys. Neither a real reader
nor a held-out transmission was tested. The results describe sensitivity to the scoring rule. They cannot
establish causation, learning improvement, generalization or communication performance.

## Reproduce and inspect

From the repository root, use Python 3.10 or later with the standard library.

```sh
python -I exp19_reader.py
python -I test_exp19_reader.py
python -I exp19_reader.py --save new-copy
```

The first command rebuilds the three tables in memory and compares them with their shipped copies after
normalizing CRLF to LF. The second runs the regression suite. The optional last command requires a fresh
directory and writes UTF-8 with LF line endings. The [reader](../../exp19_reader.py) pins the original
[weights and events](../../exp19_weights.npz) as raw bytes and [run log](../../exp19_out.txt) with
LF-normalized text. No simulation runs.

* [responses.csv](responses.csv) lists 16 seed and arm combinations. The original grade is copied.
  The reader checks the final assignments and both hit fractions against each printed row.
  Each group selects the channel with the largest sum of final noise and burst weights over its 20 inputs.
  This gives the same ordering as group means. The reader refuses ties, which do not occur in this replay.
  The original other-channel denominator counts distinct assigned channels except the expected one, per volley.
  Latencies, plasticity counters and grades were not recomputed.
* [pairs.csv](pairs.csv) has one row per seed and zero-based index. Both arms had the same group at
  each of the 480 positions per seed. A mask adds 1, 2 and 4 for active channels 0, 1 and 2 respectively.
  Repeated firing contributes once. Each two-letter code records the control outcome first and the treatment
  outcome second. The three mapping columns within a window follow the order of the first table above.
* [transitions.csv](transitions.csv) gives every transition count and both arms’ outcome counts by seed,
  window and assignment. The `all` rows pool the same eight seeds. Each window includes both endpoints.
  The registered onset window uses each arm’s own onset. The three exploratory windows in
  [the earlier analysis](../../exp19_posthoc.py) start 4 ms before the scheduled centre, 1 ms before it
  or at it, each lasting 20 ms. The centre is 0.05 seconds plus 0.25 seconds per index.
  All single-channel and fixed-assignment comparisons here are post hoc, including those using onset.
