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
        flags = {'literal':['-DLITERAL'],'period':['-DPERIOD'],'deflate':[]}[mode]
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
    modes.add_argument('--minarc',action='store_true',help='also fit and replay MinArc SFX')
    p.add_argument('--lean',action='store_true',help='check measured prices with --minarc')
    modes.add_argument('--raw',action='store_true',help='wrap one existing raw DEFLATE stream')
    args=p.parse_args()
    if args.lean and not args.minarc:
        p.error('--lean needs --minarc')
    data=args.source.read_bytes()
    if args.minarc:
        blob,report=race(data,args.lean)
    elif args.raw:
        blob=image(data)
        report=dict(selected='deflate',deflate_payload=len(data),output_bytes=len(blob))
    else:
        blob,report=choose(data)
    write(args.output,blob)
    print(json.dumps(report))
