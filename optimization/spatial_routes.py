"""General spatial subcodec. Tail bytes bypass the entire route."""
from functools import lru_cache
import zlib
from .frontier_check import verify_spatial
from .transforms import step

WIDTHS = (12, 13, 14, 23)
POWERS = dict(g=1, G=-1, f=2, F=-2)
SHIFTS = {'2': 1, '4': 2, '8': 3}
WORDS = ('', 'g', 'f', 'gf', 'ff', 'GF', 'F', 'G')
# Include mixed and inverse paths. Full cycles depend on the width.
ROUTES = ('', 'g', 'G', 'gg', 'GG', 'ggg', 'GGG', 'gggg',
          '2', '22', '222', '2g2', '4GG4', '88488', '884888', '88888888')


def normalize(route, bits):
    shift = sum(SHIFTS.get(op, 0) for op in route) % bits
    power = sum(POWERS.get(op, 0) for op in route) % 8
    result = '8' * (shift // 3) + ('', '2', '4')[shift % 3] + WORDS[power]
    verify_spatial(route, result, bits)
    return result


@lru_cache(maxsize=4)
def menu(bits):
    return tuple(dict.fromkeys(normalize(p, bits) for p in ROUTES))


def run(raw, bits, route, undo=False):
    width = 1 << bits
    end = len(raw) // width * width
    data = raw[:end]
    for op in reversed(route) if undo else route:
        if op in POWERS:
            code = 20 if (op.islower() != undo) else 21
            for _ in range(abs(POWERS[op])):
                data = step(data, code)
        else:
            stride = int(op)
            out = bytearray(end)
            for start in range(0, end, width):
                for j in range(stride):
                    lo = start + j * (width // stride)
                    lane = slice(lo, lo + width // stride)
                    source = slice(start+j, start+width, stride)
                    if undo:
                        source, lane = lane, source
                    out[lane] = data[source]
            data = bytes(out)
    return data + raw[end:]


def candidates(raw):
    for bits in WIDTHS:
        if len(raw) >= 1 << bits:
            for route in menu(bits):
                yield (bytes((2, bits, len(route))) + route.encode('ascii')
                       + zlib.compress(run(raw, bits, route)))


def decode(packet, n):
    if (len(packet) < 4 or packet[0] != 2 or packet[1] not in WIDTHS
            or not 1 << packet[1] <= n <= 1 << 23 or packet[2] > 10):
        raise ValueError('invalid spatial route header')
    start = 3 + packet[2]
    route = packet[3:start].decode('ascii')
    if len(packet) <= start or normalize(route, packet[1]) != route:
        raise ValueError('invalid spatial route')
    stream = zlib.decompressobj()
    try:
        data = stream.decompress(packet[start:], n + 1)
    except zlib.error as exc:
        raise ValueError('bad spatial stream') from exc
    if len(data) != n or not stream.eof or stream.unused_data:
        raise ValueError('invalid spatial length')
    return run(data, packet[1], route, True)
