"""Causal successor votes on the 4096-word reader."""
from ..followers.models import generate
from ..suffix.models import once

PLANS = {
    'large': (0, '', 0),
    'plain': (64, '', 4),
    'adaptive': (64, 'A', 4),
    'deep': (128, '', 4),
    'wide': (256, '', 4),
    'index': (64, 'I', 4),
    'recent': (64, 'R', 4),
    'shared': (64, 'S', 4),
    'joint': (128, 'AIRS', 4),
    'deep-soft': (128, '', 8),
    'wide-soft': (256, '', 16),
    'shared-half': (64, 'SH', 4),
    'joint-half': (128, 'AIRSH', 4),
    'adaptive-quarter': (64, 'AQ', 4),
}


def render(name, cached=False):
    depth, flags, prior = PLANS[name]
    src, trie = generate('large')
    if cached:
        # The word and recurrent channels do not read the post-mixer.
        start = src.index('#define WIDTH')
        stop = src.index('    U forecast', start)
        src = src[:start] + src[stop:]
        src = once(src, 'consult(prefix,file);', 'if(fread(features+18,8,1,cache)!=1)abort();')
        src = 'static FILE*cache=fopen("features","rb");\n' + src
    if not depth:
        return src, trie
    if not cached:
        src = once(src, 'features[Channels-1]=v;', 'features[19]=v;')
    assert src.count('Channels=INPUTS+4;') == 2
    src = src.replace('Channels=INPUTS+4;', 'Channels=INPUTS+5;')
    indexed = 'I' in flags
    banks = 2 if indexed else 1
    cursor = '(head[key]-1-i)' if 'R' in flags else 'i'
    weight = '1+(i<Depth/4)' if 'R' in flags else '1'
    smooth = '1+(total>>3)' if 'A' in flags else str(prior)
    code = f"""
    static constexpr U Depth={depth}, Choices={banks};
    static inline H memory[256*Choices][Depth];
    U head[256*Choices], savedPrefix, votes[Choices];
    int advantage;
    U address(U j){{return j?256+((hist^(hist>>8))&255):hist&255;}}
    void vote(U prefix,U base){{
        savedPrefix=prefix;
        for(U j=0;j<Choices;j++){{
            U key=address(j),ones=0,total=0;
            for(U i=0;i<Depth;i++){{
                U v=memory[key][{cursor} & (Depth-1)] >> (__builtin_clz(prefix)-24);
                if((v>>1)==prefix){{
                    U weight={weight};
                    ones+=(v&1)*weight;
                    total+=weight;
                }}
            }}
            U prior={smooth};
            votes[j]=(4096*ones+2*prior*base)/(total+2*prior);
        }}
        features[20]=stretchOdds(votes[Choices==2 && advantage>0]);
    }}
    void remember(U y){{
        if(Choices==2){{
            int diff=int(votes[1])-int(votes[0]);
            advantage+= (y?diff:-diff)-advantage/64;
        }}
        if(savedPrefix>=128)for(U j=0;j<Choices;j++){{
            U key=address(j);
            memory[key][head[key]++ & (Depth-1)]=2*savedPrefix+y;
        }}
    }}
"""
    if 'H' in flags or 'Q' in flags:
        scale = '.5f' if 'H' in flags else '.25f'
        code = once(code, 'features[20]=', 'features[20]='+scale+'*')
    anchor = '    U forecast(const H *f){'
    src = once(src, anchor, code + anchor)
    if 'S' in flags:
        # Reuse the exact PPM score already computed for feature 16.
        call = 'levels[cursorPPM++]' if cached else 'ppm.forecast()'
        needle = f'features[INPUTS]=stretchOdds({call})-base;'
        src = once(src, needle, f'U shared={call};features[INPUTS]=stretchOdds(shared)-base;')
    src = once(src, 'features[16]*=2.f;', 'vote(prefix,'+('shared' if 'S' in flags else '2048')+');features[16]*=2.f;')
    return once(src, 'hist=2*hist+y;', 'remember(y);hist=2*hist+y;'), trie
