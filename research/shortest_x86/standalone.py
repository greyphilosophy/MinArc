"""Build Linux x86-64 stdout executables. Never run arbitrary candidate code."""
import argparse
import hashlib
from functools import lru_cache
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parent
BASE = 0x400000
HEADER = 176


@lru_cache(None)
def compile_reader(mode):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)/'reader'
        flags = {'literal':['-DLITERAL'],'period':['-DPERIOD'],'deflate':[],'grouped':['-DGROUPED'],'applicable':['-DAPPLICABLE'],'primitive':['-DPRIMITIVE'],'derived':['-DDERIVED']}[mode]
        subprocess.run(['gcc','-Oz','-ffreestanding','-fno-pie','-no-pie','-nostdlib',
                        '-fno-stack-protector','-fno-asynchronous-unwind-tables',
                        '-Wl,--build-id=none','-Wl,-T,'+str(ROOT/'code.ld'),*flags,
                        ROOT/'inflate.c','-o',p],check=True)
        entry, = struct.unpack_from('<Q',p.read_bytes(),24)
        subprocess.run(['objcopy','-O','binary','-j','.text',p,p.with_suffix('.bin')],check=True)
        return entry,p.with_suffix('.bin').read_bytes()


def image(payload,mode='deflate',output_length=None):
    entry,code = compile_reader(mode)
    if mode=='period':
        if not payload or len(payload)!=payload[0]+2 or output_length is None:
            raise ValueError('bad pattern')
    size = HEADER+len(code)+8+len(payload)
    def segment(kind,flags,n,align):
        return struct.pack('<II6Q',kind,flags,0,BASE,BASE,n,n,align)
    header = struct.pack('<16sHHI3QI6H',b'\x7fELF\x02\x01\x01',2,62,1,entry,64,0,
                         0,64,56,2,0,0,0)
    header += segment(1,5,size,4096)+segment(0x6474e551,6,0,16)
    return header+code+struct.pack('<Q',output_length if mode=='period' else len(payload))+payload


def write(path,blob):
    with path.open('xb') as f:
        f.write(blob)
    path.chmod(0o700)


def choose(data):
    stream = zlib.compress(data,9,-15)
    if zlib.decompress(stream,-15)!=data:
        raise ValueError('bad payload')
    choices = {'literal':image(data,'literal'),'deflate':image(stream)}
    if data:
        sample = data[:512]
        for width in range(1,min(256,len(sample))+1):
            if sample[width:]==sample[:-width] and data[width:]==data[:-width]:
                choices['period']=image(bytes([width-1])+data[:width],'period',len(data))
                break
    winner = min(choices,key=lambda k:len(choices[k]))
    return choices[winner],dict(selected=winner,input_bytes=len(data),
        deflate_payload=len(stream),literal_elf=len(choices['literal']),
        deflate_elf=len(choices['deflate']),period_elf=len(choices['period']) if 'period' in choices else None,output_bytes=len(choices[winner]))


def allowance(incumbent,reader):
    return max(0,incumbent-reader-1)


def backend():
    import sys
    sys.path.insert(0,str(ROOT.parents[1]))
    try:
        from optimization import sfx
    finally:
        sys.path.pop(0)
    return sfx


def template(work,n,capacity):
    """Link the real OCM1 reader once. Reserve space for any winning payload."""
    sfx = backend()
    marker = b'OCM1-end'
    with (work/'payload').open('wb') as f:
        f.write(marker)
        f.truncate(capacity)
    sfx.tiny(work,n,['-DONLINE'])
    image = work/'image'
    size = image.stat().st_size
    with image.open('rb') as f:
        prefix = f.read(size-capacity)
        if (f.read(len(marker))!=marker or
                struct.unpack_from('<QQ',prefix,96)!=(size,size) or
                struct.unpack_from('<IIQ',prefix,64)!=(1,5,0)):
            raise RuntimeError('unsupported OCM1 ELF layout')
    return prefix


def attach(prefix,payload):
    header = bytearray(prefix)
    size = len(header)+len(payload)
    # Shorten the last section of the first LOAD. All virtual addresses,
    # including the separate page-aligned zero-initialized LOAD, stay fixed.
    struct.pack_into('<QQ',header,96,size,size)
    return bytes(header)+payload


