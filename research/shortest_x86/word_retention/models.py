"""Causal admission, replacement and capacity on the PR 149 cross predictor."""
from pathlib import Path
from ..vocabulary.models import generate as base, once

HERE = Path(__file__).resolve().parent
# Admission price in bits per insertion, compare two residents, vary active capacity.
PLANS = {'admit': (2,0,0), 'evict': (0,1,0), 'resize': (0,0,1), 'joint': (2,1,1),
         'length': (0,0,0), 'spelling': (0,0,0),
         'prior': (0,0,0), 'posterior': (0,0,0), 'adaptive': (2,1,2)}


RELABEL = ('bank','flip','offset','tight','reverse','split')


def generate(name):
    src, trie = base('cross4096')
    if name == 'cross4096':
        return src, trie
    if name in RELABEL:
        # Bijective on live (age, uses, multi-byte) classes on this stream.
        # Age and use counts cannot exceed the number of completed words.
        u = '(32-__builtin_clz(vocab[j].uses))'
        b = '(vocab[j].length>1)'
        one = '(vocab[j].length==1)'
        forms = {
            'bank': (2048,f'32*age+{u}+1024*{b}'),
            'flip': (2048,f'2*(32*age+{u})+{one}'),
            'offset': (2048,f'2*(32*age+{u})-{one}'),
            'tight': (1024,f'40*age+2*{u}+{b}'),
            'reverse': (1024,f'40*{u}+2*age+{b}'),
            'split': (1024,f'20*age+{u}+512*{one}'),
        }
        size, formula = forms[name]
        src = once(src,'ageBonus[1024]',f'ageBonus[{size}]')
        return once(src,'return 32*age+32-__builtin_clz(vocab[j].uses);',
                    'return '+formula+';'),trie
    if name in ('prior','posterior'):
        # Preserve the more likely of two residents. The full forecast
        # is available before the word is observed. The class prior is
        # read after training and clock advance, before inserting.
        scores = ('ageBonus[ageOf(alt)]<ageBonus[ageOf(id)]' if name=='prior'
                  else 'probWord[alt]<probWord[id]')
        src = once(src,'if(countWords<VOCAB)++countWords;',
                   '''if(countWords<VOCAB)++countWords;
        else{
            U alt=1+((id-1)^(VOCAB/2));
            if('''+scores+''')id=alt;
        }''')
        return src,trie
    if name in ('length','spelling'):
        # Soft admission. Retain all rows and learn how much mass to
        # allocate to them according to their initial spelling cost.
        bit = '(vocab[j].length>1)'
        if name == 'spelling':
            src = once(src, 'U length, stamp, uses;', 'U length, stamp, uses, costly;')
            src = once(src, 'w.length=length;',
                       'w.length=length;w.costly=novelty*4096.f<probWord[0];')
            bit = 'vocab[j].costly'
        src = once(src, 'ageBonus[1024]', 'ageBonus[2048]')
        return once(src,'return 32*age+32-__builtin_clz(vocab[j].uses);',
                    'return 2*(32*age+32-__builtin_clz(vocab[j].uses))+'+bit+';'),trie
    price, replace, resize = PLANS[name]
    if resize:
        src = once(src, '#define VOCAB 4096', '#define VOCAB 8192')
    flags = f"""#define PRICE {price}
#define COMPARE {replace}
#define RESIZE {resize}
"""
    if replace:
        src = once(src, 'U length, stamp, uses;', 'U length, stamp, uses, value;')
    anchor = 'void observeWord(U c){'
    src = once(src,anchor,flags+(HERE/'policy.inc').read_text()+anchor)
    if resize == 2:
        src = once(src,'U target=4096, demand;', 'U target=4096, demand, trend;')
        src = once(src,'target=demand<2400?2048:demand>5400?8192:4096;', '''if(!trend)trend=demand;
        target=5*demand<4*trend?2048:5*demand>6*trend?8192:4096;
        trend=(7*trend+demand+4)/8;''')
    begin = src.index('    ++wordClock;',src.index(anchor))
    end = src.index('    olderWord=previousWord;',begin)
    return src[:begin]+'    complete(id);\n'+src[end:],trie
