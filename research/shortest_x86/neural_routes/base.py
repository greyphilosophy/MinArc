"""Shared vocabulary scan and feature scales of the 569499 reader."""
from research.shortest_x86.followers.models import generate
from research.shortest_x86.suffix.models import once

def render(name):
    if name != "local":
        raise ValueError(name)
    src,trie=generate('large')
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
    ]
    for old,new in changes:
        src=once(src,old,new)
    return src,trie
