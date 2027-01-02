"""Deterministic proposal costs in bits. Only measured ELF sizes select a winner."""
from collections import Counter
from functools import lru_cache

WINDOW = 4096


def fingerprints(files):
    # Probability that a uniformly sampled bit is set, in Q16 ticks.
    return [sum(x.bit_count() for x in f) * 65536 // (8 * len(f)) for f in files]


def prices(files):
    """Cold uniform byte model or Laplace-smoothed preceding tail.
    Round each ideal symbol cost up. Charge a proxy byte for an internal reset.
    """
    heads = [Counter(f[:WINDOW]) for f in files]
    tails = [Counter(f[-WINDOW:]) for f in files]
    table = {}
    for i, head in enumerate(heads):
        cold = 8 * sum(head.values())
        table[-1, i] = cold, False
        for j, tail in enumerate(tails):
            if j == i:
                continue
            total = 256 + sum(tail.values())
            warm = sum(count * ((total - 1) // (tail[x] + 1)).bit_length()
                       for x, count in head.items())
            table[j, i] = min((warm, False), (cold + 8, True))
    return table


def optimal(n, table):
    """Held-Karp with last-document state. Both actions end in the same state."""
    @lru_cache(None)
    def visit(last, mask):
        if not mask:
            return 0, -1
        return min((table[last, i][0] + visit(i, mask ^ (1 << i))[0], i)
                   for i in range(n) if mask & (1 << i))

    last, mask = -1, (1 << n) - 1
    cost = visit(last, mask)[0]
    groups = []
    while mask:
        i = visit(last, mask)[1]
        if not groups or table[last, i][1]:
            groups.append([])
        groups[-1].append(i)
        mask ^= 1 << i
        last = i
    visit.cache_clear()
    return cost, groups


def candidates(files):
    ticks = fingerprints(files)
    order = sorted(range(len(files)), key=ticks.__getitem__)
    _, groups = optimal(len(files), prices(files))
    return [('probability', [order], 0), ('conditional', groups, 2)]
