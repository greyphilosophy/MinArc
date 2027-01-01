"""Causal fixed-point orbit experiments over the depth-32 predictor."""
from ..width_tiers.depth import generate as baseline
from ..word_retention.models import once

MENU = ('feature', 'partition', 'residual', 'weights', 'joint')
HOOK = 'active=correction[fails&7];'
ORBIT = """
        int ox=int(hist&31)-16, oy=int((hist>>5)&31)-16;
        int cx=-12, cy=2;
        unsigned age=0;
        for(;age<6 && ox*ox+oy*oy<=1024;age++){
            int nx=(ox*ox-oy*oy)/16+cx;
            oy=2*ox*oy/16+cy;
            ox=nx;
        }
"""


MANDELBROT = ORBIT.replace('int cx=-12, cy=2;', 'int cx=ox, cy=oy; ox=oy=0;')


def generate(name):
    if name not in MENU:
        raise ValueError(name)
    src, trie = baseline('d32_fixed')
    joint = name == 'joint'
    code = ''
    if name == 'weights' or joint:
        # Generate the prior once. Online learning then supplies corrections.
        code += """
        if(!seeded){
            seeded=1;
            for(unsigned h=0;h<128;h++){
                unsigned hist=h*73;
        """ + ORBIT + """
                correction[h/16][h%16]=ox*(1.f/65536);
            }
        }
"""
        src = once(src, 'U fails=0', 'U seeded=0; U fails=0')
    if name == 'feature' or joint:
        code += ORBIT + 'hidden[15]+=ox*(1.f/256);\n'
    if name == 'residual' or joint:
        # Recursive dyadic differences of adjacent hidden outputs.
        code += """
        for(int stride=1;stride<16;stride*=2)
            for(int k=0;k<16;k+=2*stride)
                hidden[k+stride]-=hidden[k];
"""
    if name == 'partition' or joint:
        code += '{' + MANDELBROT
        code += 'active=correction[age];}'
    else:
        code += HOOK
    return once(src, HOOK, code), trie
