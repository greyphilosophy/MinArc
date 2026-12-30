"""Exact reconstruction schedules for a finite menu of additive records.

Nodes are bits. A record produces one bit and requires zero, one or two
previously recovered bits. Mask zero stands for the virtual root. A plan
stores indices into the caller's menu, in executable (not file) order.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Action:
    target: int  # one-hot
    needs: int
    price: int   # complete record, including exception data and references


@dataclass(frozen=True)
class Plan:
    order: tuple[int, ...]
    cost: int
    cuts: tuple[tuple[int, int], ...] = ()
    potentials: tuple[int, ...] = ()


def _validate(n, menu):
    if not 1 <= n <= 12:
        raise ValueError("expected 1..12 blocks")
    roots = 0
    for a in menu:
        if not (0 < a.target < 1 << n and a.target.bit_count() == 1
                and 0 <= a.needs < 1 << n and a.needs.bit_count() <= 2
                and not a.target & a.needs and a.price >= 0):
            raise ValueError("invalid reconstruction action")
        if not a.needs:
            roots |= a.target
    if roots != (1 << n) - 1:
        raise ValueError("need an independent option for every block")


def verify(n, menu, plan):
    """Check feasibility and a matching lower bound against the original menu."""
    _validate(n, menu)
    full = (1 << n) - 1
    ready = cost = 0
    for i in plan.order:
        if not 0 <= i < len(menu):
            raise ValueError("bad record index")
        a = menu[i]
        if a.target & ready or a.needs & ~ready:
            raise ValueError("duplicate or unavailable dependency")
        ready |= a.target
        cost += a.price
    if ready != full or cost != plan.cost:
        raise ValueError("incomplete or mispriced plan")
    if plan.potentials:
        p = plan.potentials
        if (plan.cuts or len(p) != full + 1 or p[0] != 0 or p[-1] != cost
                or min(p) < 0):
            raise ValueError("bad Bellman endpoints")
        for a in menu:
            # All contexts containing the parents and missing the target.
            free = full ^ (a.needs | a.target)
            subset = free
            while True:
                s = subset | a.needs
                if p[s | a.target] > p[s] + a.price:
                    raise ValueError("invalid Bellman inequality")
                if not subset:
                    break
                subset = (subset - 1) & free
    else:
        if (any(not 0 < mask <= full or toll < 0 for mask, toll in plan.cuts)
                or sum(toll for _, toll in plan.cuts) != cost):
            raise ValueError("invalid cut total")
        for a in menu:
            # The first action entering a nonempty cut has all parents outside.
            debit = sum(toll for mask, toll in plan.cuts
                        if mask & a.target and not mask & a.needs)
            if debit > a.price:
                raise ValueError("overcharged action")


def arborescence(n, menu):
    """Chu–Liu/Edmonds with directed cut prices. One parent at most."""
    _validate(n, menu)
    if any(a.needs.bit_count() > 1 for a in menu):
        raise ValueError("an arborescence cannot use multi-parent actions")
    tolls = []

    def solve(nodes, edges):
        # Keep original record ids throughout contraction. Subtract the
        # minimum incoming cost at each node, recording a dual variable.
        incoming = {}
        for price, i, src, dst in edges:
            if dst not in incoming or (price, i) < incoming[dst][:2]:
                incoming[dst] = (price, i, src)
        for v in nodes:
            if incoming[v][0]:
                tolls.append((v, incoming[v][0]))
        for start in nodes:
            path = {}
            v = start
            while v and v not in path:
                path[v] = len(path)
                v = incoming[v][2]
            if v:
                break
        else:
            return [incoming[t][1] for t in nodes]
        cycle = list(path)[path[v]:]
        merged = sum(cycle)  # masks are pairwise disjoint
        new_nodes = [t for t in nodes if not t & merged] + [merged]
        reduced = []
        for price, i, src, dst in edges:
            u = merged if src & merged else src
            w = merged if dst & merged else dst
            if u != w:
                reduced.append((price - incoming[dst][0], i, u, w))
        chosen = solve(new_nodes, reduced)
        # Exactly one selected edge enters the contracted node. Break
        # the cycle there and restore the other zero-reduced-cost edges.
        entry = next(menu[i].target for i in chosen if menu[i].target & merged)
        return chosen + [incoming[t][1] for t in cycle if not t & entry]

    indices = solve([1 << i for i in range(n)],
                    [(a.price, i, a.needs, a.target) for i, a in enumerate(menu)])
    ready = 0
    order = []
    while indices:
        i = next(i for i in indices if not menu[i].needs & ~ready)
        indices.remove(i)
        order.append(i)
        ready |= menu[i].target
    plan = Plan(tuple(order), sum(menu[i].price for i in order), tuple(tolls))
    verify(n, menu, plan)
    return plan


def bounded(n, menu):
    """Exact subset DP. Future choices depend only on the reconstructed set."""
    _validate(n, menu)
    size = 1 << n
    best = [None] * size
    last = [None] * size
    best[0] = 0
    for s in range(size - 1):
        for i, a in enumerate(menu):
            if a.target & s or a.needs & ~s:
                continue
            t = s | a.target
            price = best[s] + a.price
            if best[t] is None or price < best[t]:
                best[t], last[t] = price, i
    s = size - 1
    order = []
    while s:
        i = last[s]
        order.append(i)
        s ^= menu[i].target
    plan = Plan(tuple(reversed(order)), best[-1], potentials=tuple(best))
    verify(n, menu, plan)
    return plan
