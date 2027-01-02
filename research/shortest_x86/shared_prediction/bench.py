"""Price replacement readers over the two fixed single-bank payloads."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from .model import variant
from ..match_champion.bench import BASE, PIN, price
from ..suffix.screen import signals
from ..tempering.global_fit import configure
from ..tempering import audit as prior
from ..sharing import run as r
from ..head_search.compact import edit, STREAM

SEED = 'd51ceefb3b4ea1df645868a3973680e8ab2d62db7570dddde4b2aabaa9fb75fb'
RAW = 'b41500bf553a22d424a38eb25496af8cbdb12e25608b4654bf9d7ac67596919f'
LONG = '86c69fb588dd1c41735eb89b354d274ee2a2643f7c810361bcdcb014a8306f06'
HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def forecast(work, index, cache):
    src, trie = variant(index)
    (work/'adaptive_expert.h').write_text(src)
    (work/'backoff.h').write_text(trie)
    subprocess.run(['g++', '-O3', '-ffp-contract=off', '-I', work,
                    r.X/'suffix/probe.cpp', '-o', work/'probe'], check=True)
    out = work/'forecast'
    with out.open('wb') as f:
        subprocess.run([work/'probe', cache, str(r.N)], stdout=f, check=True)
    r.check(digest(out) == PIN)
    return out


def recode(work, source):
    subprocess.run(['g++', '-O3', '-I', work, r.X/'precision/trace.cpp',
                    '-o', work/'trace'], check=True)
    subprocess.run(['g++', '-O3', '-I', work, r.X/'head_search/long20.cpp',
                    '-o', work/'filter'], check=True)
    with source.open('rb') as f, (work/'corrected').open('wb') as out:
        subprocess.run([work/'filter'], stdin=f, stdout=out, check=True)
    for mode, stream, pin in [('raw',source,RAW), ('long20',work/'corrected',STREAM)]:
        with stream.open('rb') as f:
            subprocess.run([work/'trace', '0', '8'], stdin=f, cwd=work, check=True)
        r.check(digest(work/'main') == pin)
        (work/'main').rename(work/mode)


def build(work, packet, index, mode):
    src, trie = variant(index)
    reader = (work/'original').read_text()
    (work/'reader').write_text(edit(reader, 1) if mode == 'long20' else reader)
    (work/'backoff.h').write_text(trie)
    shutil.copyfile(work/mode, work/'main')
    elf, row = price(work, packet, src)
    if index == 0:
        r.check(row['sha'] == (BASE if mode == 'raw' else LONG))
    return elf, dict(row, index=index, mode=mode)


def verify(elf):
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'winner'
        exe.write_bytes(elf)
        exe.chmod(0o700)
        run = subprocess.run([exe], cwd=tmp, env={}, stdin=subprocess.DEVNULL,
                             capture_output=True, check=True)
    r.check(not run.stderr and len(run.stdout) == 3141622)
    offset = 0
    lengths = [111261,768771,610856,102400,377109,21504,246814,
               53161,82199,513216,39611,71646,49379,93695]
    lines = (r.X.parent/'calgary.sha256').read_text().splitlines()
    for line, length in zip(lines, lengths, strict=True):
        chunk = run.stdout[offset:offset+length]
        r.check(r.sha256(chunk).hexdigest() == line.split()[0])
        offset += length
    r.check(offset == len(run.stdout))
    return r.sha256(run.stdout).hexdigest()


def run(work, seed, cache):
    # Execute the pinned MinArc seed only, never a supplied arbitrary reader.
    blob = seed.read_bytes()
    r.check(r.sha256(blob).hexdigest() == SEED)
    signals(cache)
    work.mkdir()
    tail = r.handoff(blob)[-558116:]
    packet = tail[:42267] + bytes(493002) + tail[-22826:]
    (work/'side').write_bytes(tail[-22826:-18253])
    header = configure(work, prior.read('descent')['winner'], prior.read('pool')['params'], 64)
    (work/'composition.h').write_text(header)
    (work/'reader').rename(work/'original')
    recode(work, forecast(work, 0, cache))
    rows = []
    best = None
    for mode in ('raw', 'long20'):
        for index in range(48):
            elf, row = build(work, packet, index, mode)
            rows.append(row)
            if best is None or row['total'] < best['total']:
                best = row
                (work/'winner.run').write_bytes(elf)
    (work/'grid.json').write_text(json.dumps(rows, indent=2)+'\n')
    raw_best = min(rows[:48], key=lambda row: row['total'])
    forecast(work, raw_best['index'], cache)
    if raw_best != best:
        raw, rebuilt = build(work, packet, raw_best['index'], 'raw')
        r.check(rebuilt == raw_best)
        print(raw_best, verify(raw))
        forecast(work, best['index'], cache)
    winner = (work/'winner.run').read_bytes()
    r.check(r.sha256(winner).hexdigest() == best['sha'])
    print(best, verify(winner))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('out','seed','signals'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    run(args.out.resolve(), args.seed.resolve(), args.signals.resolve())
