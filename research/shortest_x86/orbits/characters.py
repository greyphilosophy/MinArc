"""Finite signed Dirichlet filters and a specialized depth-three router."""
from . import search
from .model import HOOK, once

CONTROL = 'a2d3'
FILTERS = {'chi4': (4, 7, 105), 'chi3': (3, 5, 20)}
STRIDES = {f'lag{k}': k for k in (2,4,8,16)}
SIMPLE = {'single':'0', 'pair':'hist&3', 'triple':'hist&7', 'error':'fails&1'}
RATES = {f'rate{k}': k for k in (1,2,3,4,5)}
BANK = {f'bank{k}': k for k in (1,2,3,5,6,7)}
NEW = ('direct', 'chi4', 'chi3', 'cross4', 'recent', 'xor3', 'xor4', *STRIDES, *SIMPLE, *RATES, *BANK)


def taps(name):
    modulus, last, scale = FILTERS[name]
    return [(n, (1 if n % modulus == 1 else -1) * (scale // n))
            for n in range(1, last+1) if n % modulus in (1, modulus-1)]


DIRECT = """
        int xq=int(hist&31)-16, yq=int((hist>>5)&31)-16;
        int u=(xq*xq-yq*yq)/8+xq, v=xq*yq/4+yq;
        unsigned near=u*u+v*v<=1024;
"""


def snippet(name):
    if name not in NEW:
        raise ValueError(name)
    code = DIRECT if name in ('direct', 'cross4') else ''
    if name in RATES:
        return ''
    if name in BANK:
        index = '0'
    elif name in SIMPLE:
        index = SIMPLE[name]
    elif name == 'recent':
        index = 'hist&1'
    elif name == 'xor3' or name in STRIDES:
        index = f'(hist^(hist>>{STRIDES.get(name, 1)}))&1'
    elif name == 'xor4':
        # Reverse the lag-three sign only when the two remaining
        # weighted terms oppose it and add to 36 instead of 6.
        code += 'unsigned d=(hist>>2)^(hist>>4);'
        index = '(hist^(hist>>2)^(~d&(d>>2)))&1'
    elif name == 'direct':
        index = 'near'
    else:
        key = 'chi4' if name == 'cross4' else name
        terms = [f'({w})*(2*int((hist>>{n-1})&1)-1)' for n,w in taps(key)]
        code += 'int score=' + '+'.join(terms) + ';\n'
        code += f'unsigned strong=__builtin_abs(score)>{FILTERS[key][2]};\n'
        index = '2*near+strong' if name == 'cross4' else 'strong'
    return '{' + code + 'active=correction[' + index + '];}'


def render(name):
    if name == CONTROL:
        return search.render(name)
    src, trie = search.render(search.BASE)
    if name in RATES:
        src = once(src, 'correction[8][16],*active,', 'active[16],')
        src = once(src, '(y-finalP)*0.00390625f', f'(y-finalP)*({RATES[name]}.f/1024)')
    if name in BANK:
        src = once(src, '(y-finalP)*0.00390625f', f'(y-finalP)*({BANK[name]}.f/1024)')
    return once(src, HOOK, snippet(name)), trie
