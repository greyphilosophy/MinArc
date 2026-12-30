"""Finite back end for the pinned PAsQDa priority calculation and counter table."""
from itertools import product
import re

from pasqda.schedule import scheduled

# Codes are shared with Five.lean. Zero leaves instruction selection to GCC.
MENU = list(product(range(3), range(2), range(3), range(2)))
FLAGS = [[], ['-fno-inline-functions-called-once']]
OPS = ['', 'shll $11,%0', 'imull $2048,%0,%0']
RAW = [None, bytes.fromhex('c1 e0 0b'), bytes.fromhex('69 c0 00 08 00 00')]


def columns(src):
    hit = re.search(r'packed\[\]=\{([0-9,]+)\}', src)
    data = bytes(map(int, hit[1].split(',')))
    if len(data) != 7*256:
        raise ValueError('counter table size')
    cols = [data[i::7] for i in range(7)]
    starts = [next(i for i,x in enumerate(cols[j]) if x) for j in (2,4,6)]
    if starts != [217,214,214]:
        raise ValueError('unexpected counter prefixes')
    return hit, cols, starts


def table(src, layout):
    hit, cols, starts = columns(src)
    if layout == 0:
        return src
    if layout not in (1,2):
        raise ValueError('layout')
    cuts = [min(starts)]*3 if layout == 1 else starts
    data = bytearray()
    for i in range(256):
        for j in range(7):
            if j not in (2,4,6) or i >= cuts[j//2-1]:
                data.append(cols[j][i])
    # Validate every logical cell, including implicit zero entries.
    stream = iter(data)
    for i in range(256):
        row = [next(stream), next(stream)]
        for cut in cuts:
            row.append(next(stream) if i >= cut else 0)
            if len(row) < 7:
                row.append(next(stream))
        if bytes(row) != bytes(c[i] for c in cols):
            raise ValueError('row mismatch')
    if next(stream, None) is not None:
        raise ValueError('trailing table bytes')
    src = src[:hit.start(1)] + ','.join(map(str,data)) + src[hit.end(1):]
    a = src.index('for(auto &r:Counter::t)')
    b = src.index('char*q=words;', a)
    if layout == 1:
        reads = '''int a=*p++, b=*p++, h=0;
            if(i<214){r.s00=r.s10=0; r.s01=*p++; r.s11=*p++;}
            else {r.s00=*p++; r.s01=*p++; r.s10=*p++; r.s11=*p++; h=*p++;}'''
    else:
        reads = '''int a=*p++, b=*p++;
            r.s00=i<217?0:*p++; r.s01=*p++;
            r.s10=i<214?0:*p++; r.s11=*p++;
            int h=i<214?0:*p++;'''
    return src[:a]+'''for(int i=0;i<256;i++){
        auto &r=Counter::t[i];
        '''+reads+'''
        r.n0=a+256*(h&3); r.n1=b+256*((h>>2)&3);
        r.p0=probs[(h>>4)&3]; r.p1=probs[h>>6];
    }
    '''+src[b:]


def lower(src, key, observe=False):
    op, expr, layout, _ = key
    src = table(scheduled(src), layout)
    old = 'int c=2048*(a+b)+st; if(a*b==0)'
    if src.count(old) != 1:
        raise ValueError('priority expression')
    calc = 'int c=2048*(a+b)+st;'
    if op:
        calc = 'int c=a+b; asm("'+OPS[op]+'" : "+a"(c) :: "cc"); c+=st;'
    src = src.replace(old, calc + (' if(!a||!b)' if expr else ' if(a*b==0)'))
    if observe:
        # Count only actual priority observations. No inferred reachability.
        src = src.replace('int priority(){', 'int priority(){ seen[st]=1;')
        src = src.replace('class Counter{', 'static U8 seen[256]; class Counter{')
    return src
