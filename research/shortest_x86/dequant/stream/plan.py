"""The same generated expert is included by the encoder and the native reader."""
from pathlib import Path
import struct
import subprocess as sp
from ..model import require
HERE = Path(__file__).resolve().parent
SRC = HERE/'src'
X = HERE.parents[1]
N = 18022496
BASE = '2bf7ab2536e1bb7208ddba74e08592caae5bd2bf03a2a2eabc62dc22791bfa1a'
SIGNALS = 'c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'
LEVELS = '38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a'
LAWS = [(12,8,2),(12,0,0),(15,0,0),(15,64,2),(15,64,1),(15,16,1)]
# Index 9 is an otherwise disjoint 512-row bank, shared across contexts.
OLD = '15872+(((hist>>8)&15)<<5)+(hist&31)'
MASKS = [f for f in range(1,256) if f.bit_count()==4 and f!=15]


def change(s,a,b):
    require(s.count(a)==1,'unmatched expression: '+a)
    return s.replace(a,b)

def expert(key):
    h = (SRC/'expert.h').read_text()
    ctx,rate,scale,bias = key[:4]
    # The new sparse index saves the instructions for packing four bits.
    # Reserve space through the maximum uncompressed address.
    if ctx.startswith('15872+(((hist>>8)&') and ctx!=OLD:
        h=h.replace('weights[16384]','weights[24064]')
    if len(key)==5:
        step={'half':'j==0?.5f:1.f','quarter':'j==0?.25f:1.f',
              'slow':'j<3?.5f:1.f','twice':'j==0?2.f:1.f','fast':'j<3?2.f:1.f'}[key[4]]
        h=change(h,'rows[j][k]+=e*features[k]',f'rows[j][k]+=e*({step})*features[k]')
    h = change(h,OLD,ctx)
    h = change(h,'(1.f/(1<<RATE))',f'({rate}.f/(16*(1<<RATE)))')
    # All scales are powers of two or small exact dyadic values.
    h = change(h,'        float z=0;',f'        features[INPUTS]*={scale}.f/4;\n        float z=0;')
    h = change(h,'features[14]=1;',f'features[14]={bias}.f;')
    h = change(h,'features[15]=guess?1.f:-1.f;',f'features[15]=guess?{bias}.f:-{bias}.f;')
    return h

def rule(law):
    bits,cap,shift=law
    require(law in LAWS, 'coder law')
    return f'''        U v=U(prob*{1<<bits});
        v=v>{(1<<bits)-1}?{(1<<bits)-1}:v;
        U mask=-(v>>{bits-1})&{(1<<bits)-1},low=v^mask;
        if(low<{cap})low+=low>>{shift};
        return low^mask;'''

def header(key,law):
    h=expert(key)
    return h[:h.index('        U v=U(prob*4096);')]+rule(law)+h[h.index('\n    }\n    void learn'):]

def encoders():
    # Parameterize the project's inclusive interval writer and independent
    # split-product reader. The runtime denominator is a power of two.
    a=(X/'pasqda/recode.cpp').read_text().split('#ifndef MINARC_CODER_ONLY')[0]
    b=(X/'pasqda/validate.cpp').read_text().split('#ifndef MINARC_CODER_ONLY')[0]
    a=change(a,'void add(U p, unsigned y)','void add(U p, unsigned y, unsigned bits)')
    a=change(a,'p>4095','p>=(1u<<bits)')
    a=change(a,'>>13','>>(bits+1)')
    b=change(b,'read(uint32_t p)','read(uint32_t p,unsigned bits)')
    b=b.replace('8192','(2u<<bits)').replace('p>=4096','p>=(1u<<bits)')
    return a+b

def keys():
    return [(OLD,16,4,1), (OLD,14,4,1), (OLD,18,4,1),
            (OLD,16,3,1), (OLD,16,5,1), (OLD,16,4,2),
            ('15872+((((hist>>8)^hist)&15)<<5)+(hist&31)',16,4,1),
            ('15872+((((hist>>8)^(hist>>16))&15)<<5)+(hist&31)',16,4,1)]

def proposals(out):
    from ..model import fwht, SQ, SEED
    from random import Random
    sp.run(['g++','-O3',SRC/'residual.cpp','-o',out/'residual'],check=True)
    with (out/'signals').open('rb') as f:
        table=sp.check_output([out/'residual'],stdin=f)
    coeff=list(zip(*(fwht(col) for col in struct.iter_unpack('<256q',table))))
    rng=Random(SEED)
    freq=MASKS.copy()
    rows=[]
    for i in range(3):
        sq=SQ([coeff[f] for f in freq])
        t=rng.randrange(sq.norm2) if i else None
        j=sq.sample(t) if i else max(range(len(freq)),key=lambda r:sum(x*x for x in sq.rows[r]))
        rows.append(dict(mask=freq.pop(j),ticket=t,norm2=sq.norm2,energy=sum(x*x for x in sq.rows[j])))
    return rows

def more(rows):
    require(len(rows)==3 and len({r['mask'] for r in rows})==3 and
            all(type(r['mask']) is int and r['mask'] in MASKS for r in rows),'history masks')
    masks=[(OLD.replace('&15','&'+str(r['mask'])),18,4,1) for r in rows]
    return masks+[(OLD,20,4,1),(OLD,22,4,1),(OLD,18,4,0),
                  (OLD,18,4,1,'half'),(OLD,20,4,1,'quarter'),
                  (OLD,22,4,1,'slow'),(OLD,24,4,1,'slow'),
                  (OLD,18,4,1,'twice'),(OLD,18,4,1,'fast')]
