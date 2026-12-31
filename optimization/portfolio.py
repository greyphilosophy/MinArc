"""Opt-in x86-64 executable selection for one outcome-model member."""
import hashlib
import json
import os
from pathlib import Path
import resource
import struct
import subprocess
import sys
import time

from . import sfx

ROOT = sfx.ROOT
NAMES = ('switch','failure','persistent','suffix','champion','recursive','derived')
RECORDS = tuple('records-'+name for name in NAMES[:5])
LAYOUTS = ([],['-fno-align-functions','-fno-align-jumps','-fno-align-labels',
               '-fno-align-loops','-fno-reorder-blocks'],['-flto'])

def residual_flag():
    """Specialize a two-layer MAB1 program to one native residual probe."""
    from .functions import fold_chain
    code = struct.pack('<BHBB', 1, 108, 1, 0) * 2
    tag, lag, slope, bias = struct.unpack('<BHBB', fold_chain(code))
    if (tag, slope, bias) != (1, 1, 0) or lag < 1:
        raise ValueError('unsupported residual')
    return f'-DMAB_RESIDUAL_LAG={lag}'


def sha(data):
    return hashlib.sha256(data).hexdigest()

def run(w,name,cmd,expected=None,stdin=None):
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    t=time.monotonic()
    with (stdin or Path(os.devnull)).open("rb") as src, (w/(name+'.log')).open('wb') as log:
        data=subprocess.check_output(cmd,cwd=w,stderr=log,stdin=src)
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    stats=dict(user=after.ru_utime-before.ru_utime,system=after.ru_stime-before.ru_stime,wall=time.monotonic()-t)
    if expected is not None and data!=expected:
        raise ValueError(name+' replay mismatch')
    print(name,stats,flush=True,file=sys.stderr)
    return stats

def recode(w,n):
    packet=(w/'switch').read_bytes()
    fitted,_=sfx.compact_switch(packet,n)
    build=run(w,'build-recode',['g++','-std=c++17','-O3',f'-DLENGTH={n}','-DCAUSAL=4',
              '-DMINARC_PORTFOLIO',residual_flag(),sfx.BASE/'recode.cpp','-o','recode'])
    (w/'fitted').write_bytes(fitted)
    fit=run(w,'recode-fit',[w/'recode'],stdin=w/'fitted')
    (w/'recode.json').write_text(json.dumps(dict(build=build,fit=fit),indent=2))

