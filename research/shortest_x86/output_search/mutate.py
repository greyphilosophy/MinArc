"""Mutate grammar boundaries and copy encoding, relink, verify and retain best."""
from pathlib import Path
import argparse
import json
import math
import random
import subprocess as sp
import tempfile

from search import HERE, calgary, clock, digest, elapsed, verify


def propose(state, rng):
    lit, split, compact = state
    choices = [(lit, split, 1-compact)]
    for delta in (-32, -16, 16, 32):
        if 16 <= lit+delta < split:
            choices.append((lit+delta, split, compact))
        if lit < split+delta <= 240:
            choices.append((lit, split+delta, compact))
    return rng.choice(choices)


def evaluate(folder, data, state):
    def run(*args, **kw):
        return sp.run(args, cwd=folder, check=True, stdout=sp.PIPE, **kw).stdout
    lit, split, compact = state
    stats = run('./synth',*map(str,state),input=data)
    packet, *counts = map(int,stats.split())
    (folder/'stream3').replace(folder/'packet')
    if (folder/'packet').stat().st_size != packet:
        raise ValueError('price disagreement')
    defs = ['MASK=3',f'SIZE={len(data)}',f'LIT={lit}',f'SPLIT={split}',f'COMPACT={compact}']
    flags = [arg for d in defs for arg in ('--defsym',d)]
    run('as','--64',*flags,HERE/'reader.S','-o','reader.o')
    run('ld','-s','-z','noexecstack','reader.o','-o','direct')
    image = (folder/'direct').read_bytes()
    return image, dict(state=state, bytes=len(image), packet=packet, counts=counts,
                       overhead=len(image)-packet, sha=digest(image), **verify(image,data,folder))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--seed',type=int,default=17)
    args = parser.parse_args()
    start = clock()
    args.output.mkdir()
    data = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    rng = random.Random(args.seed)
    state = (128,192,0)
    seen = {}
    best = None
    report = dict(target=digest(data), seed=args.seed, steps=[])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        sp.run(['g++','-std=c++17','-O3',HERE/'synth.cpp','-o','synth'],cwd=folder,check=True)
        for i in range(16):
            proposal = propose(state,rng) if i else state
            if proposal not in seen:
                blob, seen[proposal] = evaluate(folder,data,proposal)
                if best is None or len(blob)<best:
                    best = len(blob)
                    (args.output/'direct.run').write_bytes(blob)
                    report.update(bytes=best,winner=digest(blob))
            delta = seen[proposal]['bytes']-seen[state]['bytes']
            temperature = max(1,len(data)*0.02*(0.8**i))
            accepted = delta <= 0 or rng.random() < math.exp(-delta/temperature)
            if accepted:
                state = proposal
            report['steps'].append(dict(proposal=proposal,accepted=accepted,delta=delta))
    report.update(rows=list(seen.values()),total=elapsed(start))
    (args.output/'mutations.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
