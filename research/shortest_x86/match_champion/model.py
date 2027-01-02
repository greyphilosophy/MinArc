from itertools import product
from pathlib import Path
from ..inheritance.model import render
from ..word_retention.models import once

HERE = Path(__file__).resolve().parent
PLANS = list(product((3, 5), (0, 2), (16, 19), (1, 2)))


def header(plan):
    if plan not in PLANS:
        raise ValueError(plan)
    args = ','.join(map(str, plan))
    return (HERE/'match.h').read_text()+f'\nstatic Passage<{args}> passage;\n'


def hidden(plan):
    src, trie = render('single_keep')
    src = header(plan) + src
    src = once(src, 'Vector state, delta;', '''Vector state, delta;
static inline Vector matchRows[256];
U suggestion;''')
    src = once(src, 'float s=1-__builtin_fabsf(state.v[i]);',
               '''float s=1-__builtin_fabsf(state.v[i]);
        if(suggestion)matchRows[suggestion-256].v[i]+=.015625f*s*s*delta.v[i];''')
    src = once(src, 'history=history*256+c;', '''history=history*256+c;
    passage.append(c);
    suggestion=passage.suggestion();''')
    src = once(src, 'state.v[i]=squash(x);', '''if(suggestion)x+=matchRows[suggestion-256].v[i];
        state.v[i]=squash(x);''')
    return src, trie
