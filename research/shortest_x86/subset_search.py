"""Subset accounting for both gain experiments and complete image prices."""

from itertools import combinations


def universe(width):
    if type(width) is not int or width < 0:
        raise ValueError('invalid switch count')
    return range(1 << width)


def pruning(gain, width):
    """Complete gain table. Preserve the historical edge order and tie break."""
    domain = universe(width)
    if len(gain) != len(domain):
        raise ValueError('incomplete gain table')
    edges, keep = [], []
    for mask in domain:
        for i in range(width):
            if mask & (1 << i):
                edges.append([mask, i, gain[mask] - gain[mask ^ (1 << i)]])
        # Iterate only submasks, including zero. The tie key is total.
        best = sub = mask
        while sub:
            sub = (sub - 1) & mask
            best = min(best, sub, key=lambda i: (-gain[i], i.bit_count(), i))
        keep.append(best)
    return dict(edges=edges, keep=keep)


def frontier(prices, width):
    """Compare matched prices. Singleton estimates schedule but never exclude."""
    domain = universe(width)
    if any(
        type(k) is not int or k not in domain or type(v) is not int or v < 0
        for k, v in prices.items()
    ):
        raise ValueError('invalid mask or price')
    bits = [1 << i for i in range(width)]
    missing = [m for m in domain if m not in prices]
    # Pair deviations from additivity can reprioritize triples and larger
    # subsets. Missing evidence contributes no adjustment, never a cutoff.
    bonuses = {
        (a, b): prices[a] + prices[b] - prices[0] - prices[a | b]
        for a, b in combinations(bits, 2)
        if all(m in prices for m in (0, a, b, a | b))
    }

    def priority(m):
        estimate = sum(prices.get(b, 0) for b in bits if b & m)
        estimate -= sum(v for (a, b), v in bonuses.items() if a & m and b & m)
        return (m.bit_count(), estimate, m)

    missing.sort(key=priority)
    interactions = []
    for base in sorted(prices):
        for a, b in combinations([b for b in bits if not b & base], 2):
            if all(k in prices for k in (base | a, base | b, base | a | b)):
                old, left, right, both = (
                    prices[k] for k in (base, base | a, base | b, base | a | b)
                )
                interactions.append(
                    dict(
                        base=base,
                        a=a,
                        b=b,
                        interaction=left + right - old - both,
                        saved=old - both,
                        rescued=min(left, right) >= old > both,
                    )
                )
    report = dict(pending=missing, complete=not missing, interactions=interactions)
    if not missing:
        report.update(pruning([-prices[i] for i in domain], width))
    return report