def images(w,raw,names=NAMES,plan=None):
    n=len(raw)
    fitted=(w/'fitted').read_bytes()
    head=fitted[:11+(n+32767)//32768]
    rows=[]
    if plan is not None:
        (w/'program').write_bytes(plan)
        (w/'tile').write_bytes(b'')
    for name in names:
        stage=NAMES.index(name)
        flags=['-DMINARC_SWITCH_ELF']
        if stage>=5:
            packet=(w/name).read_bytes()
            if packet[:4]!=(b'OCRA' if stage==5 else b'OCPD'):
                raise ValueError('wrong alphabet packet')
            payload,_=sfx.compact_switch(b'OCSW'+packet[4:],n)
            flags.append(f'-DCOMPACT_ALPHA={stage-4}')
        else:
            payload=fitted if stage==0 else head+(w/f'{stage-1}.stream').read_bytes()
            if stage:
                flags.append(f'-DCAUSAL={stage}')
            if stage>1:
                flags.extend(['-DMINARC_PORTFOLIO',residual_flag()])
        if plan is not None:
            name='records-'+name
            flags+=['-DLEVEL=3',f'-DRESULT_LENGTH={n}',f'-DPLAN_SIZE={len(plan)}','-ffp-contract=off']
        (w/'payload').write_bytes(payload)
        builds=[]
        for extra in LAYOUTS:
            t=sfx.cpu()
            sfx.tiny(w,n,flags+extra)
            blob=(w/'image').read_bytes()
            builds.append(dict(flags=extra,total=len(blob),sha256=sha(blob),cpu=sfx.cpu()-t))
            if len(builds)==1 or len(blob)<len(best):
                best=blob
        exe=w/(name+'.run')
        exe.write_bytes(best)
        exe.chmod(0o700)
        row=dict(name=name,program=len(plan or b""),payload=len(payload),guidance=len(head),stream=len(payload)-len(head),
                 reader=len(best)-len(payload),total=len(best),builds=builds,sha256=sha(best))
        rows.append(row)
    (w/'linked.json').write_text(json.dumps(rows,indent=2))
    return rows

def replay(w,raw,rows):
    for row in rows:
        name=row['name']
        path=w/(name+'.run')
        if sha(path.read_bytes())!=row['sha256']:
            raise ValueError('image changed')
        row['decode']=run(w,'replay-'+name,[path],raw)
        (w/'images.json').write_text(json.dumps(rows,indent=2))
    winner=min(rows,key=lambda r:r['total'])
    return winner


def certificate(rows):
    if tuple(r['name'] for r in rows) not in (NAMES,NAMES+RECORDS):
        raise ValueError('incomplete portfolio')
    prices=[]
    checks=[]
    for r in rows:
        if 'decode' not in r or [b['flags'] for b in r['builds']]!=list(LAYOUTS):
            raise ValueError('missing replay or layout')
        best=min(r['builds'],key=lambda b:b['total'])
        if (r['sha256'],r['total'])!=(best['sha256'],best['total']):
            raise ValueError('unverified layout')
        for b in r['builds']:
            if b['total'] < r['payload']+r.get('program',0):
                raise ValueError('invalid size')
            prices.append((r['guidance'],r['stream'],b['total']-r['payload']))
            checks.append(f"example : {r['guidance']} + {r['stream']} + {b['total']-r['payload']} = {b['total']} := by decide")
        checks.append(f"example : {r['reader']} + {r['payload']} = {r['total']} := by decide")
    def entry(p):
        return '⟨'+','.join(map(str,p))+'⟩'
    chosen=min(prices,key=sum)
    if min(r['total'] for r in rows)!=sum(chosen):
        raise ValueError('price mismatch')
    return '\n'.join(['open MinArc.Portfolio',*checks,
        'def measured : List Price := ['+','.join(map(entry,prices))+']',
        'def selected : Price := '+entry(chosen),
        'example : total selected = '+str(sum(chosen))+' := by decide',
        'example : ∀ r ∈ measured, total selected ≤ total r := by',
        '  exact (complete measured selected (by decide) (by decide)).2',''])

def check_lean(rows):
    proof=(ROOT/'proofs/Portfolio.lean').read_text()+'\n'+certificate(rows)
    sfx.tool(ROOT,'lean','-DwarningAsError=true','--stdin',data=proof.encode())

def records(w,raw,regions,outcomes):
    from . import structured
    d=w/'records'
    d.mkdir()
    structured.prepare(d)
    body,plan,tile=structured.arrange(structured.split(raw,regions),3,d)
    if tile is not None or len(body)!=len(raw):
        raise ValueError('length-changing plan')
    (d/'switch').write_bytes(outcomes(body,d,True)[-1])
    recode(d,len(raw))
    rows=images(d,raw,NAMES[:5],plan)
    for row in rows:
        name=row['name']+'.run'
        (d/name).replace(w/name)
    return rows

def build(src,target,w,outcomes,verify=False,lean=False,regions=None):
    if not 0 < src.stat().st_size <= 1<<26:
        raise ValueError('portfolio requires 1 through 67108864 bytes')
    if not verify and os.path.lexists(target):
        raise ValueError('destination exists')
    initial=sfx.cpu()
    raw=src.read_bytes()
    packets=outcomes(raw,w,True,True,True)
    for name,packet in zip(('switch','recursive','derived'),packets[2:],strict=True):
        (w/name).write_bytes(packet)
    recode(w,len(raw))
    rows=images(w,raw)
    if regions is not None:
        rows.extend(records(w,raw,regions,outcomes))
    winner=replay(w,raw,rows)
    if lean:
        check_lean(rows)
    best=w/(winner['name']+'.run')
    if verify:
        if best.read_bytes()!=target.read_bytes():
            raise ValueError('executable differs from rebuilt minimum')
    else:
        os.link(best,target)
    return dict(profile='portfolio-v1',winner=winner['name'],input_sha256=sha(raw),
                output_bytes=winner['total'],output_sha256=winner['sha256'],
                candidates=rows,lean_checked=lean,cpu_s=sfx.cpu()-initial)
