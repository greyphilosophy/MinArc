"""Emit Lean witnesses for measured reconstruction menus (three blocks in CI)."""
import argparse
from dataclasses import replace
import random
from pathlib import Path

from .graph_codec import optimize, _blocks, _read_graph
from .reconstruction import verify


def vertices(mask):
    return [i for i in range(mask.bit_length()) if mask & (1 << i)]


def certificate(name, n, menu, plan):
    verify(n, menu, plan)
    actions = [f'⟨{a.target.bit_length()-1}, {vertices(a.needs)}, {a.price}, {i}⟩'
               for i, a in enumerate(menu)]
    print(f'namespace {name}')
    print(f'def menu : List (Action {n}) := [{", ".join(actions)}]')
    print(f'def plan : List (Action {n}) := [{", ".join(actions[i] for i in plan.order)}]')
    if plan.potentials:
        rows = [f'({vertices(mask)}, {v})' for mask, v in enumerate(plan.potentials)]
        print(f'def table : Table {n} := [{", ".join(rows)}]')
        rule = 'tableSound (table := table)'
    else:
        cuts = []
        for mask, amount in plan.cuts:
            first, *rest = vertices(mask)
            cuts.append(f'⟨{first}, {rest}, {amount}⟩')
        print(f'def cuts : List (Cut {n}) := [{", ".join(cuts)}]')
        rule = 'cutsSound (cuts := cuts)'
    print(f'example : cost plan = {plan.cost} := by decide +kernel')
    print(f'example : Optimal menu plan := by\n  apply {rule}\n  decide +kernel')
    print(f'end {name}')


def integer_plan(n, menu, certified):
    """Independent MILP witness, checked against the same exact lower bound.

    Action selectors are binary. Integer ranks need not be distinct for
    unrelated blocks. A chosen action strictly follows each of its parents.
    The solver status alone is never used as a certificate.
    """
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    m = len(menu)
    objective = [a.price for a in menu] + [0] * n
    rows, lower, upper = [], [], []
    for i in range(n):
        rows.append([int(a.target == 1 << i) for a in menu] + [0] * n)
        lower.append(1)
        upper.append(1)
    for j, a in enumerate(menu):
        for parent in vertices(a.needs):
            # rank(parent) - rank(target) + n * selected <= n - 1
            row = [0] * (m + n)
            row[m+parent], row[m+a.target.bit_length()-1], row[j] = 1, -1, n
            rows.append(row)
            lower.append(-np.inf)
            upper.append(n-1)
    result = milp(objective, integrality=1, bounds=Bounds(0, [1]*m + [n-1]*n),
                  constraints=LinearConstraint(rows, lower, upper),
                  options={'mip_rel_gap': 0, 'time_limit': 30})
    if not result.success:
        raise RuntimeError(result.message)
    values = [round(v) for v in result.x]
    chosen = [j for j in range(m) if values[j]]
    chosen.sort(key=lambda j: values[m+menu[j].target.bit_length()-1])
    witness = replace(certified, order=tuple(chosen))
    verify(n, menu, witness)
    return witness


def emit(page, integer=False):
    if not 1 <= len(page) <= 65536:
        raise ValueError('expected one nonempty page')
    width = _blocks(len(page))[0]
    blocks = [page[i:i+width] for i in range(0, len(page), width)]
    menu, records, tree, plan = optimize(blocks)
    single = [a for a in menu if a.needs.bit_count() <= 1]
    if integer:
        tree = integer_plan(len(blocks), single, tree)
        plan = integer_plan(len(blocks), menu, plan)
    for outcome in (tree, plan):
        body = b''.join(records[i] for i in outcome.order)
        if (len(body) != outcome.cost or _read_graph(body, len(page)) != page):
            raise ValueError('measured record replay')
    print('import proofs.Reconstruction\nopen MinArc.Reconstruction')
    print('set_option maxHeartbeats 3000000')
    certificate('SingleParent', len(blocks), single, tree)
    certificate('AllParents', len(blocks), menu, plan)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('page', nargs='?', type=Path, help='raw, ≤64 KiB. Use small pages for kernel checks')
    parser.add_argument('--milp', action='store_true', help='use SciPy integer programming for the witness')
    args = parser.parse_args()
    if args.page:
        emit(args.page.read_bytes(), args.milp)
    else:
        rng = random.Random(55)
        x, y = rng.randbytes(128), rng.randbytes(128)
        emit(x + y + bytes(i ^ j for i, j in zip(x, y)), args.milp)