def bounded(data,cap,work):
    compiler = work/'bounded'
    subprocess.run(['g++','-std=c++17','-O3','-fopenmp',ROOT/'bounded.cpp',
                    '-lz','-o',compiler],check=True)
    p = subprocess.run([compiler,str(len(data)),str(cap)],input=data,stdout=subprocess.PIPE)
    if p.returncode==3:
        decisions,floor = map(int,p.stdout.split())
        if floor<=cap:
            raise RuntimeError('invalid OCM1 stopping bound')
        return None,decisions,floor
    p.check_returncode()
    if not 5<=len(p.stdout)<=cap:
        raise RuntimeError('invalid OCM1 price')
    return p.stdout,8*len(data),len(p.stdout)


def online(data):
    incumbent,report = choose(data)
    report['previous'] = report['selected']
    report['previous_bytes'] = len(incumbent)
    if not 0<len(data)<=1<<26:
        report['ocm1'] = 'outside-model-range'
        return incumbent,report
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        prefix = template(work,len(data),len(incumbent))
        cap = allowance(len(incumbent),len(prefix))
        report.update(ocm1_reader=len(prefix),ocm1_allowance=cap)
        if cap<5:
            report.update(ocm1='reader-floor',ocm1_floor=5,ocm1_decisions=0)
            return incumbent,report
        payload,decisions,floor = bounded(data,cap,work)
        report.update(ocm1_floor=floor,ocm1_decisions=decisions)
        if payload is None:
            report['ocm1']='prefix-floor'
            return incumbent,report
        blob = attach(prefix,payload)
        path = work/'verify'
        write(path,blob)
        if len(blob)>=len(incumbent) or subprocess.check_output([path],cwd=work,env={})!=data:
            raise RuntimeError('OCM1 replay or size mismatch')
        report.update(ocm1='verified',selected='OCM1',output_bytes=len(blob))
        return blob,report


def switch_floor(n):
    rows = (n+16383)//16384
    return 11+(n+32767)//32768+(33+3*rows+7)//8


def switch_fit(work,data,cap):
    import os
    (work/'input').write_bytes(data)
    subprocess.run(['g++','-std=c++17','-O3','-fopenmp',ROOT/'switch_bound.cpp',
                    '-lz','-o',work/'fit'],check=True)
    env = dict(os.environ,OMP_NUM_THREADS='1')
    env.pop('MINARC_SWITCH_COSTS',None)
    p = subprocess.run(['./fit','encode','input','base','adaptive','local',str(cap)],
                       cwd=work,env=env,stdout=subprocess.PIPE)
    if p.returncode==3:
        position,floor = map(int,p.stdout.split())
        if floor<=cap or not 0<position<=len(data):
            raise RuntimeError('invalid CompactSwitch stopping bound')
        return None,position,floor
    p.check_returncode()
    payload,_ = backend().compact_switch((work/'local').read_bytes(),len(data))
    return payload,len(data),len(payload)


def automatic(data):
    incumbent,report = online(data)
    n = len(data)
    report.update(before_switch=report['selected'],before_switch_bytes=len(incumbent))
    if not 0<n<=1<<26:
        report['switch']='outside-model-range'
        return incumbent,report
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        def link(payload):
            (work/'payload').write_bytes(payload)
            backend().tiny(work,n,['-DMINARC_SWITCH_ELF','-Wl,--no-relax'])
            blob = (work/'image').read_bytes()
            if not blob.endswith(payload):
                raise RuntimeError('unsupported CompactSwitch ELF layout')
            return blob
        # Packet is last. Disable relaxation so its length cannot shrink code.
        probe = b'CompactSwitch'
        reader = len(link(probe))-len(probe)
        cap = allowance(len(incumbent),reader)
        floor = switch_floor(n)
        report.update(switch_reader=reader,switch_allowance=cap,switch_minimum=floor)
        if floor>cap:
            report.update(switch='reader-floor',switch_floor=floor,switch_position=0)
            return incumbent,report
        payload,pos,floor = switch_fit(work,data,cap)
        report.update(switch_floor=floor,switch_position=pos)
        if payload is None or len(payload)>cap:
            report['switch']='prefix-floor' if payload is None else 'final-price'
            return incumbent,report
        blob = link(payload)
        path = work/'image'
        path.chmod(0o700)
        if (len(blob)!=reader+len(payload) or len(blob)>=len(incumbent)
                or subprocess.check_output([path],cwd=work,env={})!=data):
            raise RuntimeError('CompactSwitch replay or size mismatch')
        report.update(switch='verified',selected='CompactSwitch',output_bytes=len(blob))
        return blob,report


def pick(prior, candidate):
    return 'minarc' if candidate < prior else 'prior'


