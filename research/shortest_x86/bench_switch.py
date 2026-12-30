"""Measure full executable selection, with a second isolated replay per input."""
import argparse
import json
from pathlib import Path
import random
import subprocess

import standalone as s

from bench_auto import measure, environment, cases


def samples(folder):
    yield 'random16k',random.Random(42).randbytes(16384)
    book=None
    for name,data in cases(folder):
        if name=='book2':
            for size in (131072,262144,524288,len(data)):
                yield f'book1+book2-{size}',book+data[:size]
        if name=='book1':
            book=data
            for size in (32768,65536,131072,262144):
                yield f'book1-{size}',data[:size]
        if name not in ('ramp','pair','greeting','noise','mixed'):
            yield name,data


def run(case):
    name,data=case
    result=measure(data,())
    if result['output_bytes']>result['before_switch_bytes']:
        raise ValueError('regression')
    return dict(case=name,**result)


def verify(receipts,audit=None):
    # A skipped stream contributes a lower bound. Taking the minimum with
    # its incumbent must already give the same result at this lower price.
    code=[(s.ROOT/'Switch.lean').read_text(),'open ShortestX86.Switch']
    controls={}
    if audit:
        with audit.open() as f:
            for line in f:
                row=json.loads(line)
                if row['case'] in controls:
                    raise ValueError('duplicate audit')
                controls[row['case']]=row
    with receipts.open() as f:
        next(f)  # toolchain
        for line in f:
            r=json.loads(line)
            base=min(r[k] for k in ('literal_elf','deflate_elf','period_elf') if r[k] is not None)
            online=r['ocm1_reader']+r['ocm1_floor']
            local=r['switch_reader']+r['switch_floor']
            cost=r['output_bytes']
            if audit:
                a=controls.pop(r['case'])
                if (a['sha256']!=r['sha256'] or a['reader']!=r['switch_reader']
                        or a['payload']+a['reader']!=a['total']
                        or (r['switch']=='verified' and a['total']!=local)):
                    raise ValueError(r['case'])
                code.append(f"example : {local} ≤ {a['total']} := by decide")
                code.append(f"example : min (min {base} {online}) {a['total']} = {cost} := by decide")
            code.append(f"example : initial {r['input_bytes']} = {r['switch_minimum']} := by decide")
            code.append(f"example : choose id {base} {online} = {r['before_switch_bytes']} := by decide")
            code.append(f'example : choose id (choose id {base} {online}) {local} = {cost} := by decide')
    if controls or len(code)==2:
        raise ValueError('unmatched or missing receipts')
    subprocess.run(['lean','-DwarningAsError=true','--stdin'],
                   input='\n'.join(code),text=True,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('folder',type=Path,nargs='?')
    mode.add_argument('--verify',type=Path)
    parser.add_argument('--audit',type=Path)
    args=parser.parse_args()
    if args.audit and not args.verify:
        parser.error('--audit requires --verify')
    if args.verify:
        verify(args.verify,args.audit)
        raise SystemExit
    print(json.dumps(environment()),flush=True)
    for sample in samples(args.folder):
        print(json.dumps(run(sample)),flush=True)
