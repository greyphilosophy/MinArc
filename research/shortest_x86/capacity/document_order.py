"""Exact interval dynamic programming for a last-document dictionary codec."""
from functools import lru_cache
from pathlib import Path
import json
import struct
import zlib


def compressor(previous):
    return zlib.compressobj(6, zdict=previous[-32768:]) if previous else zlib.compressobj(6)


def edges(files):
    # (last document, first position, exclusive end). One byte per run.
    n = len(files)
    prices = {}
    for prev in range(-1, n):
        for start in range(n):
            c = compressor(files[prev] if prev >= 0 else b'')
            emitted = 0
            for end in range(start, n):
                if end == prev:
                    break
                emitted += len(c.compress(files[end]))
                prices[prev, start, end+1] = 1 + emitted + len(c.copy().flush())
    return prices


def search(n, prices):
    if not 1 <= n <= 14:
        raise ValueError('expected 1..14 input documents')
    # A mask of remaining positions prevents joining across a removed file.
    @lru_cache(None)
    def dp(prev, mask):
        if not mask:
            return 0, None
        bits = mask
        best = None
        while bits:
            bit = bits & -bits
            bits -= bit
            start = bit.bit_length()-1
            end, left = start, mask
            while left & (1 << end):
                left ^= 1 << end
                end += 1
                value = prices[prev, start, end] + dp(end-1, left)[0]
                if best is None or value < best[0]:
                    best = value, (start, end, left)
        return best

    prev, mask = -1, (1 << n)-1
    price = dp(prev, mask)[0]
    plan = []
    while mask:
        start, end, mask = dp(prev, mask)[1]
        plan.append(list(range(start, end)))
        prev = end-1
    states = dp.cache_info().currsize
    dp.cache_clear()
    return plan, price, states


def encode(files, plan):
    out = bytearray(struct.pack('<BB', len(files), len(plan)))
    for f in files:
        out.extend(struct.pack('<I', len(f)))
    previous = b''
    for group in plan:
        out.append((group[0] << 4) | len(group))
        c = compressor(previous)
        for i in group:
            out.extend(c.compress(files[i]))
        out.extend(c.flush())
        previous = files[group[-1]]
    return bytes(out)


def decode(blob):
    if len(blob) < 2:
        raise ValueError('missing frame')
    n, k = blob[:2]
    if not 1 <= k <= n <= 14 or len(blob) < 2 + 4*n:
        raise ValueError('bad frame')
    lengths = struct.unpack_from(f'<{n}I', blob, 2)
    rest = blob[2+4*n:]
    files = [None]*n
    previous = b''
    for _ in range(k):
        if not rest:
            raise ValueError('missing region')
        start, size = divmod(rest[0], 16)
        end = start+size
        if not size or end > n or any(f is not None for f in files[start:end]):
            raise ValueError('overlapping or invalid run')
        reader = zlib.decompressobj(zdict=previous[-32768:]) if previous else zlib.decompressobj()
        expected = sum(lengths[start:end])
        raw = reader.decompress(rest[1:], expected+1)
        if not reader.eof or len(raw) != expected:
            raise ValueError('broken stream')
        rest = reader.unused_data
        off = 0
        for i in range(start, end):
            files[i] = raw[off:off+lengths[i]]
            off += lengths[i]
        previous = files[end-1]
    if rest or None in files:
        raise ValueError('incomplete coverage or trailing data')
    return files


def optimize(files):
    n = len(files)
    if not 1 <= n <= 14:
        raise ValueError('expected 1..14 input documents')
    prices = edges(files)
    plan, cost, states = search(n, prices)
    blob = encode(files, plan)
    if len(blob) != cost+2+4*n or decode(blob) != files:
        raise ValueError('price or recovery mismatch')
    single = len(encode(files, [list(range(n))]))
    # Best contiguous segmentation with canonical ordering.
    ordered = [2+4*n]
    for end in range(1,n+1):
        ordered.append(min(ordered[i]+prices[i-1,i,end] for i in range(end)))
    return blob, dict(plan=plan, total=len(blob), single=single, ordered=ordered[-1],
                      states=states, zlib=zlib.ZLIB_RUNTIME_VERSION,
                      edges=[[a,b,c,v] for (a,b,c),v in prices.items()])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', nargs='+', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--certify', action='store_true',
                        help='search for a lower bound and require Lean verification')
    args = parser.parse_args()
    blob, report = optimize([p.read_bytes() for p in args.inputs])
    if args.certify:
        from .order_dual import discover
        from .order_certificate import verify
        report['proof'] = discover(report, len(args.inputs))
        if report['proof'] is None:
            parser.error('no tight integer certificate found')
        verify(report)
    with args.output.open('xb') as f:
        f.write(blob)
    print(json.dumps(report))
