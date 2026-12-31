"""Discover positional representations of the pinned Calgary loader masks."""
from functools import lru_cache
from hashlib import sha256
from struct import pack, pack_into, unpack_from

PIN = '3c884a51b8c2975df7ae4877b38f8524ca3b1f0bfc3652eac42f5a650d7ee393'
START, STOP = 1001, 1086


def check(ok):
    if not ok:
        raise ValueError('positional evidence mismatch')


def masks(blob):
    check(sha256(blob).hexdigest() == PIN)
    data = iter(blob[START:STOP])
    out, value = [], 0
    for q in data:
        if q in (64, 65):
            x, end = next(data), 65 - q
        else:
            x, end = (q // 2 - (128 if q >= 128 else 0)) % 256, q % 2
        value = value * 256 + x
        if end:
            out.append(value)
            value = 0
    check(len(out) == 32 and end)
    return tuple(out)


def token(x, scale, offset, signed):
    rank = (x - offset) * pow(scale, -1, 256) % 256
    if rank and (rank < (64 if signed else 128) or signed and rank >= 192):
        return bytes([2 * rank % 256])
    return bytes([0, rank])


def solve(words, base, scale, offset, signed):
    check(128 <= base <= 256 and scale in (1, 3, 5, 9) and 0 <= offset < 256)
    # The low digit can be any byte congruent to the target modulo base.
    @lru_cache(None)
    def best(n, last):
        choices = []
        for x in range(n % base, min(255, n) + 1, base):
            high = (n - x) // base
            prefix = best(high, False) if high else b''
            if prefix is not None:
                t = token(x, scale, offset, signed)
                choices.append(prefix + bytes([t[0] | last]) + t[1:])
        return min(choices, key=lambda s: (len(s), s), default=None)

    stream = bytearray()
    for n in words:
        row = best(n, True)
        if row is None:
            return None
        stream.extend(row)
    return bytes(stream)


def reader(base, scale, offset, signed):
    # CF is the end marker. LODSB, LEA and MOV leave it intact.
    if base == 256:
        code = b'\x48\xc1\x27\x08'
    else:
        code = b'\x48\x69\x07' + pack('<I', base) + b'\x48\x89\x07'
    code += bytes([0xac, 0xd0, 0xf8 if signed else 0xe8, 0x75, 1, 0xac])
    if scale != 1 or offset:
        if scale == 1:
            code += bytes([0x8d, 0x40, offset])
        else:
            code += bytes([0x8d, 0x44, {3: 0x40, 5: 0x80, 9: 0xc0}[scale], offset])
    # With arbitrary radix the low byte may be occupied. Save flags across ADD.
    code += bytes.fromhex('88 07' if base == 256 else '0f b6 c0 9c 48 01 07 9d')
    code += bytes([0x73, 254 - len(code), 0x83, 0xc7, 8])
    return code + bytes([0xe2, 254 - len(code)])


def build(blob, code, data):
    check(len(data) <= 107)
    delta = len(code) - 28
    shift = delta + len(data) - 85
    b = bytearray(blob)
    for at, step in ((0xea, delta), (0x331, shift), (0x390, shift)):
        pack_into('<I', b, at, unpack_from('<I', blob, at)[0] + step)
    for at in (0x115, 0x130):
        b[at] += len(data) - 85
    pack_into('<QQ', b, 96, len(blob) + shift, len(blob) + shift + 4)
    b[START:STOP] = data
    b[246:274] = code
    check(b[STOP + shift:] == blob[STOP:])
    return bytes(b)


def recover(data, base, scale, offset, signed):
    check(bool(data))
    values, v = [], 0
    src = iter(data)
    for q in src:
        rank = q // 2
        if not rank:
            rank = next(src, None)
            check(rank is not None)
        elif signed and rank >= 64:
            rank -= 128
        v = base * v + (scale * rank + offset) % 256
        if q & 1:
            values.append(v)
            v = 0
    check(q & 1)
    return tuple(values)


def frontier(words):
    for base in range(128, 257):
        options = [(1, 0)]
        if base == 256:
            options = [(k, r) for k in (1, 3, 5, 9) for r in range(256)]
        for k, r in options:
            for signed in (False, True):
                key = base, k, r, signed
                data = solve(words, *key)
                check(recover(data, *key) == words)
                code = reader(*key)
                yield (*key, len(code), len(data))


def search(blob):
    words = masks(blob)
    rows = list(frontier(words))
    fixed = len(blob) - (STOP - START) - (274 - 246)
    admitted = [row for row in rows if row[-1] <= 107]
    plan = min(admitted, key=lambda row: sum(row[-2:]), default=None)
    if plan is None or fixed + sum(plan[-2:]) >= len(blob):
        return blob, None, rows
    key = plan[:4]
    best = build(blob, reader(*key), solve(words, *key))
    return best, plan, rows
