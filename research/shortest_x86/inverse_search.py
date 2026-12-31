"""Exact bidirectional synthesis in tiny64's straight-line sublanguage.

A state is (number of target bytes emitted, AL). Flags, pointer values
outside the fresh output region and the final AL are unobserved. No code
is executed natively. See InverseSearch.lean for the cost and meet proofs.
"""
import time

from search import INC, DEC, MOV, STORE, RET, replay


def edges(target, state, backward):
    """Predecessors include every possible AL overwritten by an immediate."""
    i, a = state
    if backward:
        if i and a == target[i-1]:
            yield (i-1, a), STORE
        yield (i, (a-1) & 255), INC
        yield (i, (a+1) & 255), DEC
        for prev in range(256):
            yield (i, prev), MOV[a]
    else:
        if i < len(target) and a == target[i]:
            yield (i+1, a), STORE
        yield (i, (a+1) & 255), INC
        yield (i, (a-1) & 255), DEC
        for new in range(256):
            yield (i, new), MOV[new]


def solve(target, byte_limit=None, step_limit=None):
    """Decide bounded existence and return a shortest witness whenever feasible."""
    if not isinstance(target, bytes):
        raise TypeError('target must be bytes')
    for bound in (byte_limit, step_limit):
        if bound is not None and (type(bound) is not int or bound < 0):
            raise ValueError('limits must be nonnegative integers')
    n = len(target)
    changes = [0]
    last = 0
    for x in target:
        changes.append(changes[-1] + (x != last))
        last = x
    updates = changes[-1]
    steps = n + updates
    size = n + 2*updates + 1
    result = dict(profile='tiny64-straight-v1', output_bytes=n,
                  byte_limit=byte_limit, step_limit=step_limit, al_changes=updates,
                  min_bytes=size, min_steps=steps+1)
    if ((byte_limit is not None and size > byte_limit)
            or (step_limit is not None and steps+1 > step_limit)):
        return dict(result, reachable=False)

    def prefix(i, a):
        # Reach the target prefix, then restore the prescribed AL if necessary.
        return i + changes[i] + (a != (target[i-1] if i else 0))

    def suffix(i, a):
        if i == n:
            return 0
        return n-i + updates - changes[i+1] + (a != target[i])

    stats = dict(edges=0, pruned=0, merged=0)
    def expand(front, depth, reverse):
        remaining = prefix if reverse else suffix
        for d in range(1, depth+1):
            next_layer = {}
            for state, path in front.items():
                for new, op in edges(target, state, reverse):
                    stats['edges'] += 1
                    if d + remaining(*new) > steps:
                        stats['pruned'] += 1
                        continue
                    # Same layer and state imply equal numbers of stores and
                    # AL changes, hence identical byte and step costs.
                    if new in next_layer:
                        stats['merged'] += 1
                    else:
                        next_layer[new] = (op, path)
            front = next_layer
        return front

    left = expand({(0, 0): None}, steps//2, False)
    # Free terminal register. Drop terminal AL values which would require
    # an extra update after the last store.
    right = expand({(n, a): None for a in range(256) if prefix(n, a) <= steps},
                   steps-steps//2, True)
    common = left.keys() & right.keys()
    if not common:
        raise RuntimeError('meet failed at proven feasible budget')
    join = min(common)
    def path(node):
        while node is not None:
            op, node = node
            yield op
    ops = list(reversed(list(path(left[join])))) + list(path(right[join]))
    code = b''.join(ops) + RET
    if len(code) != size or len(ops) != steps or replay(code, n, steps+1) != target:
        raise RuntimeError('minimum witness mismatch')
    return dict(result, reachable=True, meet=list(join), hex=code.hex(), **stats)


def demo():
    start = time.monotonic(), time.process_time()
    target = bytes((0, 0, 255, 0, 1, 1, 128, 129))
    row = solve(target)
    excluded = solve(target, byte_limit=row['min_bytes']-1)
    return dict(witness=row, excluded=excluded, target=target.hex(),
                timing=dict(wall_s=time.monotonic()-start[0],
                            cpu_s=time.process_time()-start[1]))
