"""Causal variants of the shared 4096-word predictor."""
from ..followers.models import generate as base, once

SINGLE = ('escape', 'ghost', 'credit', 'pool', 'width', 'regime', 'blend', 'share')
MENU = ('shared', *SINGLE, 'joint')


def generate(name):
    if name not in MENU:
        raise ValueError(name)
    src, trie = base('large')
    active = SINGLE if name == 'joint' else (name,)

    def edit(old, new):
        nonlocal src
        src = once(src, old, new)

    edit('#define STRENGTH 0.5f', '#define STRENGTH 0.75f')
    edit('=.25f*(z-baseline)', '=0.625f*(z-baseline)')
    edit('void narrow(){', 'U found;\nvoid narrow(){\n    U exact=0;')
    edit('if(length==w.length)ends+=probWord[j];',
         'if(length==w.length){exact=j;ends+=probWord[j];}')
    edit('tree(wordMass);', 'found=exact;tree(wordMass);')
    edit('''U id=0;
    for(U j=1;j<=countWords;j++)
        if(length==vocab[j].length && matches(vocab[j])){id=j;break;}''', 'U id=found;')

    def field(code):
        edit('void scoreWords(){', code+'\nvoid scoreWords(){')

    def prior(expr, step):
        edit('+ageBonus[ageOf(j)]);', '+'+expr+'+ageBonus[ageOf(j)]);')
        anchor = 'ageBonus[ageOf(j)]+=.015625f*e;'
        edit(anchor, step+'\n        '+anchor)

    if 'escape' in active:
        # A recent miss history conditions a correction to the root escape.
        field('U misses; float escapeBias[16];')
        prior('(j?0.f:escapeBias[misses])', 'if(!j)escapeBias[misses]+=.0625f*e;')
        edit('++wordClock;', 'misses=(2*misses+!id)&15; ++wordClock;')
    if 'ghost' in active:
        # Remember a trained intercept on eviction. Collisions affect predictions only.
        field('struct Ghost { U tag; float bias; }; Ghost saved[8192];')
        edit('U length, stamp;', 'U length, stamp, tag;')
        edit('w={};', '''if(w.length)saved[w.tag&8191]={w.tag,w.bias};
        w={};
        w.tag=hashWord;
        auto g=saved[hashWord&8191];
        if(g.tag==hashWord)w.bias=.5f*g.bias;''')
    if 'credit' in active:
        field('float fallback;')
        edit('found=exact;', 'fallback=novelty*other; found=exact;')
        edit('U id=found;', '''U id=found;
    float share=id?fallback/(fallback+probWord[id]):0.f;''')
        edit('float(j==id)-probWord[j]',
             '((j==id?1.f-share:0.f)+(j?0.f:share))-probWord[j]')
    if 'pool' in active:
        field('float suffixBias[256];')
        prior('(j?suffixBias[w.text[w.length-1]]:0.f)',
              'if(j)suffixBias[w.text[w.length-1]]+=.015625f*e;')
    if 'width' in active:
        edit('U length, stamp', 'U uses, length, stamp')
        field('''U dims(U j){return j && vocab[j].uses<3?8:WIDTH;}
float projectWord(U j){
    float x=0;
    for(U i=0;i<dims(j);i++)x+=vocab[j].weights.v[i]*thought.v[i];
    return x;
}''')
        edit('inner(w.weights,thought)', 'projectWord(j)')
        edit('adjust(w.weights,grad,thought,e,.125f);', '''for(U i=0;i<dims(j);i++){
            grad.v[i]+=w.weights.v[i]*e;
            w.weights.v[i]+=.125f*e*thought.v[i];
        }''')
        edit('if(id)vocab[id].stamp', 'if(id)++vocab[id].uses;\n    if(id)vocab[id].stamp')
    if 'regime' in active:
        field('U recent; Vector regime[4];')
        edit('float v=state.v[i];','float v=state.v[i]+regime[recent>>6].v[i];')
        edit('float s=1-__builtin_fabsf(thought.v[i]);',
             '''float s=1-__builtin_fabsf(thought.v[i]);
        regime[recent>>6].v[i]+=.015625f*grad.v[i]*s*s;''')
        edit('++wordClock;', 'recent=(recent*15+240*!id)/16; ++wordClock;')
    if 'blend' in active:
        # Interpolate normalized subtree probabilities before log odds mixing.
        edit('v=STRENGTH*(odds(wordMass,node)-baseline);', '''float a=wordMass[2*node+1]/wordMass[node];
        float b=ppm.mass[2*node+1]/(ppm.mass[node]+1.e-20f);
        float t=__builtin_fabsf(a-b)*.25f;
        U q=U((a+t*(b-a))*4096);
        v=STRENGTH*(stretchOdds(q<4096?q:4095)-baseline);''')
    if 'share' in active:
        # Alias first-byte classes to a disjoint portion of the age table.
        edit('ageBonus[32]', 'ageBonus[48]')
        prior('(j?ageBonus[32+(w.text[0]>>4)]:0.f)',
              'if(j)ageBonus[32+(w.text[0]>>4)]+=.015625f*e;')
    return src, trie
