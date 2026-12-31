"""Fit a causal two-tap model for the standalone Guild numerical reader.

Coefficients are signed Q28. Float words are represented as integers in
units of 2**-149. Only prediction uses that interpretation, so exceptional
values, signed zero and subnormals all retain their original bit patterns.
"""
from dataclasses import dataclass
import struct
import zlib

SCALE = 1 << 28
SAMPLE = 8192
TYPES = ('<f', '>f', '<h', '>h', '<i', '>i', '<b')


def magnitude(bits):
    exponent = (bits >> 23) & 255
    fraction = bits & 0x7fffff
    if exponent == 255:
        return 0
    if exponent:
        fraction = (fraction + (1 << 23)) << (exponent - 1)
    return -fraction if bits >> 31 else fraction


def float_bits(value):
    n = abs(value)
    shift = max(n.bit_length() - 24, 0)
    if shift >= 254:
        return 0
    if shift:
        n = (n + (1 << (shift - 1))) >> shift
    return ((value < 0) << 31) | (n + (shift << 23))


@dataclass(frozen=True)
class Layout:
    kind: str
    skip: int
    width: int
    mode: int

    @property
    def size(self):
        return struct.calcsize(self.kind)

    @property
    def floating(self):
        return self.kind[1] == 'f'

    def words(self, data):
        # For floats read the representation directly, without conversion.
        fmt = self.kind.replace('f', 'I')
        end = len(data) - (len(data)-self.skip) % self.size
        for value, in struct.iter_unpack(fmt, memoryview(data)[self.skip:end]):
            yield value

    def values(self, data):
        words = self.words(data)
        return list(map(magnitude, words) if self.floating else words)

    def second_lag(self, lane):
        if self.mode == 0:
            return 2*self.width
        neighbor = (lane + (1 if self.mode == 1 else -1)) % self.width
        return self.width + lane - neighbor


def fit(layout, values):
    """Solve the two normal equations separately in each column."""
    w = layout.width
    weights = []
    for lane in range(w):
        lag = layout.second_lag(lane)
        aa = ab = bb = ay = by = 0
        for i in range(2*w+lane, len(values), w):
            a, b, y = values[i-w], values[i-lag], values[i]
            aa += a*a
            ab += a*b
            bb += b*b
            ay += a*y
            by += b*y
        det = aa*bb - ab*ab
        if det:
            p = SCALE * (ay*bb - by*ab) // det
            q = SCALE * (by*aa - ay*ab) // det
        else:
            p, q = SCALE * ay // max(1, aa), 0
        weights.append(tuple(min(7*SCALE, max(-7*SCALE, c)) for c in (p, q)))
    return tuple(weights)


def residual(data, layout, weights, *, check_compact=False, fold=False):
    """Subtract predicted word bits modulo the word width, then group bytes."""
    size, w = layout.size, layout.width
    mask = (1 << (size*8))-1
    history = [0]*(2*w)
    compact = check_compact and layout.floating
    binary32 = struct.Struct('<f')
    taps = [(*pair, layout.second_lag(j)) for j, pair in enumerate(weights)]
    stream = bytearray()
    order = 'big' if layout.kind[0] == '>' else 'little'
    for i, x in enumerate(layout.words(data)):
        pred = 0
        if i >= 2*w:
            p, q, lag = taps[i % w]
            a, b = history[(i-w) % (2*w)], history[(i-lag) % (2*w)]
            acc = p*a + q*b
            pred = (acc + SCALE//2) // SCALE
            if layout.floating:
                pred = float_bits(pred)
                if compact:
                    try:
                        f = (a*2.0**-149*p + b*2.0**-149*q) / SCALE
                        compact = int.from_bytes(binary32.pack(f), 'little') == pred
                    except OverflowError:
                        compact = False
        if compact and (x == 0x80000000 or (x >> 23) & 255 == 255):
            compact = False
        history[i % (2*w)] = magnitude(x) if layout.floating else x
        error = (x-pred) & mask
        if fold:
            error = ((error << 1) ^ -(error >> (size*8-1))) & mask
        stream.extend(error.to_bytes(size, order))
    body = (data[:layout.skip] + b''.join(stream[j::size] for j in range(size))
            + data[layout.skip+len(stream):])
    return (body, compact) if check_compact else body


def shortlist(sample):
    """Find promising strides per alignment, then rank complete fitted packets."""
    for kind in TYPES:
        for skip in range(struct.calcsize(kind)):
            view = Layout(kind, skip, 1, 0)
            values = view.values(sample[:2048])
            if view.floating and sum(not x or 83 <= x.bit_length() <= 213
                                     for x in values) < 0.9*len(values):
                continue
            def distance(w):
                a, b = values[:96], values[w:w+96]
                return sum((x-y)**2 for x, y in zip(a, b)) / max(
                    1, sum(x*x+y*y for x, y in zip(a, b)))
            widths = range(1, min(128, len(values)//8)+1)
            for width in sorted(widths, key=distance)[:3]:
                for mode in range(3 if width > 1 else 1):
                    layout = Layout(kind, skip, width, mode)
                    weights = fit(layout, values)
                    # Keep one short prefix score for each layout.
                    body = residual(sample[:2048], layout, weights)
                    yield len(zlib.compress(body)) + 8*width, layout


def nominate(data):
    sample = data[:SAMPLE]
    ranked = sorted(shortlist(sample), key=lambda pair: pair[0])
    layouts = [row[1] for row in ranked[:4]]
    for floating in (True, False):
        for _, layout in ranked:
            if layout.floating == floating:
                layouts.append(layout)
                break
    best = None
    for layout in dict.fromkeys(layouts):
        weights = fit(layout, layout.values(sample[:2*len(sample)//3]))
        coarse = tuple((p & ~4095, q & ~4095) for p, q in weights)
        for coeffs in dict.fromkeys((weights, coarse)):
            side = b''.join(struct.pack('<ii', *pair) for pair in coeffs)
            score = len(side) + len(zlib.compress(residual(sample, layout, coeffs)))
            if best is None or score < best[0]:
                best = score, layout, coeffs, coeffs != weights
    return best[1:]


def flags(layout, compact=False, fold=False):
    return ['-ffp-contract=off', f'-DNUM_COMPACT={int(compact)}', f'-DNUM_ZIGZAG={int(fold)}',
            f'-DNUM_WIDTH={layout.width}', f'-DNUM_MODE={layout.mode}',
            f'-DNUM_SKIP={layout.skip}', f'-DNUM_SIZE={layout.size}',
            f'-DNUM_FLOAT={int(layout.floating)}', f'-DNUM_BIG={int(layout.kind[0] == ">")}']
