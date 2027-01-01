"""Selective carry across file identifiers in the fixed width-64 recall expert."""
from ..width_tiers.depth import generate
from ..word_retention.models import once
from ..orbits.characters import render as single

POLICIES = ('keep', 'state', 'correction', 'both')
MENU = POLICIES + tuple('single_'+p for p in POLICIES)


def render(name):
    if name not in MENU:
        raise ValueError(name)
    src, trie = single('single') if name.startswith('single_') else generate('d32_fixed')
    name = name.removeprefix('single_')
    if name == 'keep':
        return src, trie
    src = once(src, 'U fails=0', 'U previousFile=0; U fails=0')
    hook = 'U order=f[6]&255, file=f[6]>>8;'
    actions = ''
    if name in ('state', 'both'):
        actions += 'state=Vector{};'
    if name in ('correction', 'both'):
        actions += 'for(auto &row:correction)for(float &v:row)v=0;'
    return once(src, hook, hook + '''
        if(previousFile!=file){
            previousFile=file;
            ''' + actions + '''
        }'''), trie
