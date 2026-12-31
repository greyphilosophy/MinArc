"""Reassemble the entire previous loader search for each new packet geometry."""
from collections import Counter
import json
import subprocess
from frontier import HERE,r
import equivalence as eq
import unified
from reachability import save


def reference():
    a=json.loads((HERE/'round17.json').read_text())
    top=unified.front_check(a)
    widths=[n-eq.OFFSET for group in a['frontier']['regions'] for n in group['prices']]
    return a,top,widths


def widths_for(w,body,info):
    text=body.replace('mov edx,558948',f"mov edx,{info['tail']}")
    # The same GAS branch relaxation as in equivalence.batch. Non-local
    # symbols carry 32-bit relocations. No guessed branch or constant widths.
    command=['as','--64']
    for name in ['length','packed','filter_size']:
        command.extend(['--defsym',f"{name.upper()}={info[name]}"])
    subprocess.run(command+['-o','width.o','-'],cwd=w,input=text.encode(),check=True)
    raw=subprocess.check_output(['nm','width.o'],cwd=w,text=True)
    pos={int(parts[2][5:]):int(parts[0],16) for line in raw.splitlines()
         if len(parts:=line.split())==3 and parts[2].startswith('probe')}
    return [pos[j+1]-pos[j] for j in range(len(pos)-1)]


def measure(root,rows):
    t=r.clock()
    a,top,prior=reference()
    layouts=list(eq.layouts())
    asm=(HERE/'unified.S').read_text()
    if asm.count('mov edx,558948')!=1:raise ValueError('length operand')
    sites=eq.choices(asm,dict(outbuf=256,masks=0,cells=819200,weights=0,digits_end=2048,packet=2048))
    collected=[[] for _ in rows]
    for group in a['frontier']['regions']:
        src=eq.realize(asm,sites,group['key'])
        body='.intel_syntax noprefix\n.text\n'+''.join(
            f'probe{i}:\n{eq.text_only(eq.rename(src,dest))}\n' for i,dest in enumerate(layouts))
        body+=f'probe{len(layouts)}:\n'
        for row,observed in zip(rows,collected,strict=True):
            observed.extend(widths_for(root,body,row['z3']['profile']))
    index=top['region']*len(layouts)+top['layout']
    if any(observed!=prior for observed in collected):raise ValueError('loader widths vary')
    if any(row['loader']!=prior[index]+387 for row in rows):raise ValueError('wrong loader')
    out=dict(assembler=subprocess.check_output(['as','--version'],text=True).splitlines()[0],
        packets=[row['name'] for row in rows],layouts=len(layouts),regions=len(a['frontier']['regions']),
        width_sha256=r.digest(json.dumps(prior).encode()),histogram=dict(sorted(Counter(prior).items())),
        reassembled=sum(map(len,collected)),retained=len(prior),index=index,timing=r.elapsed(t))
    save(root/'widths.json',out)
    return out
