"""Anytime minimum description search for a single V page or chunk."""
from dataclasses import dataclass
import hashlib
import heapq

from . import bitpack
from .transforms import NAMES, OPS, MAX_DEPTH, step, record, run, decode


@dataclass(frozen=True)
class Result:
    packet: bytes
    path: bytes
    lower: int
    stats: dict
    certificate: dict | None

    @property
    def upper(self):
        return len(self.packet)

    def summary(self):
        return dict(lower=self.lower, upper=self.upper, gap=self.upper-self.lower,
                    program=[NAMES[op] for op in self.path], **self.stats)


def _validate(n, depth, limit):
    if not 1 <= n <= bitpack.LIMIT:
        raise ValueError('expected one nonempty page')
    if type(depth) is not int or depth not in range(MAX_DEPTH+1):
        raise ValueError('expected depth 0..3')
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError('expected nonnegative transform limit')


def decision(lower, upper, target):
    """Can a description use at most target bytes?"""
    if not 0 <= lower <= upper or target < 0:
        raise ValueError('invalid bracket or target')
    return 'yes' if upper <= target else 'no' if target < lower else 'unknown'


def _floor(parent, op, paid, depth):
    # A prefix of the transformed bytes is available without processing
    # the rest. It bounds a STOP here, never the payload after a later op.
    n = len(parent)
    sample = step(parent[:n//8], op)
    terminal = bitpack.quote(sample, n)[0]
    if paid <= depth:  # at least one more instruction is permitted
        terminal = min(terminal, 1)
    return paid + terminal


def search(data, depth=2, limit=None, audit=False):
    """Best first by certified lower bound. Identity is always measured.

    limit counts full applications on top of identity, including duplicates.
    Partial probes are counted separately. All slots are one byte each.
    """
    _validate(len(data), depth, limit)
    incumbent = 1 + bitpack.quote(data, len(data))[0]
    winner = data
    program = b''
    queue = []
    representatives = {data: b''}
    explored = [''] if audit else None
    aliases = {} if audit else None
    probes = evaluated = duplicates = pruned = 0

    def expand(state, path):
        nonlocal probes, pruned
        if len(path) == depth:
            return
        paid = 2 + len(path)
        if paid >= incumbent:
            pruned += len(OPS)
            return
        for op in OPS:
            lower = _floor(state, op, paid, depth)
            probes += 1
            if lower >= incumbent:
                pruned += 1
            else:
                heapq.heappush(queue, (lower, len(path)+1, path+bytes([op]), state))

    expand(data, program)
    while queue and queue[0][0] < incumbent and (limit is None or evaluated < limit):
        _, _, path, parent = heapq.heappop(queue)
        state = step(parent, path[-1])
        evaluated += 1
        prior = representatives.get(state)
        if prior is not None and len(prior) <= len(path):
            # Equality is exact on the complete byte string. A shorter path
            # has enough remaining depth to reproduce every continuation.
            duplicates += 1
            if audit:
                aliases[path.hex()] = prior.hex()
            continue
        representatives[state] = path
        if audit:
            explored.append(path.hex())
        price = 1 + len(path) + bitpack.quote(state, len(data))[0]
        if price < incumbent:
            incumbent, winner, program = price, state, path
        expand(state, path)

    lower = min(incumbent, queue[0][0]) if queue else incumbent
    pending = sum(item[0] < incumbent for item in queue)
    pruned += len(queue) - pending
    packet = record(winner, program)
    if len(packet) != incumbent or run(winner, program, True) != data:
        raise ValueError('invalid winning record')
    stats = dict(evaluated=evaluated, probes=probes, duplicates=duplicates,
                 pruned=pruned, pending=pending)
    certificate = None
    if audit:
        certificate = dict(version=1, source_sha256=hashlib.sha256(data).hexdigest(),
                           depth=depth, expanded=explored, aliases=aliases,
                           lower=lower, upper=incumbent, winner=program.hex())
    return Result(packet, program, lower, stats, certificate)


def ledger(depth, limit, overhead):
    _validate(1, depth, limit)
    return dict(depth=depth, limit=limit, prior_bytes=overhead,
                lower=overhead, upper=overhead, gap=0, wins=0,
                pages=0, closed_pages=0, evaluated=0, probes=0,
                duplicates=0, pruned=0, pending=0)


def choose(data, incumbent, stats, frame):
    """Compare complete member bytes. Old winners take ties.

    The graph and all other enabled encoders are folded into the fixed
    incumbent for this chunk. A member has one V byte plus page records.
    """
    candidate = bytearray(b'V')
    floor = 1
    for start in range(0, len(data), bitpack.LIMIT):
        page = search(data[start:start+bitpack.LIMIT], stats['depth'], stats['limit'])
        candidate.extend(page.packet)
        floor += page.lower
        stats['pages'] += 1
        stats['closed_pages'] += int(page.lower == page.upper)
        for counter, amount in page.stats.items():
            stats[counter] += amount
    stats['prior_bytes'] += frame + len(incumbent)
    stats['lower'] += frame + min(floor, len(incumbent))
    stats['upper'] += frame + min(len(candidate), len(incumbent))
    stats['gap'] = stats['upper'] - stats['lower']
    if len(candidate) >= len(incumbent):
        return incumbent
    if decode(candidate, len(data)) != data:
        raise ValueError('V member replay mismatch')
    stats['wins'] += 1
    return bytes(candidate)
