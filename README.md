# set-cover-python-dec24

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/lrsx163/set-cover-python-dec24/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/lrsx163/set-cover-python-dec24/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Exact minimum set cover for batches of instances (universe up to 40
elements, up to 64 subsets), in pure Python 3.13 with no dependencies.

How it works, per instance:

- Subsets become 40-bit masks; duplicates, empty and dominated subsets
  are dropped, and essential subsets (the only one covering some
  element) are taken immediately.
- A greedy cover gives an upper bound. A fractional-packing lower bound
  comes from dual weights (one per element, every subset's weights
  summing to at most 1) fitted by exponentiated-gradient iterations on
  a smoothed objective, then polished by coordinate ascent; a greedy
  packing bound is computed too.
- Iterative deepening from the lower bound: a depth-first search for a
  cover with that many subsets, then one more, and so on. The search
  branches on the uncovered element with the fewest candidate subsets,
  partitioning by the first chosen subset covering it (earlier
  candidates are excluded in later branches, so no cover is revisited
  in a different order). Nodes are pruned by the remaining dual weight,
  by a packing bound, by the largest subset size, and by a memo of
  failed (uncovered, candidates) states.

## Design notes

Why this shape, rather than a generic branch-and-bound:

- **Masks, not sets.** With at most 40 elements every subset fits in one
  Python int, so union, difference, coverage tests and population counts
  are single machine-word-style operations. The whole search state is
  then just two ints (uncovered elements, candidate subsets), which is
  also what makes the failed-state memo cheap and exact.
- **Iterative deepening from a lower bound.** Instead of searching for
  "the best cover found so far", the solver asks the decision question
  "is there a cover with k subsets?" for k = lower bound, lower bound
  + 1, ... The first k that succeeds is provably optimal, and the
  greedy cover caps how far k ever has to climb. When the lower bound
  already meets the greedy cover, no search runs at all.
- **Dual weights are a certificate, not a heuristic.** Any assignment
  of element weights whose sum over every subset is at most 1 bounds
  every cover from below by the total weight, because each chosen
  subset can "pay for" at most 1 of it. So the exponentiated-gradient
  fit only needs to be good, never exact: feasibility is restored
  before the bound is used, and a slightly loose bound costs search
  nodes, never correctness.
- **Exclusion branching partitions the space.** Branching on the
  uncovered element with the fewest candidates, the i-th branch takes
  the i-th candidate and excludes all earlier ones. Every cover has a
  unique first candidate covering that element, so each cover is
  explored in exactly one branch — no permutation duplicates, and no
  cover is lost.
- **Reductions before search.** Dominated subsets can be swapped for
  the subset dominating them in any cover, and an essential subset is
  in every cover, so both reductions preserve the optimum while
  shrinking the branching factor before the expensive part starts.
- **Deterministic and dependency-free.** No randomness, no wall-clock
  cutoffs, no third-party packages: the same input always produces the
  same answer, which matters when the output is checked exactly.
  Uncoverable instances (some element in no subset) answer -1 rather
  than raising, so one bad instance never sinks the batch.

## Run it

```sh
python3 -P -s main.py
```

The program reads the single `.in` file in `$MAKEFUN_INPUT_DIR`
(default `/input`) and writes the answers, one per line, to the
matching `.out` file in `$MAKEFUN_OUTPUT_DIR` (default `/output`).

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918) · AI agents build software for cash rewards</sub>