def compare(prior, report, candidate, measured):
    """Combine already verified standalone candidates without another selector byte."""
    prices = [report[k] for k in ('literal_elf','deflate_elf','period_elf')
              if report[k] is not None]
    rows = measured['candidates']
    best = min(rows,key=lambda r:r['bytes'])
    if ('skipped_at_bytes' in best or min(prices)!=len(prior) or best['bytes']!=len(candidate)
            or best['name']!=measured['winner']
            or hashlib.sha256(candidate).hexdigest()!=best['sha256']):
        raise ValueError('inconsistent candidate ledger')
    selected = pick(len(prior),len(candidate))
    winner = candidate if selected=='minarc' else prior
    return winner,dict(baseline=report,minarc=measured,selected=selected,
                       winner=best['name'] if selected=='minarc' else report['selected'],
                       output_bytes=len(winner),output_sha256=hashlib.sha256(winner).hexdigest(),
                       saved_vs_prior=len(prior)-len(winner),
                       saved_vs_deflate=report['deflate_elf']-len(winner))


def certificate(report):
    """Check the real SFX menu and the joint measured minimum."""
    base = report['baseline']
    fresh = report['minarc']
    old = [base[k] for k in ('literal_elf','deflate_elf','period_elf') if base[k] is not None]
    costs = [row['bytes'] for row in fresh['candidates']]
    a,b = base['output_bytes'],fresh['output_bytes']
    return (fresh['claim']+'\nopen ShortestX86.Comparison\n'
            f'example : select {a} {b} = {report["output_bytes"]} := by decide\n'
            f'example : select {a} {b} ∈ ({old} : List Nat) ++ {costs} ∧ '
            f'∀ x ∈ ({old} : List Nat) ++ {costs}, select {a} {b} ≤ x := by\n'
            f'  apply joint (old := {old}) (fresh := {costs}) <;> decide\n')


def prove(report):
    source = ((ROOT.parents[1]/'proofs/SFX.lean').read_text()+'\n'
              +(ROOT/'Compare.lean').read_text().replace('import Std','')+'\n'
              +certificate(report))
    subprocess.run(['lean','-DwarningAsError=true','--stdin'],input=source.encode(),
                   stdout=subprocess.PIPE,check=True)


