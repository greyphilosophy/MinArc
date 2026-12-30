"""Costed saturation of register and address expressions in the trusted prefix reader."""
from itertools import product,permutations
from pathlib import Path
import json, re, subprocess
from frontier import HERE, r
from reachability import launch, save, INNER

REF='0e5b05128ed0649d27c4ad12cda7f7fc043451cc37a58b1022291899e3d932d7'
HEADER=232
TAIL=571888
DIGITS=105
CONSTANTS=50
OFFSET=HEADER+TAIL+DIGITS+CONSTANTS
REG=[('rbx','ebx','bl'),('rbp','ebp','bpl')]+[(f'r{i}',f'r{i}d',f'r{i}b') for i in range(8,16)]
N=len(REG)
TOKEN=re.compile(r'\b(?:'+ '|'.join(s for reg in REG for s in reg)+r')\b')


def layouts():
    # Each pair chooses the two legacy destinations. Remaining virtual
    # registers retain their physical number where possible.
    for i,j in permutations(range(N),2):
        dest=list(range(N))
        for src,to in [(i,0),(j,1)]:
            k=dest.index(to)
            dest[k],dest[src]=dest[src],dest[k]
        # r15 is live across syscall, which destroys r11.
        if dest[9]!=5:
            yield dest


def rename(src,dest):
    if sorted(dest)!=list(range(N)) or dest[9]==5:raise ValueError('unsafe assignment')
    table={u:v for i,j in enumerate(dest) for u,v in zip(REG[i],REG[j])}
    left=src.index('rep stosd')
    right=src.index('jumpStart:') if 'jumpStart:' in src else src.index('jne .fail')
    body=TOKEN.sub(lambda m:table[m[0]],src[left:right])
    return src[:left]+body+src[right:].replace('mov esi,r15d','mov esi,'+table['r15d'])


def assembly(w,src):
    (w/'emit.S').write_text(src)
    r.s.backend().tool(w,'gcc','-static','-nostdlib','-no-pie','-Wl,--build-id=none',
        '-Wl,-T,loader.ld','-DLENGTH=29544','-DPACKED=12940','-DFILTER_SIZE=24744',
        'emit.S','-o','emit')
    syms={fields[2]:int(fields[0],16) for line in subprocess.check_output(['nm','emit'],cwd=w,text=True).splitlines()
          if len(fields:=line.split())==3}
    r.s.backend().strip_sections(w/'emit')
    blob=(w/'emit').read_bytes()
    if syms['name']-syms['start']!=len(blob)-OFFSET or syms['start']!=0x400000+HEADER:
        raise ValueError('layout')
    return blob,syms


def facts(s):
    # Affine facts at the proven mask-loop exit and after the table fill.
    # Each triple is (site, physical register, value). No wrap past 32 bits.
    if not (s['digits_end']==s['packet'] and s['outbuf']==s['masks']+32*8
            and s['cells']==s['weights']+6400*32*4 and s['outbuf']<2**32):
        raise ValueError('data layout')
    return {'rdi':s['masks']+32*8,'rsi':s['digits_end']-121}


def choices(src,s):
    # Propagate known register expressions through straight-line loads,
    # kill them at boundaries, and intern equal values. The filter and
    # arithmetic loops balance the stack and preserve pushed values.
    env=facts(s)
    sites=[]
    available={env['rdi']:('loop 1b','rdi')}
    for m in re.finditer(r'mov (\w+),offset (\w+)(?:\+(\d+))?',src):
        if m.start()<src.index('rep stosd'):continue
        reg,name,delta=m.groups()
        target=s[name]+int(delta or 0)
        full={'edi':'rdi','esi':'rsi','r15d':'r15'}[reg]
        terms=[('load',m[0],None)]
        if target in available:
            origin,saved=available[target]
            terms.append(('stack','pop '+full,(origin,'push '+saved)))
        if m.start()<src.index('.byte_loop:'):
            for base,val in env.items():
                # Only RSI survives rep stosd. Relative offsets must be
                # invariant under text relocation.
                d=target-val
                if base=='rsi' and name=='packet' and -128<=d<128:
                    terms.append(('affine',f'lea {reg},[{base}{d:+d}]',None))
        if len(terms)>1:
            sites.append((m.start(),m.end(),m[0],terms))
        available[target]=(m.start(),full)
    # An equality class at a call boundary. A SUB/JNZ retry loop
    # returning on zero leaves the destination zero on the success edge.
    # Require the exact continuation with no intervening live definition.
    exit_op=re.search(r'\bsub (r\w+),\w+\s+jnz (\.\w+)\s+ret\s+name:',src)
    if exit_op:
        reg,callee=exit_op.groups()
        end=src.rindex('call '+callee)
        post=src[end:].split('#else',1)[1]
        zero=re.match(r'\s*xor (r\d+)d,\1d\s+(push \1)\s',post)
        if zero and reg!=zero[1]:
            pos=src.index(zero[2],end)
            sites.append((pos,pos+len(zero[2]),zero[2],
                          [('push',zero[2],None),('known_zero','push '+reg,None)]))
    return sites


def realize(src,sites,key):
    # A consumer can itself supply the next equivalent expression.
    edits={}
    for (i,j,old,terms),k in zip(sites,key,strict=True):
        kind,replacement,save_at=terms[k]
        edits.setdefault(i,[j,old,[]])[1]=replacement
        if save_at:
            origin,push=save_at
            if isinstance(origin,str):
                pos=src.index(origin)
                edits.setdefault(pos,[pos+len(origin),origin,[]])[2].append(push)
            else:
                edits[origin][2].append(push)
    for i,(j,new,tail) in sorted(edits.items(),reverse=True):
        src=src[:i]+'\n    '.join([new]+tail)+src[j:]
    return src


def text_only(src):
    # Replace nonlocal targets with local labels, preserving jump relaxation.
    body=src[src.index('start:\n')+7:src.index('name: .asciz')]
    body=re.sub(r'#ifdef CHECK.*?#else','',body,flags=re.S).replace('#endif','').replace('#ifdef FILTER_SIZE','')
    for i,label in enumerate(['.byte_loop','.bit_loop','.feature','.next','.filter','.advance','.fail','.send'],10):
        before,after=body.split(label+':')
        body=before.replace(label,str(i)+'f')+str(i)+':'+after.replace(label,str(i)+'b')
    return body


def batch(w,programs):
    asm='.intel_syntax noprefix\n.text\n'
    asm+=''.join(f'probe{i}:\n{text_only(src)}\n' for i,src in enumerate(programs))
    asm+=f'probe{len(programs)}:\n'
    subprocess.run(['as','--64','--defsym','LENGTH=29544','--defsym','PACKED=12940',
        '--defsym','FILTER_SIZE=24744','-o','probe.o','-'],input=asm.encode(),cwd=w,check=True)
    sym={int(name[5:]):int(addr,16) for line in subprocess.check_output(['nm','probe.o'],cwd=w,text=True).splitlines()
         if len(v:=line.split())==3 for addr,t,name in [v] if name.startswith('probe')}
    return [sym[i+1]-sym[i]+OFFSET for i in range(len(programs))]


def setup(w,raw):
    if r.digest(raw)!=REF:raise ValueError('expected pinned synthesis ELF')
    w.mkdir(exist_ok=True,parents=True)
    (w/'digits').write_bytes(raw[-TAIL-DIGITS:-TAIL])
    (w/'payload').write_bytes(raw[-TAIL:])
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);',''))
    src=(HERE/'unified.S').read_text()
    control,s=assembly(w,src)
    if control!=raw:raise ValueError('control mismatch')
    return src,s
