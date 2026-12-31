"""Capacity and frequency-sensitive replacement on PR 135's word model."""
from pathlib import Path
from ..followers.models import generate as initial, once

HERE = Path(__file__).resolve().parent
# The name selects an eviction or scoring policy and a capacity.
PLANS = {
    'fifo8192': 8192, 'fifo16384': 16384, 'fifo32768': 32768,
    'hot4096': 4096, 'hot8192': 8192,
    'rank4096': 4096, 'promote4096': 4096,
    'fifo3072': 3072, 'fifo5120': 5120, 'fifo6144': 6144,
    'count4096': 4096, 'count8192': 8192,
    'cross4096': 4096, 'cross8192': 8192,
    'wrap5120': 5120, 'reset5120': 5120,
}


def generate(name):
    if name not in PLANS:
        return initial(name)
    capacity = PLANS[name]
    src, trie = initial('large')
    src = once(src, '#define VOCAB 4096', f'#define VOCAB {capacity}')
    if name == 'wrap5120':
        src = once(src, 'id=1+(slot++%VOCAB);','id=slot=slot==VOCAB?1:slot+1;')
    if name == 'reset5120':
        src = once(src, 'id=1+(slot++%VOCAB);','id=++slot;if(slot==VOCAB)slot=0;')
    if name.startswith('hot'):
        src = once(src, 'U length, stamp;', 'U length, stamp, credit;')
        src = once(src, '    if(!id && length<=24){\n        id=1+(slot++%VOCAB);',
                   """    if(id)++vocab[id].credit;
    if(!id && length<=24){
        for(;;){
            id=1+(slot++%VOCAB);
            if(!vocab[id].credit)break;
            vocab[id].credit>>=1;
        }""")
    if name in ('rank4096','promote4096'):
        # Heap-shaped table. A hit may promote its complete trained row one
        # level. The learned depth prior gives slot positions a price.
        src = once(src, 'U length, stamp;', 'U length, stamp, uses;')
        if name == 'rank4096':
            src = once(src, 'void scoreWords(){', '''float rankBias[32];
unsigned level(unsigned j){return j?32-__builtin_clz(j):0;}
void scoreWords(){''')
            src = once(src, '+ageBonus[ageOf(j)]);',
                       '+ageBonus[ageOf(j)]+rankBias[level(j)]);')
            src = once(src, 'ageBonus[ageOf(j)]+=.015625f*e;',
                       'ageBonus[ageOf(j)]+=.015625f*e; rankBias[level(j)]+=.015625f*e;')
        src = once(src, 'id=1+(slot++%VOCAB);',
                   'id=countWords<VOCAB?countWords+1:1+VOCAB/2+(slot++%(VOCAB/2));')
        src = once(src, 'if(id)vocab[id].stamp=wordClock;', '''if(id){
        auto &w=vocab[id];
        w.stamp=wordClock;
        ++w.uses;
        if(id>1 && w.uses>vocab[id/2].uses){
            auto t=w;
            w=vocab[id/2];
            vocab[id/2]=t;
        }
    }''')
    if name.startswith(('count','cross')):
        src = once(src, 'U length, stamp;', 'U length, stamp, uses;')
        src = once(src, 'if(id)vocab[id].stamp=wordClock;',
                   'if(id){vocab[id].stamp=wordClock;++vocab[id].uses;}')
    if name.startswith('cross'):
        src = once(src, 'ageBonus[32]', 'ageBonus[1024]')
        src = once(src, 'return j?32-__builtin_clz(wordClock+1-vocab[j].stamp):0;',
                   '''if(!j)return 0;
    unsigned age=32-__builtin_clz(wordClock+1-vocab[j].stamp);
    return 32*age+32-__builtin_clz(vocab[j].uses);''')
    if name.startswith('count'):
        # Learn the effect of use count without moving any word rows.
        src = once(src, 'void scoreWords(){', '''float useBias[32];
unsigned bucket(unsigned j){return j?32-__builtin_clz(vocab[j].uses):0;}
void scoreWords(){''')
        src = once(src, '+ageBonus[ageOf(j)]);',
                   '+ageBonus[ageOf(j)]+useBias[bucket(j)]);')
        src = once(src, 'ageBonus[ageOf(j)]+=.015625f*e;',
                   'ageBonus[ageOf(j)]+=.015625f*e; useBias[bucket(j)]+=.015625f*e;')
    return src, trie
