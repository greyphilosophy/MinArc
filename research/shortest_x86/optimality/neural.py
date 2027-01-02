"""Pre-training bounds for raw-bit neural readers using dynamics_interval.h."""
import argparse
import json
from pathlib import Path


def conflicts(raw, history, epoch):
    """Group by update block, bit phase and low history, MSB first."""
    mask = (1 << history)-1
    suffix = paired = 0
    counts = {}
    for i, byte in enumerate(raw):
        if epoch and i % epoch == 0:
            paired += sum(min(c) for c in counts.values())
            counts.clear()
        for j in range(7, -1, -1):
            key = suffix*8+j
            if key not in counts:
                counts[key] = [0, 0]
            y = (byte >> j) & 1
            counts[key][y] += 1
            suffix = (suffix*2+y) & mask
    return paired + sum(min(c) for c in counts.values())


def rate(factor):
    # Largest integer u such that factor^1024 * 2^u <= 65536^1024.
    return 16384 - (factor**1024 - 1).bit_length()


def screen(bits, pairs, width, cap, bias, overhead, target):
    if min(bits, pairs, width, cap, bias, overhead, target) < 0 or 2*pairs > bits:
        raise ValueError('invalid dimensions or costs')
    factor = min(65536, 32769 + bias + width*cap)
    single = rate(factor)
    units = pairs*max(2047, 2*single) + (bits-2*pairs)*single
    floor = overhead + (units+8191)//8192
    return dict(width=width, bits=bits, opposite_pairs=pairs,
                units_per_single=single, minimum_bytes=floor,
                verdict='cannot improve' if floor >= target else 'unknown')


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', type=Path)
    p.add_argument('--target', required=True, type=int, help='incumbent complete bytes')
    p.add_argument('--history', type=int, choices=range(21), default=8)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--adaptive', action='store_true', help='allow arbitrary recurrent state and per-bit learning')
    mode.add_argument('--epoch', type=int, default=0, help='fixed weights per N bytes, 0 for whole file')
    p.add_argument('--widths', type=int, nargs='+', default=[32, 64, 128, 256])
    p.add_argument('--cap', type=int, default=32768, help='max Q16 contribution per hidden unit')
    p.add_argument('--bias', type=int, default=0, help='max absolute Q16 bias and bypass contribution')
    p.add_argument('--overhead', type=int, default=0, help='proven minimum nonstream bytes')
    args = p.parse_args(argv)
    if min(args.epoch, args.bias, args.cap, args.target, args.overhead, *args.widths) < 0:
        p.error('negative parameter')
    raw = args.file.read_bytes()
    pairs = 0 if args.adaptive else conflicts(raw, args.history, args.epoch)
    rows = [screen(8*len(raw), pairs, w, args.cap, args.bias, args.overhead, args.target)
            for w in args.widths]
    print(json.dumps(dict(history=args.history, epoch=args.epoch, cap=args.cap,
                          bias=args.bias, overhead=args.overhead, target=args.target,
                          scope=('raw MSB, arbitrary state, U32' if args.adaptive else
                                 'raw MSB, phase and suffix only, fixed within epoch, U32'),
                          candidates=rows), indent=2))
