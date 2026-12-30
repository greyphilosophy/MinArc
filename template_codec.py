"""Shared row prediction errors and exact midpoint partition selection."""
import bz2
from pathlib import Path
import subprocess
from collections import Counter
import struct
import zlib

WIDTHS = (8, 16, 32, 64, 128, 256)
MIN_SPLIT = 65536
U32 = struct.Struct('<I')
PATCH = struct.Struct('<IB')


def require(ok):
    if not ok:
        raise ValueError('invalid template member')


def xor(a, b):
    return (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')


def normalize(data, width):
    seeds = data[::width]
    return seeds, [xor(data[j::width], seeds[:len(data[j::width])]) for j in range(1, width)]


def sparse(width, seeds, columns, limit):
    result = bytearray(b'P' + bytes([width.bit_length()-1]) + seeds)
    modes = bytes(Counter(c).most_common(1)[0][0] for c in columns)
    result.extend(modes)
    pos = 0
    for mode, col in zip(modes, columns):
        misses = len(col) - col.count(mode)
        if len(result) + PATCH.size * misses >= limit:
            return None
        if misses:
            for i, value in enumerate(col):
                if value != mode:
                    result.extend(PATCH.pack(pos+i, value))
        pos += len(col)
    return bytes(result)


def pack_sparse(data, width):
    require(width in WIDTHS and width <= len(data))
    return sparse(width, *normalize(data, width), float('inf'))


def options(data):
    yield b'L' + data
    yield b'B' + bz2.compress(data)
    yield b'Z' + zlib.compress(data, 9)
    for width in WIDTHS:
        if len(data) < width:
            continue
        seeds, cols = normalize(data, width)
        # P cannot win if no smaller than literal. Bound allocation on noisy data.
        code = sparse(width, seeds, cols, len(data)+1)
        if code is not None:
            yield code
        # DEFLATE shares a dictionary across normalized columns.
        yield b'X' + bytes([width.bit_length()-1]) + zlib.compress(seeds+b''.join(cols), 6)


def encode(data):
    best = min(options(data), key=len)
    if len(data) >= MIN_SPLIT:
        mid = len(data)//2
        a, b = encode(data[:mid]), encode(data[mid:])
        if 5 + len(a) + len(b) < len(best):
            return b'S' + U32.pack(len(a)) + a + b
    return best


def adaptive(data, size, mode):
    exe = Path(__file__).resolve().parent / 'core' / 'errors'
    proc = subprocess.run([exe, mode, str(size)], input=data, capture_output=True)
    require(proc.returncode == 0)
    return proc.stdout


def choose(data, prior):
    if len(prior) <= 2:
        return prior
    # The outer selector is charged only to the new candidates.
    tree = b'T' + encode(data)
    errors = b'E' + adaptive(data, len(data), 'encode')
    return min(prior, tree, errors, key=len)


def inflate(data, n):
    stream = zlib.decompressobj()
    try:
        value = stream.decompress(data, n+1)
    except zlib.error as exc:
        raise ValueError('bad residual stream') from exc
    require(len(value) == n and stream.eof and not stream.unused_data)
    return value


def decode(code, n):
    require(n > 0 and len(code) >= 2)
    tag = code[:1]
    if tag == b'L':
        require(len(code) == n+1)
        return code[1:]
    if tag == b'Z':
        return inflate(code[1:], n)
    if tag == b'B':
        stream = bz2.BZ2Decompressor()
        try:
            value = stream.decompress(code[1:], max_length=n+1)
        except OSError as exc:
            raise ValueError('bad block stream') from exc
        require(len(value) == n and stream.eof and not stream.unused_data)
        return value
    if tag == b'S':
        require(n >= MIN_SPLIT and len(code) >= 9)
        end = 5 + U32.unpack_from(code, 1)[0]
        require(7 <= end <= len(code)-2)
        return decode(code[5:end], n//2) + decode(code[end:], n-n//2)
    require(tag in (b'P', b'X') and 3 <= code[1] <= 8)
    width = 1 << code[1]
    require(width <= n)
    rows = (n+width-1)//width
    if tag == b'X':
        raw = inflate(code[2:], n)
        seeds, errors = raw[:rows], raw[rows:]
    else:
        end = 2 + rows + width-1
        require(end <= len(code) and (len(code)-end) % PATCH.size == 0)
        seeds = code[2:2+rows]
        errors = bytearray()
        for j, mode in enumerate(code[2+rows:end], 1):
            errors.extend(bytes([mode])*((n+width-1-j)//width))
        prev = -1
        for pos, value in PATCH.iter_unpack(memoryview(code)[end:]):
            require(prev < pos < len(errors) and errors[pos] != value)
            errors[pos] = value
            prev = pos
    out = bytearray(n)
    out[::width] = seeds
    offset = 0
    for j in range(1,width):
        size = (n+width-1-j)//width
        out[j::width] = xor(errors[offset:offset+size], seeds[:size])
        offset += size
    return bytes(out)
