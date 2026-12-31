"""Bounded, byte-priced segmentation with independent recurrence restarts.

A packet is a sequence of nonempty records. Each header gives decoded and
stored lengths (minus one) and the mode. The caller provides the total decoded
length and integrity protection. All modes are self-contained per record.
"""
from collections import Counter
import re
import struct
import zlib

LIMIT = 65536
HEADER = struct.Struct("<HHB")
# Modes 0..2: literal, raw DEFLATE, fill. Modes 3..5: predictor orders
# 1..3 on forward input. Modes 6..8: same on reversed input.
_RUN = re.compile(rb"(.)\1{31,}", re.DOTALL)


def _residual(data, order, lag):
    """Subtract modulo 256 in parallel, using 16-bit lanes with guard bits."""
    lanes = bytearray(2 * len(data))
    lanes[::2] = data
    x = int.from_bytes(lanes, "little")
    width = 16 * lag
    pred = x << width
    if order == 2:
        pred += x << (2 * width)
    elif order == 3:
        pred += (x << (3 * width)) - (x << (2 * width))
    # Two positive taps and at most one negative tap. Adding 512 before
    # subtracting keeps all active lanes between 2 and 1022 inclusive.
    unit = int.from_bytes(b"\x01\x00" * len(data), "little")
    diff = (x + (unit << 9) - pred) & (unit * 255)
    seed = order * lag
    return data[:seed] + diff.to_bytes(len(lanes), "little")[2*seed::2]


def _restore(residual, order, lag):
    if not lag or order * lag >= len(residual):
        raise ValueError("invalid recurrence seed")
    out = bytearray(residual)
    for i in range(order * lag, len(out)):
        p = out[i-lag]
        if order == 2:
            p += out[i-2*lag]
        elif order == 3:
            p += out[i-3*lag] - out[i-2*lag]
        out[i] = (out[i] + p) & 255
    return bytes(out)


