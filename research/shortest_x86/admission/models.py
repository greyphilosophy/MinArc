"""Learn retention from past word prediction errors without extra weights."""
from ..vocabulary.models import generate, once

PLANS = ('fifo', 'admit', 'evict', 'joint')


def render(name):
    if name not in PLANS:
        raise ValueError(name)
    src, trie = generate('cross4096')
    # Reuse the spelling matched before the delimiter to train the word layer.
    changes = [
        ('void narrow(){','U found;\nvoid narrow(){\n    U exact=0;'),
        ('if(length==w.length)ends+=probWord[j];',
         'if(length==w.length){exact=j;ends+=probWord[j];}'),
        ('tree(wordMass);','found=exact;tree(wordMass);'),
        ('''    U id=0;
    for(U j=1;j<=countWords;j++)
        if(length==vocab[j].length && matches(vocab[j])){id=j;break;}''',
         '    U id=found;'),
        ('features[18]=.25f*','features[18]=0.625f*'),
        ('#define STRENGTH 0.5f','#define STRENGTH 0.75f'),
        ('''if(!j)return 0;
    unsigned age=32-__builtin_clz(wordClock+1-vocab[j].stamp);
    return 32*age+32-__builtin_clz(vocab[j].uses);''',
         'if(!j)return 0;return 32*(32-__builtin_clz(wordClock+1-vocab[j].stamp))+32-__builtin_clz(vocab[j].uses);'),
    ]
    for old,new in changes:
        src=once(src,old,new)
    if name=='fifo':
        return src,trie
    src=once(src,'void observeWord(U c){','''float retain(U i){
    return vocab[i].bias+ageBonus[ageOf(i)];
}
void observeWord(U c){''')
    # After filling the table rotate even on rejection. Only read live slots.
    choose='''        U victim=1+(slot++%VOCAB);
        if(countWords==VOCAB){
'''
    if name in ('evict','joint'):
        choose+='''            U other=1+((victim-1)^(VOCAB/2));
            if(retain(other)<retain(victim))victim=other;
'''
    if name in ('admit','joint'):
        choose+='''            if(retain(victim)>ageBonus[33])victim=0;
'''
    choose+='''        }
        if(victim){
            id=victim;'''
    src=once(src,'        id=1+(slot++%VOCAB);',choose)
    src=once(src,'w.text[i]=spelling[i];','w.text[i]=spelling[i];\n        }')
    return src,trie
