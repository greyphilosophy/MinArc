"""The V member's fixed, causal, length-preserving instruction set."""
from . import bitpack

LAGS = (1, 2, 4, 8, 16, 27, 32, 64)
NAMES = (tuple(f'delta{w}' for w in LAGS) + tuple(f'xor{w}' for w in LAGS)
         + ('complement', 'reverseBits', 'zigzag', 'unzigzag', 'gray', 'ungray'))
OPS = range(len(NAMES))
MAX_DEPTH = 3


def _permutation(f):
    forward = bytes(map(f, range(256)))
    if len(set(forward)) != 256:
        raise ValueError('non-bijective instruction')
    return forward, bytes(sorted(range(256), key=forward.__getitem__))


_flip, _ = _permutation(lambda x: 255-x)
_bits, _ = _permutation(lambda x: int(f'{x:08b}'[::-1], 2))
_zig, _zag = _permutation(lambda x: ((x*2) & 255) ^ (255 if x >= 128 else 0))
_gray, _ungray = _permutation(lambda x: x ^ (x >> 1))
TABLES = (_flip, _bits, _zig, _zag, _gray, _ungray)
INVERSE = (_flip, _bits, _zag, _zig, _ungray, _gray)


def step(data, op, undo=False):
    if op not in OPS:
        raise ValueError('invalid transform opcode')
    if op >= 16:
        return data.translate((INVERSE if undo else TABLES)[op-16])
    w = LAGS[op % 8]
    if len(data) <= w:
        return data
    if undo:
        out = bytearray(data)
        if op < 8:
            for i in range(w, len(out)):
                out[i] = (out[i] + out[i-w]) & 255
        else:
            for i in range(w, len(out)):
                out[i] ^= out[i-w]
        return bytes(out)
    if op >= 8:
        a = int.from_bytes(data, 'little')
        b = int.from_bytes(data[:-w], 'little') << (8*w)
        return (a ^ b).to_bytes(len(data), 'little')
    # Bias each 16-bit lane by 256 to prevent borrowing from its neighbor.
    lanes = bytearray(2*len(data))
    lanes[::2] = data
    previous = int.from_bytes(lanes[:-2*w], 'little') << (16*w)
    lanes[1::2] = b'\x01' * len(data)
    diff = int.from_bytes(lanes, 'little') - previous
    return diff.to_bytes(len(lanes), 'little')[::2]


def run(data, program, undo=False):
    for op in reversed(program) if undo else program:
        data = step(data, op, undo)
    return data


def record(transformed, program):
    if len(program) > MAX_DEPTH or any(op not in OPS for op in program):
        raise ValueError('invalid program')
    control, body = bitpack.pack(transformed)
    return bytes([control | (len(program) << 4)]) + bytes(program) + body


def decode(member, expected):
    if expected <= 0 or member[:1] != b'V':
        raise ValueError('invalid transform member')
    stream = memoryview(member)
    pos = 1
    out = bytearray()
    while len(out) < expected:
        n = min(expected-len(out), bitpack.LIMIT)
        if pos == len(stream):
            raise ValueError('missing transform record')
        control = stream[pos]
        depth = (control >> 4) & 3
        pos += 1
        if pos + depth > len(stream):
            raise ValueError('truncated transform program')
        program = stream[pos:pos+depth]
        pos += depth
        transformed, used = bitpack.unpack(control, stream[pos:], n)
        out.extend(run(transformed, program, True))
        pos += used
    if pos != len(stream):
        raise ValueError('extra transform data')
    return bytes(out)


def reach(source, target, depth):
    """Shortest program to a prescribed page. None means unreachable at depth."""
    if not 1 <= len(source) <= bitpack.LIMIT or depth not in range(MAX_DEPTH+1):
        raise ValueError('page or depth out of range')
    if len(source) != len(target):
        return None

    def paths(start, steps, backward):
        seen = {start: b''}
        layer = [start]
        for _ in range(steps):
            following = []
            for state in layer:
                p = seen[state]
                for op in OPS:
                    next_state = step(state, op, backward)
                    if next_state not in seen:
                        code = bytes([op])
                        seen[next_state] = code + p if backward else p + code
                        following.append(next_state)
            layer = following
        return seen

    left = paths(source, (depth+1)//2, False)
    right = paths(target, depth//2, True)
    candidates = (left[mid] + right[mid] for mid in left.keys() & right.keys())
    return min(candidates, key=lambda p: (len(p),p), default=None)
