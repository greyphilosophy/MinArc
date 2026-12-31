"""A finite inventory with empirical priorities and exact, local certificates."""

from itertools import combinations_with_replacement

LAGS = (1, 2, 3, 4, 8, 16, 32, 64, 128, 216)
# Width 216 was discovered in PR 125. It gets no file-specific rule.
PLANS = (
    ((0, 0),)
    + tuple((w, 0) for w in LAGS)
    + tuple(combinations_with_replacement(LAGS, 2))
)


def choose(prices):
    return min(range(len(prices)), key=prices.__getitem__)


def feature(data):
    # Low-cardinality, content-derived bins. Never use file names or offsets.
    sample = data[:4096]
    repeat = sum(x == y for x, y in zip(sample, sample[1:]))
    return str(
        min(7, len(set(sample)) // 32) * 4 + min(3, 4 * repeat // max(1, len(sample)))
    )


def schedule(memory, key, explore=2):
    """Rank by mean savings including the interaction beyond the better parent."""
    if not 0 <= explore <= len(PLANS) - 1:
        raise ValueError("invalid exploration budget")
    rows = memory.get(key, {})

    def rank(i):
        n, gain, bonus = rows.get(str(i), (0, 0, 0))
        return (gain + bonus) / max(n, 1)

    candidates = list(range(1, len(PLANS)))
    leaders = sorted(candidates, key=lambda i: -rank(i))[:3]
    rest = [i for i in candidates if i not in leaders]
    samples = sorted(rest, key=lambda i: rows.get(str(i), (0,))[0])[:explore]
    order = [0, *leaders, *samples]
    # Evaluate both parents of each selected composition, even losing ones.
    for i in order.copy():
        for w in PLANS[i]:
            parent = PLANS.index((w, 0))
            if parent not in order:
                order.append(parent)
    return order, samples


def learn(memory, key, sizes):
    rows = memory.setdefault(key, {})
    for i, cost in sizes.items():
        a, b = PLANS[i]
        bonus = 0
        if b:
            bonus = max(0, min(sizes[PLANS.index((w, 0))] for w in (a, b)) - cost)
        n, g, c = rows.get(str(i), (0, 0, 0))
        rows[str(i)] = [n + 1, g + sizes[0] - cost, c + bonus]


def certificate(base, reader, parts, blocks=None):
    """A strict win for this packet iff its net savings exceed zero."""
    charge = reader + 4 + 2 * (len(parts) if blocks is None else blocks)
    saving = base - sum(parts)
    return dict(
        fixed=charge, available=saving, margin=saving - charge, applies=saving > charge
    )
