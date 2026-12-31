"""Run with python3 -m research.bench_flex INPUT NEW_WORK_DIR."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import minarc as m
from optimization import flex_feedback as ff


def verify(src, path, work, label):
    data = path.read_bytes()
    n = src.stat().st_size
    wire = work/(label+'.mnp')
    wire.write_bytes(m.HEADER.pack(m.VARIABLE, n, n, ff.digest(src)) +
                     m.FRAME.pack(n, len(data), ff.digest(path)) + data)
    start = ff.cpu()
    with tempfile.TemporaryDirectory(dir=work) as td:
        dest = Path(td)/'raw.out'
        m.recover(wire, dest, Path(td), [])
        if dest.read_bytes() != src.read_bytes():
            raise ValueError(label)
    row = dict(total=wire.stat().st_size, archive_sha256=m.digest(wire),
               decode_child_cpu_s=round(ff.cpu()-start, 5), exact=True)
    if data[:4] == b'FJX2':
        model = int.from_bytes(data[8:12], 'little')
        row.update(tree=model, framing=137, payload=len(data)-49-model)
    return row


def trials(src, d):
    stages = []
    if not ff.eligible(d/'base', src.stat().st_size):
        raise ValueError('benchmark expects a full-mixer FJX2 source')
    for label, packet in ff.refine(src, d/'base', d/'feedback', stages):
        print(label, packet.stat().st_size, flush=True)
    (d/'stages.json').write_text(json.dumps(stages))


def prepare(src, d):
    d.mkdir()
    with (d/'pack.json').open('wb') as out:
        subprocess.run([sys.executable, m.CORE/'pack.py', src, d/'base'],
                       stdout=out, check=True)
    with (d/'online').open('wb') as out, (d/'online.log').open('wb') as log:
        subprocess.run([m.CORE/'online','c',src],stdout=out,stderr=log,check=True)
    for cmd, a, b, report in [('compress',src,d/'chunks','chunks'),
                              ('decompress',d/'chunks',d/'back','restore')]:
        with (d/(report+'.json')).open('wb') as out:
            subprocess.run([sys.executable,m.ROOT/'minarc.py',cmd,a,b,'-j1'] +
                           (['--chunk-mib','1'] if cmd=='compress' else []),
                           stdout=out, check=True)
    for cmd, a, b, report in [('compress',src,d/'fixed','fixed'),
                              ('decompress',d/'fixed',d/'fixedraw','fixedrestore')]:
        with (d/(report+'.json')).open('wb') as out:
            subprocess.run([sys.executable,m.ROOT/'minarc.py',cmd,a,b,'-j1'] +
                           (['--chunk-mib','1','--general-only'] if cmd=='compress' else []),
                           stdout=out, check=True)
    trials(src, d)


def summary(src, d):
    def read(key):
        return json.loads((d/(key+'.json')).read_text())
    if src.read_bytes() != (d/'back').read_bytes():
        raise ValueError('chunk round trip')
    if src.read_bytes() != (d/'fixedraw').read_bytes():
        raise ValueError('Joint 2 chunk round trip')
    rows = {name: read(name+'-check') for name in ['base','proposal','selected','online']}
    fit = read('pack')
    timings = read('stages')
    online_cpu = float((d/'online.log').read_text().split('cpu_s ')[-1].split()[0])
    costs = dict(joint_cpu_s=fit['encode_cpu_s'], ocm1_cpu_s=online_cpu,
                 feedback_child_cpu_s=round(sum(x['cpu_s'] for x in timings),5))
    # Use the same ordering as the CLI. Ties retain the first offer.
    prices = {name: rows[name]['total'] for name in ('base','online','proposal','selected')}
    split = {'chunks':read('chunks')['output_bytes'],
             **{name:prices[name] for name in ('base','proposal','selected')}}
    return dict(default_winner=min(prices,key=prices.get),split_winner=min(split,key=split.get),
                joint_one_mib=read('fixed'),joint_one_mib_check=read('fixedrestore'),
                input_bytes=src.stat().st_size,sha256=m.digest(src),offers=rows,
                one_mib=read('chunks'),one_mib_check=read('restore'),costs=costs,stages=timings)


def check(src,d,name):
    path = d/name if name in ('base','online') else d/'feedback'/(name+'.min')
    row = verify(src,path,d,name)
    (d/(name+'-check.json')).write_text(json.dumps(row))


if __name__=='__main__':
    os.environ.update(OMP_NUM_THREADS='1', OMP_STACKSIZE='32M')
    src, d = (Path(a).resolve() for a in sys.argv[1:])
    prepare(src,d)
    for name in ['base','proposal','selected','online']:
        check(src,d,name)
    print(json.dumps(summary(src,d),indent=2))
