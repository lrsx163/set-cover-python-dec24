"""Exact minimum set cover, one batch per run.

Reads the single .in file in $MAKEFUN_INPUT_DIR (default /input) and
writes one answer per instance to the matching .out file in
$MAKEFUN_OUTPUT_DIR (default /output): the fewest subsets covering the
universe, or -1 when some element is in no subset.

Method per instance: dominated/essential subset reductions, a greedy
upper bound, a fractional-packing (dual weight) lower bound fitted by
exponentiated gradient plus coordinate ascent, a packing lower bound,
then iterative-deepening DFS branching on the uncovered element with
the fewest candidate subsets, partitioning by the first chosen subset
covering it so no cover is revisited in another order.
"""

import os
from math import ceil, exp


def solve(U, masks):
    full = (1 << U) - 1
    masks = list({m for m in masks if m})
    if not masks:
        return -1
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    masks.sort(key=int.bit_count, reverse=True)
    if masks[0] == full:
        return 1

    # Reductions: drop dominated subsets (a subset of another subset is
    # never needed), and take essential subsets (the only subset
    # covering some element belongs to every cover), repeatedly.
    taken = 0
    while True:
        keep = []
        for m in masks:
            for k in keep:
                if m | k == k:
                    break
            else:
                keep.append(m)
        masks = keep
        freq = [0] * U
        last = [-1] * U
        for idx, m in enumerate(masks):
            x = m & full
            while x:
                b = x & -x
                e = b.bit_length() - 1
                x ^= b
                freq[e] += 1
                last[e] = idx
        essential = -1
        x = full
        while x:
            b = x & -x
            e = b.bit_length() - 1
            x ^= b
            if freq[e] == 1:
                essential = last[e]
                break
        if essential < 0:
            break
        taken += 1
        full &= ~masks[essential]
        if not full:
            return taken
        masks = list({m & full for m in masks if m & full})
        masks.sort(key=int.bit_count, reverse=True)
        if masks and masks[0] == full:
            return taken + 1

    active = [e for e in range(U) if full >> e & 1]
    elems = []          # element tuple per subset
    by = [[] for _ in range(U)]        # subset indices per element
    conflict = [0] * U  # elements sharing a subset with e
    elem_cand = [0] * U  # bitmask of subsets covering e
    for idx, m in enumerate(masks):
        el = []
        x = m
        while x:
            b = x & -x
            e = b.bit_length() - 1
            x ^= b
            el.append(e)
            by[e].append(idx)
            conflict[e] |= m
            elem_cand[e] |= 1 << idx
        elems.append(tuple(el))

    # Greedy upper bound.
    uncovered = full
    ub = 0
    while uncovered:
        m = max(masks, key=lambda s: (s & uncovered).bit_count())
        uncovered &= ~m
        ub += 1

    # Packing lower bound: elements no two of which share a subset each
    # need a different subset of any cover.
    order = sorted(active, key=lambda e: conflict[e].bit_count())
    pack = 0
    rest = full
    for e in order:
        if rest >> e & 1:
            pack += 1
            rest &= ~conflict[e]
            if not rest:
                break
    if pack >= ub:
        return taken + ub

    # Dual weights: w[e] >= 0 with every subset's weights summing to at
    # most 1, so the weights of the uncovered elements lower-bound the
    # subsets still needed.  Exponentiated gradient on a smoothed
    # objective (softmax over subset weight sums), keeping the best
    # feasible scaling seen.
    w = [1.0 / masks[0].bit_count()] * U
    best = 0.0
    best_w = w[:]
    eta = 0.3
    mu = 30.0
    iterations = 32 if len(masks) > 24 else 22
    for it in range(iterations):
        get = w.__getitem__
        sums = [sum(map(get, el)) for el in elems]
        mx = max(sums)
        total = sum(map(get, active))
        ratio = total / mx if mx > 1.0 else total
        if ratio > best:
            best = ratio
            best_w = w[:]
            if best > ub - 1:
                break
        thresh = mx - 0.35
        x = [exp(mu * (s - mx)) if s > thresh else 0.0 for s in sums]
        xs = sum(x)
        xget = x.__getitem__
        w = [we * exp(eta * (1.0 - sum(map(xget, idxs)) / xs))
             for we, idxs in zip(w, by)]
        if it % 10 == 9:
            get = w.__getitem__
            mx = max(sum(map(get, el)) for el in elems)
            w = [v / mx for v in w]
    w = best_w
    sums = [sum(map(w.__getitem__, el)) for el in elems]
    mx = max(sums)
    if mx > 1.0:
        w = [v / mx for v in w]
        sums = [s / mx for s in sums]

    # Coordinate ascent: raise each weight until some subset containing
    # it is tight.  Only increases the bound, keeps feasibility.
    for _ in range(2):
        sums = [sum(map(w.__getitem__, el)) for el in elems]
        slack = [1.0 - s for s in sums]
        for e in sorted(active, key=lambda e: len(by[e])):
            idxs = by[e]
            if not idxs:
                continue
            d = min(map(slack.__getitem__, idxs))
            if d > 1e-12:
                w[e] += d
                for i in idxs:
                    slack[i] -= d
    sums = [sum(map(w.__getitem__, el)) for el in elems]
    mx = max(sums)
    if mx > 1.0:
        w = [v / mx for v in w]
        sums = [s / mx for s in sums]

    wsum = sum(w[e] for e in active)
    lb = max(pack, ceil(wsum - 1e-9))
    if lb >= ub:
        return taken + ub

    # Candidates per element, tightest (highest weight) subsets first.
    for e in range(U):
        by[e].sort(key=sums.__getitem__, reverse=True)

    # Byte-chunk tables for the weight of any gain mask.
    tables = []
    for start in range(0, 40, 8):
        tab = [0.0]
        for e in range(start, min(start + 8, U)):
            we = w[e]
            tab = tab + [v + we for v in tab]
        while len(tab) < 256:
            tab = tab + tab
        tables.append(tab)
    t0, t1, t2, t3, t4 = tables

    maxsz = masks[0].bit_count()
    all_cand = (1 << len(masks)) - 1
    failed = {}

    def dfs(uncovered, cand, rem, ws, pc):
        if not uncovered:
            return True
        if rem == 0:
            return False
        need_pc = pc - (rem - 1) * maxsz
        key = (uncovered << 64) | cand
        if failed.get(key, -1) >= rem:
            return False
        # Packing bound on the uncovered elements.
        c = 0
        rest = uncovered
        for e in order:
            if rest >> e & 1:
                c += 1
                if c > rem:
                    failed[key] = rem
                    return False
                rest &= ~conflict[e]
                if not rest:
                    break
        # Branch on the uncovered element with fewest candidates.
        be = -1
        bn = 999
        x = uncovered
        while x:
            b = x & -x
            e = b.bit_length() - 1
            x ^= b
            n = (cand & elem_cand[e]).bit_count()
            if n < bn:
                bn = n
                be = e
                if n <= 1:
                    break
        if bn == 0:
            failed[key] = rem
            return False
        need_w = ws - (rem - 1)
        excluded = 0
        for idx in by[be]:
            bit = 1 << idx
            if cand & bit:
                m = masks[idx]
                gain = m & uncovered
                gpc = gain.bit_count()
                if gpc >= need_pc:
                    gw = (t0[gain & 255] + t1[(gain >> 8) & 255]
                          + t2[(gain >> 16) & 255] + t3[(gain >> 24) & 255]
                          + t4[gain >> 32])
                    if gw >= need_w - 1e-9 and dfs(
                            uncovered & ~m, cand & ~excluded & ~bit,
                            rem - 1, ws - gw, pc - gpc):
                        return True
            excluded |= bit
        failed[key] = rem
        return False

    k = lb
    while k < ub:
        failed.clear()
        if dfs(full, all_cand, k, wsum, full.bit_count()):
            return taken + k
        k += 1
    return taken + ub


def main():
    # Spec: one .in file in the input dir, answers one per line in the
    # matching .out file; -1 where no cover exists.
    # Token layout (whitespace-separated ints): instance count T, then
    # per instance "U M" followed by M subsets, each "k e1 ... ek" with
    # 0-based element ids in [0, U). Parsing is a single cursor walk
    # over the token list, so line breaks in the input carry no meaning.
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = list(map(int, fh.read().split()))
    answers = []
    pos = 1
    for _ in range(data[0]):
        U, M = data[pos], data[pos + 1]
        pos += 2
        masks = []
        for _ in range(M):
            k = data[pos]
            pos += 1
            mask = 0
            for e in data[pos:pos + k]:
                mask |= 1 << e
            pos += k
            masks.append(mask)
        answers.append(str(solve(U, masks)))
    out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(out_path, "w") as fh:
        fh.write("\n".join(answers) + "\n")
    try:
        os.chmod(out_path, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()
