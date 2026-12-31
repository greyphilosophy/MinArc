"""Bounded, deterministic General routing. Samples schedule work only."""
from collections import Counter
from functools import partial
from time import process_time_ns

from . import bitpack, splice, transforms as tr, x86_general

PORTABLE = {op: partial(tr.step, op=op) for op in tr.OPS}
PAGE = bitpack.LIMIT


def ledger(header):
    return dict(prior_bytes=header, selected_bytes=header, cpu_ns=0,
                attempts=Counter(), winners=Counter(), skips=Counter(), evaluated=0)


def _signal(sample):
    # Look for concentrated lag residuals, including nonzero increments.
    if max(sample) < 128 or min(sample) >= 128:
        return True
    for op in range(16):
        residual = tr.step(sample, op)[tr.LAGS[op % 8]:]
        if residual and max(Counter(residual).values()) * 4 >= len(residual):
            return True
    return False


def _transform(raw, sample, limit, stats):
    # Search one page. Reuse the winning program on later pages so that
    # deep search work stays constant even for multi-MiB members.
    audit = x86_general.ledger(0)
    first = x86_general.search_page(sample, PORTABLE, audit)
    stats['evaluated'] += audit['evaluated']
    program = first[1:1+((first[0] >> 4) & 3)]
    if len(raw) > PAGE and len(first)*len(raw) >= limit*len(sample):
        stats['skips']['weak_sample'] += 1
        return None
    packet = bytearray(b'V')
    packet.extend(first)
    for pos in range(PAGE, len(raw), PAGE):
        if len(packet) >= limit:
            return None
        page = raw[pos:pos+PAGE]
        packet.extend(tr.record(tr.run(page, program), program))
    if len(packet) >= limit:
        return None
    if tr.decode(packet, len(raw)) != raw:
        raise ValueError('automatic transform replay failed')
    return bytes(packet)


def choose(raw, prior, stats, frame):
    start = process_time_ns()
    best = prior
    sample = raw[:PAGE]
    if len(prior) <= 2 or len(raw) < 128 or len(set(sample)) == 1:
        stats['skips']['tiny_or_constant_prefix'] += 1
    else:
        if len(set(sample[:256])) <= 128:
            stats['attempts']['splice'] += 1
            best = splice.choose(raw, best)
        # Sparse bit patterns suit the enumerative target coder. Bound
        # combinatorial work independently of the caller's chunk size.
        weight = sum(b.bit_count() for b in sample)
        if len(raw) <= PAGE and min(weight, 8*len(sample)-weight) <= len(sample):
            from . import targets
            stats['attempts']['targets'] += 1
            best = targets.choose(raw, best, targets.ledger(0), frame)
        if len(best) > 1+(len(raw)+PAGE-1)//PAGE and _signal(sample[:512]):
            stats['attempts']['transform'] += 1
            candidate = _transform(raw, sample, len(best), stats)
            if candidate is not None:
                best = candidate
        else:
            stats['skips']['no_transform_signal_or_room'] += 1
    if len(raw)>PAGE and len(best)>2:
        from . import controller
        stats['attempts']['controller'] += 1
        best, detail = controller.choose(raw, best)
        stats.setdefault('controller', []).append(detail)
        stats['evaluated'] += detail['evaluated']
    name = 'prior' if best is prior else {b'V':'transform', b'A':'splice', b'Y':'targets'}[best[:1]]
    stats['winners'][name] += 1
    stats['prior_bytes'] += frame+len(prior)
    stats['selected_bytes'] += frame+len(best)
    stats['cpu_ns'] += process_time_ns()-start
    return best
