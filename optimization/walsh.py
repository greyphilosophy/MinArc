# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Alfred Sturges and MinArc contributors
"""A compact portable specialization of the Calgary masked-history search.

The pilot proposes masks. Only a complete byte price can win. One byte carries
the mask, the last four carry the final lower endpoint. No weights are shared.
"""
from hashlib import sha256
from random import Random
from struct import Struct

LIMIT = 8 << 20
PILOT = 4096
HEADER = Struct('<4sQI32s')
MASKS = tuple(x for x in range(256) if x.bit_count() == 4)
FULL = (1 << 32) - 1


def _check(ok):
    if not ok:
        raise ValueError('invalid Walsh record')


def _transform(col):
    values = col.copy()
    width = 1
    while width < 256:
        for pos in range(0, 256, 2 * width):
            for j in range(pos, pos + width):
                x, y = values[j], values[j + width]
                values[j], values[j + width] = x + y, x - y
        width *= 2
    return values


def propose(data):
    """Mask previous bytes correlated with deviations from the mean bit rates."""
    counts = [0] * 256
    columns = [[0] * 256 for _ in range(8)]
    last = 0
    for byte in data:
        counts[last] += 1
        for j in range(8):
            columns[j][last] += (byte >> j) & 1
        last = byte
    energy = dict.fromkeys(MASKS, 0)
    for col in columns:
        ones = sum(col)
        coeff = _transform([len(data)*v - ones*n for v,n in zip(col, counts)])
        for m in MASKS:
            energy[m] += coeff[m]**2
    peak = max(MASKS, key=energy.get)
    plans = list(dict.fromkeys((15, peak)))
    for m in plans:
        energy[m] = 0
    total = sum(energy.values())
    if total:
        ticket = Random(20261230).randrange(total)
        for m, mass in energy.items():
            if ticket < mass:
                plans.append(m)
                break
            ticket -= mass
    return plans


def _run(n, mask, data=None, packet=None):
    reading = packet is not None
    lo, hi = 0, FULL
    if reading:
        x = int.from_bytes(packet[1:5], 'big')
        pos = 5
    out = bytearray() if reading else bytearray([mask])
    # Twice the observed counts with a half-count prior in both directions.
    ones, totals = [1] * 2048, [2] * 2048
    last = 0
    for i in range(n):
        base = (last & mask) << 3
        byte = 0
        for j in range(7, -1, -1):
            k = base + j
            p = (ones[k] << 15) // totals[k]
            cut = lo + (((hi-lo)*(2*p+1)) >> 16)
            bit = int(x <= cut) if reading else (data[i] >> j) & 1
            if bit:
                hi = cut
                ones[k] += 2
            else:
                lo = cut + 1
            byte = 2*byte + bit
            totals[k] += 2
            if totals[k] >= 4096:
                ones[k] = (ones[k] >> 1) | 1
                totals[k] >>= 1
            while (lo ^ hi) < (1 << 24):
                if reading:
                    _check(pos < len(packet))
                    x = (x << 8) & FULL | packet[pos]
                    pos += 1
                else:
                    out.append(lo >> 24)
                lo = (lo << 8) & FULL
                hi = ((hi << 8) & FULL) | 255
        last = byte
        if reading:
            out.append(byte)
    if reading:
        _check(pos == len(packet) and x == lo)
    else:
        out.extend(lo.to_bytes(4, 'big'))
    return bytes(out)


def encode(data, hint=None, stats=None):
    _check(0 < len(data) <= LIMIT)
    reuse = type(hint) is int and hint in MASKS
    if reuse:
        # A hint skips discovery only. The caller still prices and decodes.
        mask = hint
        trials = 0
    else:
        pilot = data[:PILOT]
        choices = propose(pilot)
        trials = len(choices)
        best = min((_run(len(pilot), m, data=pilot) for m in choices), key=len)
        mask = best[0]
    if stats is not None:
        stats.update(mask=mask, reused=reuse, pilot_trials=trials)
    if not reuse and len(data) <= PILOT:
        return best
    return _run(len(data), mask, data=data)


def decode(packet, n):
    _check(type(n) is int and 0 < n <= LIMIT and len(packet) >= 5 and packet[0] in MASKS)
    return _run(n, packet[0], packet=packet)


def offer(raw, prior):
    stats = dict(prior_bytes=prior)
    packet = encode(raw, stats=stats)
    price = HEADER.size + len(packet)
    stats.update(proposed_bytes=price, selected_bytes=min(prior,price))
    if price >= prior:
        return None, stats
    _check(decode(packet,len(raw)) == raw)
    return HEADER.pack(b'MNW1',len(raw),len(packet),sha256(raw).digest()) + packet, stats


def restore(head, stream):
    magic, n, size, digest = HEADER.unpack(head)
    _check(magic == b'MNW1' and 0 < n <= LIMIT and 5 <= size <= 4*n*8+5)
    packet = stream.read(size)
    _check(len(packet) == size and not stream.read(1))
    raw = decode(packet,n)
    _check(sha256(raw).digest() == digest)
    return raw
