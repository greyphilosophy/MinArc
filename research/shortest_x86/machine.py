"""Finite x86-64 reader search. Only link trusted in-tree sources."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile

from encoding import lift
import standalone as s

PROFILES=((),('-Oz',),('-Oz','-fno-inline-small-functions'),
          ('-Oz','-fno-tree-vectorize','-fno-inline-small-functions'),
          ('-Oz','-fno-reorder-blocks','-fno-inline-small-functions'),
          ('-Oz','-fno-inline-functions','-fno-inline-small-functions'),
          ('-Oz','-fno-guess-branch-probability','-fno-inline-small-functions'),
          ('-Oz','-fno-asynchronous-unwind-tables','-fno-reorder-functions'),
          ('-Oz','-fno-tree-ter','-fno-inline-small-functions'),
          ('-Oz','-fno-tree-dominator-opts','-fno-inline-small-functions'),
          ('-Oz','-fno-tree-pre','-fno-inline-small-functions'),
          ('-Oz','-fno-tree-fre','-fno-inline-small-functions'),
          ('-Oz','-fno-schedule-insns2','-fno-inline-small-functions'))
ALIASES=dict(eax='al',ebx='bl',ecx='cl',edx='dl',esi='sil',edi='dil',ebp='bpl',
             **{f'r{i}d':f'r{i}b' for i in range(8,16)})


def shrink(source):
    """Replace AND by zero extension only inside a straight-line flag kill."""
    lines=source.splitlines(keepends=True)
    count=0
    for i,line in enumerate(lines):
        m=re.fullmatch(r'\s*andl\s+\$255, %(\w+)\s*',line)
        if not m or m[1] not in ALIASES:
            continue
        for next_line in lines[i+1:i+13]:
            op=next_line.strip().split()
            if not op or not next_line.startswith('\t'):
                break
            if re.fullmatch(r'(cmp|test|add|sub|and|or|xor)[bwlq]',op[0]):
                lines[i]=f'\tmovzbl\t%{ALIASES[m[1]]}, %{m[1]}\n'
                count+=1
                break
            if not re.fullmatch(r'(mov[bwlq]|movz[bw][lq]|lea[lq]|inc[lq]|dec[lq]|pushq|popq)',op[0]):
                break
    return ''.join(lines),count


def link(work,source,mode,packet,ordered,symbols=None):
    backend=s.backend()
    script=(backend.BASE/'image.ld').read_text().replace('*(.text*)',
        '__code_start = .; *(.text*) __code_end = .;')
    if ordered:
        script=script.replace('*(.text*)','*(SORT_BY_ALIGNMENT(.text*))')
    (work/'image.ld').write_text(script)
    (work/'payload').write_bytes(packet)
    (work/'reader.s').write_text(source)
    libs=['-lgcc'] if mode=='switch' else []
    backend.tool(work,'gcc','-static','-nostdlib','-no-pie',
        '-Wl,--build-id=none,--no-relax,-T,image.ld','reader.s',backend.BASE/'packet.S',
        *libs,'-o','image')
    sym={fields[2]:int(fields[0],16) for line in backend.tool(work,'nm','image').splitlines()
         if len(fields:=line.split())==3}
    if symbols is not None:
        symbols.update(sym)
    backend.strip_sections(work/'image')
    blob=(work/'image').read_bytes()
    start,end=sym[b'__code_start'],sym[b'__code_end']
    if not (blob.endswith(packet) and s.BASE<=start<end<=s.BASE+len(blob)-len(packet)):
        raise ValueError('unrecognized ELF layout')
    return blob,start,end


def search(work,mode,n,packet,dump=None,reference=None):
    backend=s.backend()
    flags=['-DONLINE'] if mode=='online' else [
        '-DMINARC_SWITCH_ELF','-Oz','-fno-inline-small-functions','-fno-exceptions','-fno-rtti']
    ledger=[]
    best=None
    for i,profile in enumerate(dict.fromkeys(tuple(flags)+p for p in PROFILES)):
        backend.tool(work,'gcc','-Os','-nostdlib','-static','-no-pie','-fno-pie',
            '-fno-stack-protector','-ffreestanding','-fno-asynchronous-unwind-tables',
            f'-DLENGTH={n}',*profile,'-S',backend.BASE/(mode+'.cpp'),'-o','original.s')
        src=(work/'original.s').read_text()
        changed,count=shrink(src)
        for source,edits in [(src,0)]+([(changed,count)] if count else []):
            for ordered in (False,True):
                blob,start,end=link(work,source,mode,packet,ordered)
                records=lift(blob[start-s.BASE:end-s.BASE],start)
                opaque=sum(r['text'] is None for r in records)
                if not ledger and reference is not None and blob!=reference:
                    raise ValueError('baseline differs from linked executable')
                if not ledger and dump:
                    (dump/(mode+'-original.json')).write_text(json.dumps(records))
                row=dict(profile=i,ordered=ordered,flags=profile,edits=edits,instructions=len(records),opaque=opaque,
                         code=end-start,other=len(blob)-len(packet)-(end-start),payload=len(packet),
                         total=len(blob),sha256=hashlib.sha256(blob).hexdigest())
                ledger.append(row)
                if not opaque and (best is None or len(blob)<len(best[0])):
                    best=blob,records,len(ledger)-1
    if best is None:
        raise ValueError('no fully decoded reader')
    blob,records,index=best
    if dump:
        (dump/(mode+'-selected.json')).write_text(json.dumps(records))
    return blob,dict(winner=index,prices=ledger)


def verified(work,blob,data):
    path=work/'verify'
    s.write(path,blob)
    if subprocess.check_output([path],cwd=work,env={})!=data:
        raise ValueError('x86 replay mismatch')


def optimize(data,dump=None,certify=False,rattle=None):
    """Use the complete previous menu plus the linked x86 reader variants."""
    from bench_deflate import clock,elapsed,digest
    start=clock()
    best,report=s.choose(data)
    report.update(sha256=digest(data),models={})
    n=len(data)
    if dump:
        dump.mkdir(exist_ok=False)
    if 0<n<=1<<26:
        for mode in ('online','switch'):
            with tempfile.TemporaryDirectory() as d:
                work=Path(d)
                t=clock()
                fit=s.bounded if mode=='online' else None
                # No fixed reader price is assumed for a new layout.
                cap=len(best)-1
                if fit:
                    packet,_,floor=fit(data,cap,work)
                else:
                    packet,_,floor=s.switch_fit(work,data,cap)
                timing=elapsed(t)
                if packet is None or len(packet)>cap:
                    report['models'][mode]=dict(floor=floor,fit=timing)
                    continue
                t=clock()
                if certify:
                    import certified
                    blob,row=certified.search(work,mode,n,packet)
                    row.update(fit=timing,search=elapsed(t))
                    certified.validate(blob,row,rattle)
                else:
                    blob,row=search(work,mode,n,packet,dump)
                    row.update(fit=timing,search=elapsed(t))
                t=clock()
                verified(work,blob,data)
                row['replay']=elapsed(t)
                report['models'][mode]=row
                if len(blob)<len(best):
                    best=blob
                    report['selected']='OCM1' if mode=='online' else 'CompactSwitch'
    with tempfile.TemporaryDirectory() as d:
        verified(Path(d),best,data)
    report.update(output_bytes=len(best),output_sha256=digest(best),total=elapsed(start))
    return best,report


def prove(report):
    """Check every charged component, finite minimum and skipped lower bounds."""
    checks=[(s.ROOT/'Machine.lean').read_text(),'set_option maxRecDepth 8192']
    costs=[report[k] for k in ('literal_elf','period_elf','deflate_elf') if report[k] is not None]
    result=report['output_bytes']
    for model in report['models'].values():
        if 'floor' in model:
            checks.append(f"example : {result} ≤ {model['floor']} := by decide")
            continue
        prices=model['prices']
        eligible=[]
        for row in prices:
            checks.append(f"example : {row['code']} + {row['other']} + {row['payload']} = {row['total']} := by decide")
            if not row['opaque']:
                eligible.append(row['total'])
        chosen=prices[model['winner']]
        if chosen['opaque']:
            raise ValueError('unknown form in selected code')
        checks.append(f"example : ({eligible} : List Nat).min? = some {chosen['total']} := by decide")
        costs.extend(eligible)
    checks.append(f"example : ({costs} : List Nat).min? = some {result} := by decide")
    subprocess.run(['lean','-DwarningAsError=true','--stdin'],
                   input='\n'.join(checks),text=True,check=True)


if __name__=='__main__':
    import sys
    prove(json.loads(Path(sys.argv[1]).read_text()))
