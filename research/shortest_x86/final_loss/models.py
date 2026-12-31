from pathlib import Path
from ..learning.models import generate as shared
from ..followers.models import once


def generate(base, mask=0, policy=79):
    if policy not in (79,140) or base not in ('shared','cross') or mask not in (0,1,3):
        raise ValueError((base,mask))
    s,trie=shared('shared')
    if base=='cross':
        s=once(s,'U length, stamp;', 'U length, stamp, uses;')
        s=once(s,'if(id)vocab[id].stamp=wordClock;', 'if(id){vocab[id].stamp=wordClock;++vocab[id].uses;}')
        s=once(s,'ageBonus[32]', 'ageBonus[1024]')
        s=once(s,'return j?32-__builtin_clz(wordClock+1-vocab[j].stamp):0;',
               'if(!j)return 0;return 32*(32-__builtin_clz(wordClock+1-vocab[j].stamp))+32-__builtin_clz(vocab[j].uses);')
    if mask:
        group='file>=10' if mask==3 else '0'
        guard='' if mask==3 else 'if(file>=10){current=nullptr;return v;}'
        s=once(s,'    U forecast(const H *f){',RESIDUAL+f"""
    Residual finalCells[{2 if mask==3 else 1}], *current;
    U forecast(const H *f){{""")
        s=once(s,'return v>32767?32767:v;',f'''v=v>32767?32767:v;
        {guard}
        current=&finalCells[{group}];
        return current->forecast(v,{policy});''')
        s=once(s,'void learn(U y){for','void learn(U y){if(current)current->update(y);for')
    return s,trie


HERE=Path(__file__).resolve().parent
RESIDUAL=(HERE/'residual.h').read_text()
