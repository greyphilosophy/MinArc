"""Render the shared lookup model, capturing only gain-independent residuals."""
import subprocess
from ..vocabulary.models import generate, once
from ..suffix.models import r
from ..suffix.screen import signals

N = 18022496


def render(a, b, mode='native', rate=4):
    src, trie = generate('cross4096')
    for x, y in [
        ('void narrow(){', 'U found;\nvoid narrow(){\n    U exact=0;'),
        ('if(length==w.length)ends+=probWord[j];',
         'if(length==w.length){exact=j;ends+=probWord[j];}'),
        ('tree(wordMass);','found=exact;tree(wordMass);'),
        ('''    U id=0;
    for(U j=1;j<=countWords;j++)
        if(length==vocab[j].length && matches(vocab[j])){id=j;break;}''','    U id=found;'),
        ('features[18]=.25f*', f'features[18]={a/16}f*'),
        ('#define STRENGTH 0.5f', f'#define STRENGTH {b/16}f')]:
        src = once(src,x,y)
    src = once(src, '0.00390625f*hidden[i]', f'{rate/1024}f*hidden[i]')
    if mode == 'capture':
        src = 'static FILE*cache=fopen("features","wb");\n'+src
        src = once(src,'features[Channels-1]=v;', '''features[Channels-1]=v;
    float pair[]={features[18],v};
    if(fwrite(pair,8,1,cache)!=1)abort();''')
    elif mode == 'cached':
        src = src[:src.index('#define WIDTH')]+src[src.index('    U forecast(const H *f){'):]
        src = 'static FILE*cache=fopen("features","rb");\n'+src
        src = once(src,'consult(prefix,file);',
                   f'if(fread(features+18,8,1,cache)!=1)abort();features[18]*={a/16}f;features[19]*={b/16}f;')
    elif mode != 'native':
        raise ValueError(mode)
    return src,trie


def compile_model(w, a, b, mode, rate=4):
    src,trie = render(a,b,mode,rate)
    (w/'adaptive_expert.h').write_text(src)
    (w/'backoff.h').write_text(trie)
    cpp = 'sharing/measure.cpp' if mode=='cached' else 'suffix/probe.cpp'
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,r.X/cpp,'-o',w/'trial'],check=True)


def capture(w,path):
    t=r.clock()
    w.mkdir()
    signals(path)
    compile_model(w,16,16,'capture')
    with (w/'direct').open('wb') as f:
        subprocess.run([w/'trial',path,str(N)],cwd=w,stdout=f,check=True)
    r.check((w/'features').stat().st_size==8*N)
    return r.elapsed(t)


def decoder(gains, inline):
    a,b,c = gains
    src = render(a,b,rate=c)[0]
    if inline:
        src = once(src, '''unsigned age=32-__builtin_clz(wordClock+1-vocab[j].stamp);
    return 32*age+32-__builtin_clz(vocab[j].uses);''',
                   'return 32*(32-__builtin_clz(wordClock+1-vocab[j].stamp))+32-__builtin_clz(vocab[j].uses);')
        src = once(src, 'if(!j)return 0;\n    return 32*', 'if(!j)return 0;return 32*')
    return src
