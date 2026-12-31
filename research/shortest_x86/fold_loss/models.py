"""Fold calibration into the cross4096 post-mixer. No transmitted parameters."""
from ..final_loss.models import generate as base, once

# Exact signed integer correction, direct residual sharing, then a cheap
# approximation through the existing log-odds intercept and error history.
PLANS=('control','exact16','exact256','final','quantized','half',
       'bin','bin-final','intercept','slow','fast','quant-head')


def generate(name):
    if name not in PLANS:
        raise ValueError(name)
    src,trie=base('cross')

    def edit(old,new):
        nonlocal src
        src=once(src,old,new)

    if name.startswith('exact'):
        bits,shift=(4,15) if name=='exact16' else (8,12)
        # Store just one 32-bit accumulator per active bin in the expert.
        # The cap plus one update fits signed int. Use a wide product.
        edit('U fails=0,',f'int acc[{1<<bits}],*cell,last; U fails=0,')
        edit('return v>32767?32767:v;',f'''v=v>32767?32767:v;
        if(file>=10){{cell=nullptr;return v;}}
        cell=acc+(v>>{15-bits});
        long long w=*cell/{1<<shift};
        return last=int(v)+int(w*v*(32767-v)/(1LL<<30));''')
        cap=32768<<shift
        edit('void learn(U y){',f'''void learn(U y){{
        if(cell){{
            int value=*cell+int(y*32768)-last;
            *cell=value>{cap}?{cap}:value< -{cap}? -{cap}:value;
        }}''')
        return src,trie

    if name in ('bin','bin-final'):
        edit('active=correction[fails&7]', 'active=correction[U(prob*8)&7]')
    if name=='half':
        edit('(float(y)-prob)', '(float(y)-.5f*(prob+finalP))')
    if name in ('quantized','quant-head'):
        edit('return v>32767?32767:v;', '''v=v>32767?32767:v;
        finalP=v*(1.f/32768);
        return v;''')
    if name in ('final','bin-final','quantized','slow','fast','intercept'):
        # Both learning loops now depend only on the final error. Explicitly
        # drop the redundant first sigmoid, retaining it for bin selection.
        edit('(float(y)-prob)', '(float(y)-finalP)')
        if name!='bin-final':
            i=src.index('        gain.i=',src.index('Bits gain;'))
            j=src.index('        active=correction',i)
            src=src[:i]+'        float x;\n'+src[j:]
    if name in ('slow','fast'):
        edit('0.00390625f*hidden[i]',('0.001953125f' if name=='slow' else '0.0078125f')+'*hidden[i]')
    if name=='intercept':
        edit('active=correction[fails&7]', 'hidden[0]=1.f;active=correction[fails&7]')
    return src,trie