def _probe(data):
    """Screen all byte lags at scattered samples of a single discovery cell."""
    # Keep the common delta even when exact matches are rare. Orders 1 and 3
    # have the same zero-error positions in reverse, up to a shift. Order 2
    # is asymmetric, so screen it explicitly in both directions.
    laws = {(1, 1)}
    n = len(data)
    if n < 32 or data.count(data[:1]) == n:
        return laws
    scores = {}
    for lag in range(1, min(255, n//2) + 1):
        a = b = c = reverse = 0
        for k in range(8):
            i = lag + (n-lag-1)*k//7
            a += data[i] == data[i-lag]
            if i >= 2*lag:
                u, v, t = data[i], data[i-lag], data[i-2*lag]
                b += u == (v+t) & 255
                reverse += t == (u+v) & 255
                if i >= 3*lag:
                    c += u == (v-t+data[i-3*lag]) & 255
        for order, hits in ((1,a), (2,b), (3,c), (2,reverse)):
            if hits >= 3:
                scores[order] = min(scores.get(order, (0, 0)), (-hits, lag))
    for order, (_, lag) in scores.items():
        laws.add((order, lag))
    return laws


def _cuts(data):
    n = len(data)
    cuts = {0, n}
    if n >= 256:
        cuts.update(n*k//4 for k in (1,2,3))
        run = max(_RUN.finditer(data), key=lambda m: m.end()-m.start(), default=None)
        if run:
            cuts.update(run.span())
    return sorted(cuts)


def _record(data, laws):
    """Cheapest complete record on a proposed interval, ties favor literals."""
    best = data
    mode = 0
    if len(data) > 1 and data.count(data[:1]) == len(data):
        best, mode = data[:1], 2
    elif len(data) >= 8:
        stream = zlib.compress(data, 6, -15)
        if len(stream) < len(best):
            best, mode = stream, 1
        for order, lag in sorted(laws):
            if order*lag >= len(data):
                continue
            for reverse in (False, True):
                raw = data[::-1] if reverse else data
                stream = zlib.compress(_residual(raw, order, lag), 6, -15)
                if 1 + len(stream) < len(best):
                    best = bytes([lag]) + stream
                    mode = order + (5 if reverse else 2)
    return HEADER.pack(len(data)-1, len(best)-1, mode) + best


def encode(data: bytes) -> bytes:
    """Compare two separately optimized menus, preserving legacy ties."""
    if not 1 <= len(data) <= LIMIT:
        raise ValueError("segment input length")
    old = _plan(data, _cuts(data))
    cuts = _changes(data)
    if len(cuts) == 2:
        return old
    return min(old, _plan(data, cuts), key=len)


def _changes(data):
    """Propose at most two cuts. Scores rank positions, never price records."""
    n = len(data)
    cuts = [0, n]
    if n < 256 or data.count(data[:1]) == n:
        return cuts
    # Byte and modular difference distributions distinguish, for example,
    # ascending from descending ramps with identical symbol histograms.
    delta = bytes((b-a) & 255 for a, b in zip(data, data[1:]))
    for w in (64, 256):
        if n < 2*w:
            continue

        def score(i):
            total = 0
            for seq, offset in ((data, 0), (delta, 1)):
                left = Counter(seq[i-w:i-offset])
                right = Counter(seq[i:i+w-offset])
                total += sum((left[x]-right[x])**2 for x in left.keys() | right.keys())
            return total

        step = max(w//4, n//256)
        peak = max(range(w, n-w+1, step), key=score)
        if score(peak) < 8*w:
            continue
        fine = range(max(w, peak-step), min(n-w, peak+step)+1)
        cut = max(fine, key=score)
        if all(abs(cut-c) >= 32 for c in cuts):
            cuts.append(cut)
    return sorted(cuts)


def _plan(data, cuts):
    cells = [_probe(data[i:j]) for i, j in zip(cuts, cuts[1:])]
    whole = _probe(data) if len(cells) > 1 else set()
    plans = [b""]
    for end, stop in enumerate(cuts[1:], 1):
        choices = []
        for start in range(end):
            laws = set().union(*cells[start:end])
            if start == 0 and stop == len(data):
                laws.update(whole)
            choices.append(plans[start] + _record(data[cuts[start]:stop], laws))
        plans.append(min(choices, key=len))
    return plans[-1]


def _inflate(body, size):
    reader = zlib.decompressobj(-15)
    try:
        raw = reader.decompress(body, size + 1)
    except zlib.error as exc:
        raise ValueError("invalid segment DEFLATE stream") from exc
    if len(raw) != size or not reader.eof or reader.unused_data:
        raise ValueError("segment DEFLATE length")
    return raw


def decode(packet: bytes, expected: int) -> bytes:
    if not 1 <= expected <= LIMIT:
        raise ValueError("segment output length")
    pos = 0
    out = bytearray()
    while pos < len(packet):
        if pos + HEADER.size > len(packet):
            raise ValueError("truncated segment header")
        n, m, mode = HEADER.unpack_from(packet, pos)
        n += 1
        m += 1
        pos += HEADER.size
        if len(out)+n > expected or m > n or pos+m > len(packet):
            raise ValueError("invalid segment lengths")
        body = packet[pos:pos+m]
        pos += m
        if mode == 0 and m == n:
            raw = body
        elif mode == 1:
            raw = _inflate(body, n)
        elif mode == 2 and m == 1:
            raw = body * n
        elif mode == 10:
            raw = _ungroup(body, n)
        elif 3 <= mode <= 8:
            raw = _restore(_inflate(body[1:], n), (mode-3)%3 + 1, body[0])
            if mode >= 6:
                raw = raw[::-1]
        else:
            raise ValueError("invalid segment mode")
        out.extend(raw)
    if len(out) != expected:
        raise ValueError("incomplete segment packet")
    return bytes(out)


def _recursive(data, depth=2):
    """Descend into intervals, comparing split and unsplit record costs."""
    leaf = _record(data, _probe(data))
    if depth == 0 or len(data) < 512:
        return leaf
    cuts = _changes(data)
    if len(cuts) == 2:
        cuts.insert(1, len(data)//2)
    parts = b''.join(_recursive(data[i:j], depth-1)
                     for i, j in zip(cuts, cuts[1:]))
    return min(leaf, parts, key=len)


def _signature(block):
    """Byte costs of DEFLATE on raw and lag-prediction errors."""
    return (len(zlib.compress(block, 1, -15)),) + tuple(
        len(zlib.compress(_residual(block, 1, lag), 1, -15))
        for lag in (1, 2, 4, 8, 16, 32))


def _orders(blocks, predictors):
    if not predictors:
        for key in (lambda b: b, lambda b: tuple(Counter(b).most_common(3))):
            yield sorted(range(16), key=lambda i: key(blocks[i]))
        return
    scores = list(map(_signature, blocks))
    # Absolute cost groups blocks of similar difficulty. Centering removes
    # that component to expose relative strengths of different predictors.
    for vectors in (scores, [tuple(x-v[0] for x in v) for v in scores]):
        yield sorted(range(16), key=lambda i: (vectors[i].index(min(vectors[i])), vectors[i]))
        left = set(range(16))
        order = [min(left, key=lambda i: (vectors[i], i))]
        left.remove(order[0])
        while left:
            last = vectors[order[-1]]
            def distance(i):
                return sum(abs(x-y) for x, y in zip(last, vectors[i])), i
            order.append(min(left, key=distance))
            left.remove(order[-1])
        yield order


def arrangements(data, predictors):
    """Yield complete schedule and reordered bytes, leaving the tail last."""
    if len(data) < 512:
        return
    width = len(data)//16
    blocks = [data[i*width:(i+1)*width] for i in range(16)]
    seen = set()
    for order in _orders(blocks, predictors):
        schedule = bytes(a*16+b for a,b in zip(order[::2], order[1::2]))
        if schedule not in seen:
            seen.add(schedule)
            yield schedule, b''.join(blocks[i] for i in order) + data[16*width:]


def _group(data, predictors=False):
    best = None
    for schedule, stream in arrangements(data, predictors):
        body = schedule + zlib.compress(stream, 6, -15)
        if len(body) < len(data) and (best is None or len(body) < len(best)):
            best = body
    if best is not None:
        return HEADER.pack(len(data)-1, len(best)-1, 10) + best


def _ungroup(body, n):
    order = [v for b in body[:8] for v in divmod(b, 16)]
    if n < 512 or sorted(order) != list(range(16)):
        raise ValueError("invalid block permutation")
    raw = _inflate(body[8:], n)
    width = n//16
    blocks = [None]*16
    for i, target in enumerate(order):
        blocks[target] = raw[i*width:(i+1)*width]
    return b''.join(blocks) + raw[16*width:]


def discover(data):
    """Opt-in extended packet. Mode 10 requires an upgraded reader."""
    old = encode(data)
    return min(old, _recursive(data), _group(data) or old,
               _group(data, True) or old, key=len)
