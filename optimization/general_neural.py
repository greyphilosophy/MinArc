"""General neural member selection. Profile IDs also specialize the ELF reader."""
from pathlib import Path
import subprocess

CORE = Path(__file__).resolve().parents[1] / 'core'
TAG = b'\x04'
NAMES = ('neuralMatch', 'neuralSparse')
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


def offers(data):
    if eligible(len(data)):
        for profile, name in enumerate(NAMES):
            yield profile, name, run('encode', profile, len(data), data)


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
