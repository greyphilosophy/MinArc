"""Independent switches over the PR 172 posterior model."""
from ..word_retention.models import generate as base, once

PLANS = dict(posterior=0, shared=1, recall=2, clocks=4, gated=8, context=16, joint=31)


FEATURES = ('shared', 'recall', 'clocks', 'gated', 'context')


def label(mask):
    if type(mask) is not int or not 0 <= mask < 1 << len(FEATURES):
        raise ValueError('invalid association mask')
    if mask == 0:
        return 'posterior'
    if mask == 31:
        return 'joint'
    return '+'.join(f for i, f in enumerate(FEATURES) if mask & (1 << i))


UNIVERSE = {label(m): m for m in range(1 << len(FEATURES))}


def generate(name):
    src, trie = base('posterior')
    mask = UNIVERSE[name]
    if mask & 1:
        # Content signatures survive eviction. Collisions share statistics.
        src = once(src, 'void scoreWords(){', '''U tail[8192][4], seen[8192], parentOf[8192];
U bucket(U x){return x*2654435761u>>19;}
float affinity(U j){
    if(!j)return 0;
    U a=bucket(previousWord), b=parentOf[bucket(vocab[j].identity)], hits=0;
    for(U i=0;i<4;i++)if(tail[a][i])
        for(U k=0;k<4;k++)hits+=tail[a][i]==tail[b][k];
    return .125f*hits;
}
void scoreWords(){''')
        src = once(src, 'U length, stamp, uses;', 'U length, stamp, uses, identity;')
        src = once(src, 'w.length=length;', 'w.identity=hashWord;w.length=length;')
        src = once(src, 'olderWord=previousWord;', '''U a=bucket(previousWord);
    parentOf[bucket(hashWord)]=a;
    tail[a][seen[a]++%4]=hashWord;
    olderWord=previousWord;''')
        src = once(src, '+ageBonus[ageOf(j)]);', '+ageBonus[ageOf(j)]+affinity(j));')
    if mask & 2:
        src = once(src, '#define NEIGHBORS 0', '#define NEIGHBORS 512')
        assert src.count('Channels=INPUTS+4;') == 2
        src = src.replace('Channels=INPUTS+4;', 'Channels=INPUTS+5;')
    if mask & 4:
        src = once(src, '.75f*state.v[i]', '(.5f+.5f*i/WIDTH)*state.v[i]')
    if mask & 8:
        src = once(src, '#define WIDTH 32', '#define WIDTH 64')
        src = once(src, 'state.v[i]=squash(x);', '''float keep=.5f+.5f*squash(inputRows[key(0)].v[i]);
        state.v[i]=keep*state.v[i]+(1-keep)*squash(x);''')
    if mask & 16:
        src = once(src, 'void consult(U node,U file){', '''U distance,inside,ctx;
float ctxBias[4096];
void consult(U node,U file){
    ctx=node+256*(inside+2*(distance>10)+4*((history&255)-65u<26)+8*(file>=10));''')
        src = once(src, '.25f*(z-baseline);', '.25f*(z-baseline)+ctxBias[ctx];')
        src = once(src, 'void observe(U y){', '''void observe(U y){
    ctxBias[ctx]+=.03125f*(float(y)-finalP);''')
        src = once(src, '++position;', '''++position;
    distance=(c==46||c==33||c==63)?0:distance+1;
    if(c==40||c==41)inside=c==40;''')
    return src, trie
