"""Causal per-mixer adaptation of the specialized width-256 champion."""
from ..fisher.model import render as champion
from ..word_retention.models import once

MODES = {'base': None, 'gap': (0, 4), 'half': (256, 4),
         'persistent': (384, 4), 'damped': (384, 0.25)}
MENU = tuple(MODES)

MONITOR = """
struct Monitor {
    U fast, slow, persistence, loss, cool, left;
    void observe(U y, float z, U node, U pos) {
        // Standalone forecast of this context row on the teacher log odds.
        float mass=power(z);
        Bits observed={ (y ? mass : 1.f)/(1.f+mass) };
        U raw=U(observed.i)>>14;
        loss+=(127u<<9)-(raw<(111u<<9)?(111u<<9):raw);
        if(node<128)return;
        fast=(31*fast+loss)/32;
        slow=(511*slow+loss)/512;
        loss=0;
        bool high=20*fast>20*slow+37*512;
        persistence=(63*persistence+512*U(high))/64;
        if(left)--left;
        if(cool)--cool;
        else if(pos>=4096 && high && persistence>=THRESHOLD){
            slow=fast;
            persistence=0;
            left=1024;
            cool=4096;
        }
    }
};
Monitor locality[16];
"""


def render(name):
    params = MODES[name]
    src, trie = champion('base')
    if params is None:
        return src, trie
    threshold, factor = params
    src = once(src, 'void observe(U y){',
               MONITOR.replace('THRESHOLD',str(threshold))+'void observe(U y){')
    src = once(src, 'float step=e;', f'''auto &m=locality[j];
            float step=m.left ? e*{factor:.2f}f : e;
            m.observe(y,features[0]+hidden[j],bitNode,position);''')
    return src, trie
