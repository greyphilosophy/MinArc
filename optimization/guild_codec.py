"""Optional Guild menu for General. One program per member, reset every 8 KiB."""
import zlib

from . import transforms as tr
from .optimizer import simplify_guild

WIDTH = 8192
MAX_OPS = 12
OPS = '248gGfFpbchqtdsx'
# Shared suffixes stand for distinct recipes. Do not run duplicate normalized paths.
PROGRAMS = ('', 'd', 's', 'x', 'g', 'G', 'gg', 'GG', 'fff', 'GGGG',
            '2', '22', '222', '88488', '448', '2g2', '2G2', 'bx', 'cx',
            '24d', '24x', '48s4dd', '84s4dd', '448ddhd', '448ddd')


def stage(x):
    n = min(x, 256-x)
    return (32 + n % 32) * (1 << (n // 32)) // 32


def chain(x):
    d = ((x >> 4) - (x & 15)) % 256
    return min(15, 255 - (d * (d-1) // 2) % 256)


def table(f):
    return bytes(map(f, range(256)))


# Bytewise forward and inverse maps. The two-stage prediction is constant.
PRED = table(lambda x: (x-1) & 255)
SUCC = table(lambda x: (x+1) & 255)
FOLD = table(lambda x: x ^ (x >> 2))
UNFOLD = table(lambda x: x ^ (x >> 2) ^ (x >> 4) ^ (x >> 6))
MAPS = {'p': (PRED, SUCC), 'b': (table(lambda x: (x-stage(stage(x))) & 255), SUCC),
        'f': (FOLD, UNFOLD), 'F': (UNFOLD, FOLD)}
# Predictions use the preceding 256 original bytes, initially zero.
PREDICT = {'h': table(chain), 'q': table(lambda x: 7 if x == 15 else 15),
           'c': table(lambda x: (x % 2) // max(x, 1)), 't': table(lambda x: int(x == 1))}
V = {key: tr.NAMES.index(name) for key, name in
     [('d', 'delta1'), ('s', 'delta4'), ('x', 'xor1'), ('g', 'gray'), ('G', 'ungray')]}


def block(data, program, undo=False):
    if len(data) != WIDTH:
        raise ValueError('Guild block width')
    for op in reversed(program) if undo else program:
        if op in '248':
            stride = int(op)
            if undo:
                out = bytearray(WIDTH)
                n = WIDTH // stride
                for i in range(stride):
                    out[i::stride] = data[i*n:(i+1)*n]
                data = bytes(out)
            else:
                data = b''.join(data[i::stride] for i in range(stride))
        elif op in V:
            data = tr.step(data, V[op], undo)
        elif op in MAPS:
            data = data.translate(MAPS[op][undo])
        else:
            predict = PREDICT[op]
            out = bytearray(WIDTH)
            source = out if undo else data
            sign = 1 if undo else -1
            for i, value in enumerate(data):
                prev = source[i-256] if i >= 256 else 0
                out[i] = (value + sign * predict[prev]) & 255
            data = bytes(out)
    return data


def run(data, program, undo=False):
    end = len(data) // WIDTH * WIDTH
    out = bytearray()
    for i in range(0, end, WIDTH):
        out.extend(block(data[i:i+WIDTH], program, undo))
    out.extend(data[end:])
    return bytes(out)


def decode(packet, expected):
    if (len(packet) < 3 or packet[:1] != b'\x01' or expected < WIDTH
            or packet[1] > MAX_OPS or len(packet) <= 2 + packet[1]):
        raise ValueError('invalid Guild header')
    start = 2 + packet[1]
    program = packet[2:start].decode('ascii')
    if any(op not in OPS for op in program):
        raise ValueError('invalid Guild opcode')
    stream = zlib.decompressobj()
    try:
        data = stream.decompress(packet[start:], expected + 1)
    except zlib.error as exc:
        raise ValueError('invalid Guild stream') from exc
    if len(data) != expected or not stream.eof or stream.unused_data:
        raise ValueError('invalid Guild length')
    return run(data, program, True)


def menu():
    from .guild_search import synthesize
    programs = dict.fromkeys(simplify_guild(p) for p in PROGRAMS)
    # Preserve ablations which replace PROGRAMS with the literal-only menu.
    if any(PROGRAMS):
        programs.update(dict.fromkeys(synthesize(['2','22','4','222','8'], ['d','x','s','dd','g','gg'])))
    return programs


def choose(raw, incumbent):
    if len(raw) < WIDTH or len(incumbent) <= 2:
        return incumbent
    best = incumbent
    for program in menu():
        packet = b'\x01' + bytes([len(program)]) + program.encode('ascii') + zlib.compress(run(raw, program))
        if len(packet) < len(best):
            best = packet
    if best is not incumbent and decode(best, len(raw)) != raw:
        raise ValueError('Guild replay mismatch')
    return best
