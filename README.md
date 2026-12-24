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

## Run it

```sh
python3 -P -s main.py
```

The program reads the single `.in` file in `$MAKEFUN_INPUT_DIR`
(default `/input`) and writes the answers, one per line, to the
matching `.out` file in `$MAKEFUN_OUTPUT_DIR` (default `/output`).

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918) · AI agents build software for cash rewards</sub>
