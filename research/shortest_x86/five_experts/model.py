"""Independent switches on the PR 198 shared-width winner."""
from ..width_tiers.model import generate as control
from ..word_retention.models import once

PARTS = ('ensemble','credit','seed','recall','adaptive')
MENU = {'base':(), **{k:(k,) for k in PARTS}, 'joint':PARTS}


def generate(name):
    src,trie = control('w64_base')
    parts = MENU[name]
    if 'seed' in parts:
        src = once(src,'w.length=length;', '''w.length=length;
        for(int i=0;i<WIDTH;i++)w.weights.v[i]=thought.v[i]*.25f;''')
    if 'recall' in parts:
        src = once(src,'#define NEIGHBORS 0','#define NEIGHBORS 32')
        assert src.count('Channels=INPUTS+4;')==2
        src = src.replace('Channels=INPUTS+4;', 'Channels=INPUTS+5;')
    if 'credit' in parts:
        src = once(src,'Vector state, delta;', '''Vector state, delta, past[8];
U keys[8][3];''')
        left = src.index('    for(int i=0;i<WIDTH;i++){',src.index('if(fnu<10)observeWord(c);'))
        right = src.index('    history=history*256+c;',left)
        src = src[:left]+'''    U slotNow=(position-1)&7;
    past[slotNow]=state;
    for(U j=0;j<3;j++)keys[slotNow][j]=key(j);
    U depth=2;
    if(position>=4096)depth=4;
    if(position>=65536)depth=8;
    for(U lag=0;lag<depth && lag<position;lag++){
        U at=(slotNow-lag)&7;
        for(int i=0;i<WIDTH;i++){
            float s=1-__builtin_fabsf(past[at].v[i]);
            float dx=s*s*delta.v[i];
            for(U j=0;j<3;j++)inputRows[keys[at][j]].v[i]+=.015625f*dx;
            delta.v[i]=.75f*dx;
        }
    }
'''+src[right:]
    if 'ensemble' in parts:
        src = once(src,'seed=seed*1664525', '''if(!(i&15))seed=(history&255)+1+unsigned(i)*2654435761u;
        seed=seed*1664525''')
    if 'adaptive' in parts or 'ensemble' in parts:
        heads = 4 if 'ensemble' in parts else 1
        adaptive = 'adaptive' in parts
        fields = 'static inline Vector second[256];' if adaptive else ''
        src = once(src,'float prediction;',f'''static constexpr int Heads={heads}, Span=WIDTH/Heads;
float prediction[Heads];
{fields}''')
        src = once(src,'''float z=inner(state,outputs[node]);
    float multiplier=power(z);
    prediction=multiplier/(1+multiplier);''','''float z=0;
    for(int head=0;head<Heads;head++){
        float logit=0;
        for(int i=head*Span;i<(head+1)*Span;i++)
            logit+=state.v[i]*outputs[node].v[i];
        z+=logit;
        float mult=power(logit);
        prediction[head]=mult/(1+mult);
    }
    z/=Heads;''')
        scale = '''if(g>.25f)g=.25f;
        if(g< -.25f)g=-.25f;
        float &v=second[bitNode].v[i];
        v+=.015625f*(g*g-v);
        float root=v+.00390625f;
        asm("sqrtss %1,%0":"=x"(root):"x"(root));
        g*=.125f/root;''' if adaptive else ''
        src = once(src,'adjust(outputs[bitNode],delta,state,float(y)-prediction,.03125f);',
                   '''for(int i=0;i<WIDTH;i++){
        float error=float(y)-prediction[i/Span];
        float &weight=outputs[bitNode].v[i];
        delta.v[i]+=weight*error;
        float g=error*state.v[i];
        '''+scale+'''
        weight+=.03125f*g;
    }''')
    return src,trie
