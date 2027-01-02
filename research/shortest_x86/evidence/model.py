"""Competing correction heads over the unchanged specialized reader."""
from ..fisher.model import render as champion
from ..word_retention.models import once

MENU = ('base','fixed','slow','fast')

KERNEL = """
    struct Evidence {
        U w, a, b;
        static U bin(float x){
            U v=U(x*32768);
            return v>32767?32767:v;
        }
        U predict(float x,float z){
            // Initial zero means equal prior. Updates never return zero.
            if(!w)w=32768;
            a=bin(x); b=bin(z);
            return ((65536-w)*a+w*b+32768)>>16;
        }
        void learn(U y){
            U u=2*(y?a:32767-a)+1;
            U v=2*(y?b:32767-b)+1;
            U n=w*v, d=n+(65536-w)*u;
            U next=((65536ull*n)+(d>>1))/d;
            w=next<1?1:(next>65535?65535:next);
        }
    };
    Evidence evidence;
"""


def render(name):
    if name not in MENU:
        raise ValueError(name)
    src,trie=champion('base')
    if name=='base':
        return src,trie
    fields=KERNEL
    extra=''
    learn='evidence.learn(y);'
    opponent='prob'
    if name!='fixed':
        rate={'slow':'0.0009765625f','fast':'0.015625f'}[name]
        fields+='float shadow[8][16],*alt,other;\n'
        extra="""
        alt=shadow[fails&7];
        float qz=z;
        for(int i=0;i<16;i++)qz+=alt[i]*hidden[i];
        qz=qz>8?8:qz< -8?-8:qz;
        gain.i=0x3f800000+int(qz*8388608);
        float qx=(2*p+1)*gain.f;
        other=qx/(qx+(8191-2*p));
        """
        learn+=f'for(int i=0;i<16;i++)alt[i]+=(y-other)*{rate}*hidden[i];'
        opponent='other'
    src=once(src,'U fails=0',fields+'U fails=0')
    src=once(src,'active=correction',extra+'active=correction')
    src=once(src,'U v=U(finalP*32768);\n        return v>32767?32767:v;',
             f'return evidence.predict(finalP,{opponent});')
    src=once(src,'void learn(U y){for(int i=0;i<16;i++)active',
             'void learn(U y){'+learn+'for(int i=0;i<16;i++)active')
    return src,trie
