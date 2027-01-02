"""General neural member selection. Profile IDs also specialize the ELF reader."""
from pathlib import Path
import subprocess
from collections import Counter
from itertools import accumulate

CORE = Path(__file__).resolve().parents[1] / 'core'
TAG = b'\x04'
NAMES = ('neuralMatch', 'neuralSparse', 'synth8', 'synth16', 'synth32')
MIN_BYTES = 32768
MAX_BYTES = 1 << 26


def eligible(n):
    return MIN_BYTES <= n <= MAX_BYTES


def run(mode, profile, n, data):
    if profile not in range(len(NAMES)) or not eligible(n):
        raise ValueError('unsupported neural member')
    proc = subprocess.run([CORE / f'neural_{mode}_{profile}'],
                          input=n.to_bytes(4, 'little') + data, capture_output=True)
    if proc.returncode:
        raise ValueError(f'neural {mode} failed for {NAMES[profile]}')
    return proc.stdout


def decode(packet, n):
    if len(packet) < 6 or packet[:1] != TAG:
        raise ValueError('invalid neural packet')
    result = run('decode', packet[1], n, packet[2:])
    if len(result) != n:
        raise ValueError('wrong neural output size')
    return result


def synthesize(data, regions=None):
    """Bound modeling work independently of member size."""
    sample = data[:65536]
    counts = [Counter() for _ in range(256)]
    previous = 0
    for value in sample:
        counts[previous][value] += 1
        previous = value
    modes = [min(row, key=lambda y: (-row[y], y)) if row else None for row in counts]
    labels = sorted(set(modes) - {None})
    rank = len(labels)
    model = next(i for i in (2, 3, 4) if rank <= 8 * (8 << (i-2)))
    ids = {label: i for i, label in enumerate(labels)}
    routes = bytes(ids.get(m, 0) for m in modes)
    if regions is not None:
        if sum(regions) != len(data) or any(type(n) is not int or n <= 0 for n in regions):
            raise ValueError('invalid neural document lengths')
        cuts = list(accumulate(regions))[:-1][:255]
    else:
        cuts = []
        start = 0
        while len(cuts) < 255:
            end = data.find(b'\f', start + 4095) + 1
            if not end or end + 4096 > len(data):
                break
            cuts.append(end)
            start = end
    plan = bytearray(routes + bytes([len(cuts)]))
    edges = [0, *cuts, len(data)]
    for lo, cut, hi in zip(edges, cuts, edges[2:]):
        size = min(4096, cut-lo, hi-cut)
        left, right = Counter(data[cut-size:cut]), Counter(data[cut:cut+size])
        overlap = sum((left & right).values())
        keep = 2*overlap >= size
        plan.extend((2*cut + keep).to_bytes(4, 'little'))
    return model, bytes(plan), rank


def offers(data, regions=None):
    if eligible(len(data)):
        for profile in (0, 1):
            yield profile, NAMES[profile], run('encode', profile, len(data), data)
        profile, plan, _ = synthesize(data, regions)
        yield profile, NAMES[profile], plan + run('encode', profile, len(data), plan + data)


def choose(data, incumbent):
    prices = {}
    best = incumbent
    for profile, name, stream in offers(data):
        packet = TAG + bytes([profile]) + stream
        prices[name] = len(packet)
        if len(packet) < len(best):
            best = packet
    if best is not incumbent and decode(best, len(data)) != data:
        raise ValueError('neural replay mismatch')
    return best, prices
