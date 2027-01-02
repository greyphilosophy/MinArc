"""Five independent switches on four 512-unit heads with shared word prediction."""
from ..four_heads.model import generate as base, once

FLAGS = ('share', 'specialize', 'route', 'rates', 'residual')
MENU = tuple(f'h{m:02d}' for m in range(32))


def generate(name, vocab=4096):
    if name == 'incumbent':
        return base(name)
    mask = MENU.index(name)
    src, trie = base(f'shared{vocab}')
    if mask & 1:
        src = once(src, 'U seed=(history&255)+1;', '''Vector previous=state;
    U seed=(history&255)+1;''')
        src = once(src, '.75f*state.v[i]', '''.5f*previous.v[i]+.0625f*(
            previous.v[i%Span]+previous.v[Span+i%Span]+
            previous.v[2*Span+i%Span]+previous.v[3*Span+i%Span])''')
    if mask & 2:
        # One history length per specialist and one generalist. Mirror on update.
        for op in ('inputRows[key(j)].v[i]+=', 'x+=inputRows[key(j)].v[i]'):
            src = once(src, 'for(U j=0;j<3;j++)'+op,
                       'for(U j=0;j<3;j++)if(i/Span==3 || i/Span==j)'+op)
    if mask & 8:
        src = once(src, 'float error=float(y)-prediction[i/Span];',
                   'float error=(float(y)-prediction[i/Span])*(.5f+.25f*(i/Span));')
    if mask & 4:
        src = once(src, 'float prediction[Heads];', '''float prediction[Heads];
float risk[2][Heads]{};
U region;''')
        src = once(src, 'bitNode=node;', '''bitNode=node;
    region=file>=10;''')
        src = once(src, 'void observe(U y){', '''void observe(U y){
    for(int h=0;h<Heads;h++){
        float err=float(y)-prediction[h];
        float &r=risk[region][h];
        r+=(err*err-r)*.03125f;
    }''')
    if mask & 20:
        # In residual mode head h fits the error after the first h+1 terms.
        # Use the final sum, not the average of the intermediate sums.
        weight = '(2.f-risk[region][head])' if mask & 4 else '1.f'
        src = once(src, 'float z=0;\n    for(int head=', 'float z=0,total=0;\n    for(int head=')
        src = once(src, 'z+=logit;', f'''float importance={weight};
        total+=importance;
        z+=importance*logit;''')
        if mask & 16:
            scale = '.5f' if mask & 4 else '1.f'
            src = once(src, 'float mult=power(logit);', f'float mult=power(z*{scale});')
            src = once(src, 'z/=Heads;', f'z*={scale};')
            src = once(src, 'float z=0,total=0;', 'float z=0;')
            src = once(src, 'total+=importance;', '')
        else:
            src = once(src, 'z/=Heads;', 'z/=total;')
    return src, trie


def portable(name, vocab=4096):
    src, trie = generate(name, vocab)
    return once(src, 'asm("sqrtss %1,%0":"=x"(norm):"x"(norm));',
                'norm=__builtin_sqrtf(norm);'), trie