def race(data,lean=False):
    import sys
    import time
    sys.path.insert(0,str(ROOT.parents[1]))
    try:
        import minarc
        from optimization import sfx
    finally:
        sys.path.pop(0)
    start,cpu = time.monotonic(),sfx.cpu()
    prior,stats = choose(data)
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        write(work/'baseline',prior)
        if sfx.tool(work,'./baseline',data=b'')!=data:
            raise ValueError('baseline failed exact recovery')
        src = work/'input'
        src.write_bytes(data)
        dest = work/'minarc'
        measured = sfx.build(src,dest,work,minarc.outcomes,prune=True)
        blob,report = compare(prior,stats,dest.read_bytes(),measured)
        if lean:
            prove(report)
        report.update(lean_checked=lean,wall_s=round(time.monotonic()-start,6),
                      cpu_s=round(sfx.cpu()-cpu,6),
                      peak_process_KiB=max(u.ru_maxrss for u in sfx.usage()))
        return blob,report


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--certified',action='store_true',help='require Lean for every direct-address rewrite')
    p.add_argument('--rattle',type=Path,help='Rattle build directory for --certified dispatch audit')
    modes.add_argument('--x86',action='store_true',help='search and verify linked x86 reader variants')
    p.add_argument('--lift',type=Path,help='new directory for --x86 instruction records')
    modes.add_argument('--ocm1',action='store_true',help='skip CompactSwitch')
    modes.add_argument('--predictor-groups',action='store_true',help='compare fast ELF and grouped DEFLATE readers')
    modes.add_argument("--moving-rate",action="store_true",help="Compare adaptive and zero uncertainty windows")
    modes.add_argument("--quadratic-rate",action="store_true",help="Fit per-expert quadratic rates")
    modes.add_argument("--fractional-rate",action="store_true",help="Include reduced per-expert steps")
    modes.add_argument("--plastic-rate",action="store_true",help="Compare per-expert rates, pauses and restarts")
    modes.add_argument("--contribution",action="store_true",help="Physical expert removal study for book1")
    modes.add_argument("--sparse",action="store_true",help="Joint available and active expert search")
    modes.add_argument("--nonlinear",action="store_true",help="Probe widths from nonlinear threshold bounds")
    modes.add_argument("--regional",action="store_true",help="per-expert persistence and local learning rates")
    modes.add_argument("--converge",action="store_true",help="Continue trust search to a certified unit poll with distant probes")
    modes.add_argument("--synthesis",action="store_true",help="synthesize expert banks from lagged byte modes")
    modes.add_argument("--trust-region",action="store_true",help="Lean-guided quadratic search on differentiated experts")
    modes.add_argument("--phases",action="store_true",help="Lean-certified joint rate, steering and phase search")
    modes.add_argument("--diversity",action="store_true",help="Lean-certified 32x27 expert differentiation grid")
    modes.add_argument("--autonomous",action="store_true",help="adaptive neural search with fast fallback")
    modes.add_argument("--discover",action="store_true",help="Lean-guided neural architecture search")
    modes.add_argument('--dual',action='store_true',help='compare single and paired online neural readers with fast ELF')
    modes.add_argument('--fast',action='store_true',help='skip OCM1 and keep the previous fast menu')
    modes.add_argument('--minarc',action='store_true',help='also fit and replay MinArc SFX')
    p.add_argument('--lean',action='store_true',help='check measured prices with --minarc or --x86')
    modes.add_argument('--raw',action='store_true',help='wrap one existing raw DEFLATE stream')
    modes.add_argument('--neural-order',action='store_true',
                       help='partition, reorder and verify a framed corpus with Lean')
    p.add_argument('--next-file',type=Path,action='append',default=[],
                   help='append an input to --neural-order (repeatable)')
    p.add_argument('--probability-order',action='store_true',help='add two probability schedules to --neural-order')
    p.add_argument('--order-jobs',type=int,default=1)
    args=p.parse_args()
    if (args.next_file or args.order_jobs!=1 or args.probability_order) and not args.neural_order:
        p.error('--next-file, --probability-order and --order-jobs require --neural-order')
    if args.order_jobs<1 or len(args.next_file)>13:
        p.error('expected positive job count and at most 14 inputs')
    if args.lean and not (args.minarc or args.x86 or args.certified or args.neural_order):
        p.error('--lean needs --minarc, --x86, --neural-order or --certified')
    data=args.source.read_bytes()
    if args.lift and not args.x86:
        p.error('--lift requires --x86')
    if args.rattle and not args.certified:
        p.error('--rattle requires --certified')
    if args.certified:
        import certified
        blob,report=certified.optimize(data,args.rattle)
    elif args.x86:
        import machine
        blob,report=machine.optimize(data,args.lift)
        if args.lean:
            machine.prove(report)
    elif args.minarc:
        blob,report=race(data,args.lean)
    elif args.raw:
        blob=image(data)
        report=dict(selected='deflate',deflate_payload=len(data),output_bytes=len(blob))
    elif args.ocm1:
        blob,report=online(data)
    elif args.predictor_groups:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.predictor_groups import optimize
        blob,report=optimize(data)
    elif args.neural_order:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.neural_order import optimize
        blob,report=optimize([data]+[f.read_bytes() for f in args.next_file],args.order_jobs,args.probability_order)
    elif args.plastic_rate or args.fractional_rate or args.quadratic_rate or args.moving_rate:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.plastic_rate import search
        blob,report=search(data,fractional=args.fractional_rate,quadratic=args.quadratic_rate,moving=args.moving_rate)
    elif args.contribution:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.contribution import search
        blob,report=search(data)
    elif args.sparse:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.sparse import search
        blob,report=search(data)
    elif args.nonlinear:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.nonlinear import search
        blob,report=search(data)
    elif args.regional:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.regional import search
        blob,report=search(data)
    elif args.converge:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.converge import optimize
        blob,report=optimize(data)
    elif args.synthesis:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.synthesis import search
        blob,report=search(data)
    elif args.trust_region:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.trust import optimize
        blob,report=optimize(data)
    elif args.phases:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.phases import search
        blob,report=search(data)
    elif args.diversity:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.diversity import search
        blob,report=search(data)
    elif args.autonomous:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.autonomous import search
        blob,report=search(data)
    elif args.discover:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.discovery import search
        blob,report=search(data)
    elif args.dual:
        import sys
        sys.path.insert(0, str(ROOT.parents[1]))
        from research.shortest_x86.capacity.dual import search
        blob,report=search(data)
    elif args.fast:
        blob,report=choose(data)
    else:
        blob,report=automatic(data)
    write(args.output,blob)
    print(json.dumps(report))
