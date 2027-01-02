"""Private twelve-forecast hindsight replay. Only aggregate receipts leave the host."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from . import oracle as o
from .model import once
from .search import b, check_file, reference
from ..four_heads.worker import portable
from ..inheritance.model import render

# Preserve the original four prefixes. Subsequent additions follow individual
# stream price, with h15 before h11 to break their tie.
SIZES = dict(single_keep=493002, incumbent=493023, h00=493532, shared22000=493560,
             h16=493213, h02=493335, h15=493339, h11=493339, h31=493397,
             h08=493461, h01=493484, h04=493532)
BASE = ('single_keep','shared22000')


def control(name):
    if name == 'shared22000':
        return portable(name)
    if name != 'single_keep':
        raise ValueError(name)
    src,trie = render(name)
    return once(src,'asm("sqrtss %1,%0":"=x"(norm):"x"(norm));',
                'norm=__builtin_sqrtf(norm);'),trie


def prepare(cache, signals):
    b.signals(signals)
    pins = reference()
    for name in BASE:
        dst = cache/(name+'.forecast')
        if dst.exists():
            continue
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            w = Path(tmp)
            b.compile_model(w,name,control)
            path = w/'forecast'
            with path.open('xb') as f:
                subprocess.run([w/'probe',signals,str(b.d.r.N)],stdout=f,check=True)
            expected = o.MAIN if name=='single_keep' else pins[name]
            if o.digest(path)!=expected:
                raise ValueError('regenerated control mismatch: '+name)
            dst.hardlink_to(path)


def verify_receipt(row,name,digest):
    if row['name']!=name or row['main']!=SIZES[name] or row['forecast']!=digest:
        raise ValueError('receipt mismatch: '+name)


def validate(cache):
    pins = reference()
    hashes = {}
    for name in SIZES:
        path = cache/(name+'.forecast')
        h = check_file(path,name,pins)
        if name in BASE:
            if h!=(o.MAIN if name=='single_keep' else pins[name]):
                raise ValueError('control mismatch: '+name)
        else:
            verify_receipt(json.loads((cache/(name+'.json')).read_text()),name,h)
        hashes[name] = h
    return hashes


def measure(paths, hashes):
    if tuple(paths)!=tuple(SIZES) or tuple(hashes)!=tuple(SIZES):
        raise ValueError('wrong menu or order')
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        o.reader_inputs(w)
        subprocess.run(['g++','-O3','-I',w,o.HERE/'oracle.cpp','-o',w/'oracle'],check=True)
        first,*rest = paths.values()
        with first.open('rb') as f:
            p = subprocess.run([w/'oracle',*rest],cwd=w,stdin=f,capture_output=True)
        if p.returncode:
            raise ValueError('oracle failed: '+p.stderr.decode(errors='replace'))
    sizes = list(map(int,p.stderr.split()))
    if sizes != list(SIZES.values()):
        raise ValueError(f'individual arithmetic sizes disagree: {sizes}')
    rows = [tuple(map(int,line.split())) for line in p.stdout.splitlines()]
    o.check(rows)
    result = []
    for name,(_,count,q,size) in zip(SIZES,rows,strict=True):
        low = (q+(1<<27)-1)>>27
        result.append(dict(name=name,sha256=hashes[name],main=SIZES[name],
                           changed=count,charge=q,floor=low,replay=size))
    return result


def check_reference(rows):
    expected = json.loads((o.HERE/'twelve.json').read_text())
    if rows != expected or [r['name'] for r in rows] != list(SIZES):
        raise ValueError('forecast or arithmetic results differ from the reference')
    if len({r['sha256'] for r in rows}) != 12:
        raise ValueError('duplicate forecast')
    pins = reference()
    for row in rows:
        q = row['charge']
        if row['floor'] != (q+134217727)//134217728 or row['main'] != SIZES[row['name']]:
            raise ValueError('incorrect charge or source length')
    if [r['sha256'] for r in rows[:4]] != [o.MAIN, *(pins[n] for n in o.ORDER)]:
        raise ValueError('control pins')
    o.check([(i,r['changed'],r['charge'],r['replay']) for i,r in enumerate(rows)])
    pairs = ', '.join(f"({r['charge']},{r['replay']})" for r in rows)
    if pairs not in ' '.join((o.HERE/'Twelve.lean').read_text().split()):
        raise ValueError('Lean receipt mismatch')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--signals',type=Path,help='generate missing controls')
    a = parser.parse_args()
    cache = a.cache.resolve()
    if sys.byteorder!='little':
        raise ValueError('little endian required')
    if a.signals:
        prepare(cache,a.signals.resolve())
    hashes = validate(cache)
    rows = measure({n:cache/(n+'.forecast') for n in SIZES},hashes)
    print(json.dumps(rows,indent=2))
    check_reference(rows)


if __name__=='__main__':
    main()
