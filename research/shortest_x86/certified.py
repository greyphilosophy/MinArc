"""Find and certify shorter x86-64 accumulator loads and stores."""
from pathlib import Path
import re
import subprocess
import tempfile

from bench_deflate import clock,elapsed,digest
from encoding import lift
import machine
import standalone as s

ABS=re.compile(r'\tmovabs([lq])\s+([^,]+), ([^,\n]+)')
SYMBOL=re.compile(r'[_a-zA-Z]\w*(?:[+]\d+)?')


def proposals(src):
    """Only direct named memory references, never constants or indexed operands."""
    old=[]
    new=[]
    count=0
    for line in src.splitlines(keepends=True):
        hit=ABS.fullmatch(line.rstrip('\n'))
        if hit:
            width,a,b=hit.groups()
            acc='%eax' if width=='l' else '%rax'
            if (a==acc and SYMBOL.fullmatch(b)) or (b==acc and SYMBOL.fullmatch(a)):
                name=f'minarc_site_{count}:\n'
                old.append(name+line)
                args=', '.join(x if x==acc else x+'(%rip)' for x in (a,b))
                new.append(name+f'\tmov{width}\t{args}\n')
                count+=1
                continue
        old.append(line)
        new.append(line)
    return ''.join(old),''.join(new),count


def site(blob,syms,i):
    ip=syms[f'minarc_site_{i}'.encode()]
    offset=ip-s.BASE
    from iced_x86 import Decoder
    ins=Decoder(64,blob[offset:offset+15],ip=ip).decode()
    if ins.is_invalid:
        raise ValueError('bad rewrite boundary')
    return dict(ip=ip,raw=list(blob[offset:offset+ins.len]))


def check(proofs):
    text=(s.ROOT/'Direct.lean').read_text()+'\nopen Direct\n'
    seen=set()
    for pair in proofs:
        a,b=pair
        if not all(type(x['ip']) is int and 0<=x['ip']<2**64
                   and all(type(v) is int and 0<=v<256 for v in x['raw'])
                   for x in pair):
            raise ValueError('malformed proof data')
        expr=f"certified {a['raw']} {b['raw']} {b['ip']}"
        if expr not in seen:
            text+=f'example : {expr} = true := by decide\n'
            seen.add(expr)
    subprocess.run(['lean','-DwarningAsError=true','--stdin'],input=text,text=True,check=True)
    return len(seen)


def search(work,mode,n,packet):
    backend=s.backend()
    flags=['-DONLINE'] if mode=='online' else [
        '-DMINARC_SWITCH_ELF','-Oz','-fno-inline-small-functions','-fno-exceptions','-fno-rtti']
    rows=[]
    best=None
    for i,profile in enumerate(machine.PROFILES):
        backend.tool(work,'gcc','-Os','-nostdlib','-static','-no-pie','-fno-pie',
            '-fno-stack-protector','-ffreestanding','-fno-asynchronous-unwind-tables',
            f'-DLENGTH={n}',*flags,*profile,'-S',backend.BASE/(mode+'.cpp'),'-o','original.s')
        src=(work/'original.s').read_text()
        old,new,count=proposals(src)
        for ordered in (False,True):
            for changed,source in enumerate([old,new] if count else [old]):
                symbols={}
                blob,lo,hi=machine.link(work,source,mode,packet,ordered,symbols)
                records=lift(blob[lo-s.BASE:hi-s.BASE],lo)
                starts={r['address'] for r in records}
                sites=[site(blob,symbols,j) for j in range(count)]
                if any(x['ip'] not in starts for x in sites) or any(r['text'] is None for r in records):
                    raise ValueError('uncertain instruction boundaries')
                if not changed:
                    original=sites
                row=dict(opaque=0,profile=i,ordered=ordered,edits=count if changed else 0,
                         offset=lo-s.BASE,code=hi-lo,other=len(blob)-len(packet)-(hi-lo),payload=len(packet),
                         total=len(blob),sha256=digest(blob),instructions=len(records),
                         proofs=list(zip(original,sites)) if changed else [])
                rows.append(row)
                if best is None or len(blob)<len(best[0]):
                    best=blob,len(rows)-1
    return best[0],dict(prices=rows,winner=best[1])


def audit(blob,row,lean,library):
    """Ask Rattle for strict semantic dispatch on each code record."""
    import os
    from iced_x86 import Decoder

    start=row['offset']
    code=blob[start:start+row['code']]
    if digest(blob)!=row['sha256'] or len(code)!=row['code']:
        raise ValueError('wrong image for audit')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'instructions'
        lines=[]
        for ins in Decoder(64,code):
            if ins.is_invalid:
                raise ValueError('invalid candidate')
            lines.append(' '.join(map(str,code[ins.ip:ins.ip+ins.len])))
        path.write_text('\n'.join(lines)+'\n')
        env=dict(os.environ,LEAN_PATH=str(library))
        result=subprocess.run([lean,'-DwarningAsError=true','--run',s.ROOT/'rattle/Bridge.lean',path],
                              env=env,text=True,stdout=subprocess.PIPE,check=True)
        n,unknown=map(int,result.stdout.split())
        if n!=row['instructions'] or unknown:
            raise ValueError(f'Rattle unresolved {unknown} out of {n}')
        return n


def validate(blob,row,rattle=None):
    import os
    t=clock()
    chosen=row['prices'][row['winner']]
    if digest(blob)!=chosen['sha256']:
        raise ValueError('wrong finalist')
    for candidate in row['prices']:
        if len(candidate['proofs'])!=candidate['edits']:
            raise ValueError('missing proof')
    for _,site_record in chosen['proofs']:
        start=site_record['ip']-s.BASE
        if start<chosen['offset'] or start+len(site_record['raw'])>chosen['offset']+chosen['code']:
            raise ValueError('site outside code')
        if list(blob[start:start+len(site_record['raw'])])!=site_record['raw']:
            raise ValueError('site bytes differ')
    row['checked']=check(pair for candidate in row['prices'] for pair in candidate['proofs'])
    row['proof_time']=elapsed(t)
    if rattle:
        t=clock()
        n=audit(blob,chosen,os.environ.get('RATTLE_LEAN','lean'),rattle)
        row['audit']=dict(count=n,time=elapsed(t))


def optimize(data,rattle=None):
    t=clock()
    blob,report=machine.optimize(data,certify=True,rattle=rattle)
    q=clock()
    machine.prove(report)
    report['minimum_check']=elapsed(q)
    report['total']=elapsed(t)
    return blob,report


if __name__=='__main__':
    import argparse
    import json
    from bench_deflate import cases
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--rattle',type=Path)
    args=parser.parse_args()
    data=dict(cases(args.folder))['calgary-solid']
    _,report=optimize(data,args.rattle)
    print(json.dumps(report))
