"""Generate encoder and decoder from the same suffix model."""
from ..tempering.build import r, bank

# depth, escape scale, discount, singleton weighting, deterministic multiplier,
# rescale threshold (0 means saturate), auxiliary input
PLANS = {
    'control': None,
    'overlap': (12,1,.5,False,1,0,'base'),
    'singletons': (12,1,.5,True,1,0,'base'),
    'deterministic': (12,1,.5,False,.5,0,'base'),
    'aging': (12,1,.5,False,1,200,'base'),
    'epstein': (10,2.74,.82,True,.434,200,'base'),
    'routed': (10,2.74,.82,True,.434,200,'order'),
    'short': (10,1,.5,False,1,0,'base'),
    'discount': (12,2,.75,False,1,0,'base'),
    'long': (16,1,.5,False,1,0,'base'),
    'fast': (12,.5,.25,False,1,0,'base'),
    'centered': (12,1,.5,False,1,0,'center'),
}


SECOND = {
    'plain-gate': (12,1,.5,False,1,0,'order'),
    'mild': (12,1.5,.625,False,1,0,'order'),
    'rich': (12,2,.75,False,1,0,'order'),
    'rare': (12,2,.75,True,1,0,'order'),
    'skew': (12,2,.75,True,.5,0,'order'),
    'discount-gate': (12,1,.75,False,1,0,'order'),
    'half': (12,2,.75,False,1,0,'half'),
    'twice': (12,2,.75,False,1,0,'twice'),
    'regime': (12,2,.75,False,1,0,'regime'),
    'threshold': (12,2,.75,False,1,0,'threshold'),
    'deep': (16,2,.75,False,1,0,'order'),
    'compact': (12,2.75,.8125,True,.5,0,'order'),
    'rare-plain': (12,2,.75,True,1,0,'base'),
    'simple': (12,2,.75,False,.5,0,'base'),
    'additive': (12,3,.875,False,1,0,'base'),
    'aggressive': (12,1.5,.875,False,1,0,'base'),
}


# Compress the reference design into two tunable constants and a multiplier
# on the existing PPM channel. Keep the causal state machine unchanged.
THIRD = {
    'two-rare': (12,2,.75,True,1,0,'double-order'),
    'two-gated': (12,2,.75,False,1,0,'double-order'),
    'two-aggressive': (12,1.5,.875,False,1,0,'twice'),
    'two-soft': (12,1,.75,False,1,0,'twice'),
    'two-skew': (12,2,.75,True,.5,0,'double-order'),
    'two-light': (12,1.5,.625,False,1,0,'twice'),
    'two-long': (16,2,.75,False,1,0,'twice'),
    'two-short': (10,2,.75,False,1,0,'twice'),
    'two-centered': (12,2,.75,False,1,0,'double-center'),
    'two-strong': (12,1.5,.8125,True,1,0,'twice'),
    'power': (12,1.5,.75,True,1,0,'power'),
    'sparse': (12,1.25,.75,False,1,0,'base'),
    'light': (12,1.5,.6875,True,1,0,'base'),
    'direct': (12,1.5,.75,True,1,0,'order'),
    'steep': (12,2.25,.875,True,1,0,'order'),
    'gate-bias': (12,2,.75,True,1,0,'bias'),
}
# One-dimensional gain sweep around the best third-screen plan.
GAIN = (1.0, 1.5, 2.25, 2.5, 3.0, 3.5, 4.0)
FOURTH = {f'gain-{gain}': (*THIRD['two-strong'][:-1],gain) for gain in GAIN}
ALL = PLANS | SECOND | THIRD | FOURTH


def once(s, old, new):
    r.check(s.count(old)==1)
    return s.replace(old,new)


def generate(name):
    model = bank.synthesize('control')
    trie = (r.X/'backoff.h').read_text()
    plan = ALL[name]
    if plan is None:
        return model,trie
    depth,rate,discount,weighted,det,age,feature = plan
    # Use the existing bounded trie and first-hit update. A suffix contributes
    # even if its symbol was already seen higher up. Normalize at bit query.
    formula = '(kinds+ones)*.5f' if weighted else 'kinds'
    denominator = '.25f' if name in ('epstein','routed') else f'{discount}f'
    block = f"""
        for(U i=256;i<512;i++)mass[i]=0;
        float rest=1;
        for(int d=live;d>=0;--d){{
            U first=trie[path[d]].child;
            if(!first)continue;
            U total=0,kinds=0,ones=0;
            for(U q=first;q;q=trie[q].sibling){{
                ++kinds;
                total+=trie[q].count;
                ones+=trie[q].count==1;
            }}
            float pass={float(rate)}f*({formula});
            if(kinds==1)pass*={float(det)}f;
            float unit=rest/(total-{denominator}*kinds+pass);
            for(U q=first;q;q=trie[q].sibling)
                mass[256+trie[q].symbol]+=unit*(trie[q].count-{discount}f);
            rest=unit*pass;
        }}
        for(U i=256;i<512;i++)mass[i]+=rest/256;
"""
    trie = '// Accumulate evidence from every available suffix.\n'+trie[trie.index('namespace backoff'):]
    trie = trie[:trie.index('    void distribute(){')]+'    void distribute(){'+block+trie[trie.index('        for(int j=255;'):]
    if age:
        trie = once(trie,'if(count<65535)++count;',f'''if(++count=={age})
                    for(U q=head;q;q=trie[q].sibling)
                        trie[q].count=(trie[q].count+1)>>1;''')
    if isinstance(feature,float):
        model=once(model,'float z=0;',f'features[16]*={feature}f;float z=0;')
        feature='base'
    if feature.startswith('double-'):
        model=once(model,'float z=0;', 'features[16]*=2.f;float z=0;')
        feature=feature[7:]
    if feature=='bias':
        model=once(model,'features[14]=1;', 'features[14]=order<4;')
    elif feature=='power':
        model=once(model,'float z=0;', 'features[16]*=1.5f;float z=0;')
    elif feature=='regime':
        # Two-timescale comparison of absolute forecast errors. Retain
        # separate adaptation speeds without integer flags in the stream.
        model = once(model,'U fails=0','float quick=0,slow=0; U fails=0')
        model = once(model,'if(fnu>=10)', 'if(quick>slow+.03125f)e*=1.5f;if(fnu>=10)')
        model = once(model,'hist=2*hist+y;', '''hist=2*hist+y;
        float err=__builtin_fabsf(float(y)-finalP);
        quick+=(err-quick)/32;slow+=(err-slow)/512;''')
    elif feature in ('half','twice'):
        model=once(model,'float z=0;', 'features[16]*='+('0.5f;' if feature=='half' else '2.f;')+'float z=0;')
    elif feature!='base':
        line = next(x for x in model.splitlines() if 'features[17]=' in x)
        aux = 'z*(order<4)' if feature=='order' else '(float(level)-2048)*.00048828125f'
        if feature=='threshold':
            aux='z*(order<2)'
        model = once(model,line,'        {float z=features[0]+features[16];features[17]='+aux+';}')
        if feature=='center':
            model = once(model,'features[INPUTS]=stretchOdds(ppm.forecast())-base;',
                         'U level=ppm.forecast();features[INPUTS]=stretchOdds(level)-base;')
    if depth!=12:
        model = '#undef PPM_DEPTH\n#define PPM_DEPTH '+str(depth)+'\n'+model
    return model,trie
