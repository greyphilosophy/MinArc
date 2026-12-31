"""Whole-file Joint 2 and adaptive tree offers for General. Encoder only."""
import hashlib
import os
import resource
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / 'core'
LIMIT = 1 << 30
REGION = 1 << 26


def eligible(packet, size):
    """Only internally generated Aspen packets with every region in mode 3."""
    with packet.open('rb') as f:
        head = f.read(12)
        if len(head) != 12:
            return False
        magic, n, model = struct.unpack('<4sII', head)
        if magic != b'FJX2' or n != size or not 0 < n <= LIMIT:
            return False
        f.seek(model, 1)
        for _ in range(0, n, REGION):
            if f.read(1) != b'\x03':
                return False
            f.seek(4, 1)
            for _ in range(8):
                length = f.read(4)
                if len(length) != 4:
                    return False
                f.seek(int.from_bytes(length, 'little'), 1)
        return f.tell() == packet.stat().st_size


def cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def refine(src, packet, work, timings):
    """Replay both heuristic trials. The local score never authorizes a win."""
    work.mkdir()
    n = src.stat().st_size

    def run(tool, *args, output=None):
        before, start = cpu(), time.monotonic()
        with open(output or os.devnull, 'wb') as out:
            subprocess.run([CORE/'feedback'/tool, *args], cwd=work, stdout=out,
                           stderr=subprocess.PIPE, check=True)
        timings.append(dict(tool=tool, cpu_s=round(cpu()-before, 5),
                            wall_s=round(time.monotonic()-start, 5)))

    def trial(name):
        run('charge', name)
        run('replay', src, name, name)
        model = work/(name+'.asp')
        path = work/(name+'.min')
        with path.open('xb') as out:
            out.write(struct.pack('<4sII', b'FJX2', n, model.stat().st_size))
            parts = [work/f'{name}.{i}' for i in range((n+REGION-1)//REGION)]
            for part in [model, *parts]:
                with part.open('rb') as f:
                    shutil.copyfileobj(f, out)
        return path

    raw = work/'raw'
    run('measure', packet, output=raw)
    if digest(raw) != digest(src):
        raise ValueError('feedback measurement mismatch')
    raw.unlink()
    run('charge', 'original')
    with packet.open('rb') as f:
        _, _, k = struct.unpack('<4sII', f.read(12))
        if f.read(k) != (work/'original.asp').read_bytes():
            raise ValueError('feedback tree mismatch')
    run('propose', 'original', 'measure', '0.75', '0.64', 'proposal')
    yield 'proposal', trial('proposal')
    run('select', 'proposal', 'selected')
    yield 'selected', trial('selected')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').digest()


def compete(src, out, temp, feedback, recover):
    """Select only strict improvements, including the entire MNP1 envelope."""
    n = src.stat().st_size
    best = out.stat().st_size
    info = dict(prior_bytes=best, winner='incumbent', selected_bytes=best,
                offers={}, stages=[])
    if not 80 < n <= LIMIT:
        info['skip'] = 'outside 81 bytes through 1 GiB'
        return info
    packet = temp/'whole'
    info['reuse'] = packet.exists()
    if not info['reuse']:
        if best <= 90:
            return info
        before = cpu()
        subprocess.run([sys.executable, CORE/'pack.py', src, packet],
                       cwd=temp, stdout=subprocess.DEVNULL, check=True)
        info['fit_cpu_s'] = round(cpu()-before, 5)
    raw_hash = digest(src)

    def offer(name, path):
        nonlocal best
        length = path.stat().st_size
        row = dict(member=length, total=88+length)
        info['offers'][name] = row
        if row['total'] >= best or length > n+1:
            return
        candidate = temp/'candidate'
        with candidate.open('wb') as dst, path.open('rb') as f:
            dst.write(struct.pack('<4sQI32sII32s', b'MNP1', n, n, raw_hash,
                                  n, length, digest(path)))
            shutil.copyfileobj(f, dst)
        restored = temp/'verified'
        recover(candidate, restored, temp, [])
        if digest(restored) != raw_hash or candidate.stat().st_size != row['total']:
            raise ValueError('whole-file trial failed verification')
        restored.unlink()
        os.replace(candidate, out)
        best = row['total']
        info.update(winner=name, selected_bytes=best)

    offer('shared', packet)
    if feedback:
        if eligible(packet, n):
            for name, path in refine(src, packet, temp/'feedback', info['stages']):
                offer(name, path)
        else:
            info['skip'] = 'feedback requires FJX2 and mode 3 throughout'
    return info
