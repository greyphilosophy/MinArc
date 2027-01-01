"""Cross shared byte/word width with resident recency partitions."""
from ..word_retention.models import generate as posterior, once

WIDTHS = (32, 48, 64, 96)
MENU = {f'w{w}_{mode}': (w, mode) for w in WIDTHS for mode in ('base','tiers')}


def generate(name):
    if name == "w64_recall_clocks":
        from ..association.models import generate as association
        src, trie = association("recall+clocks")
        return once(src, "#define WIDTH 32", "#define WIDTH 64"), trie
    w, mode = MENU[name]
    src, trie = posterior('posterior')
    src = once(src, '#define WIDTH 32', f'#define WIDTH {w}')
    if mode == 'tiers':
        src = once(src, 'ageBonus[1024];', 'ageBonus[3072];\nU rank[VOCAB+1];')
        src = once(src, 'return 32*age+', '''return 1024*((rank[j]>=128)+(rank[j]>=1152))+32*age+''')
        src = once(src, 'if(countWords<VOCAB)++countWords;',
                   'if(countWords<VOCAB)rank[id]=countWords++;')
        src = once(src, 'if(id){vocab[id].stamp=', '''if(id){
        for(U j=1;j<=countWords;j++)rank[j]+=rank[j]<rank[id];
        rank[id]=0;
        vocab[id].stamp=''')
    return src, trie
