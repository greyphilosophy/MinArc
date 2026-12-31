from ..followers.models import generate
from ..suffix.models import once
from ..suffix.screen import signals
from ..sharing.run import X
import subprocess as sp


def capture(w, path):
    signals(path)
    src, trie = generate('large')
    (w/'backoff.h').write_text(trie)
    src = once(src, 'features[Channels-1]=v;', '''features[Channels-1]=v;
    float row[]={features[18],v};
    if(fwrite(row,8,1,cache)!=1)abort();''')
    src = once(src, 'features[INPUTS]=stretchOdds(ppm.forecast())-base;',
               'H qppm=ppm.forecast();if(fwrite(&qppm,2,1,ppmLog)!=1)abort();'
               'features[INPUTS]=stretchOdds(qppm)-base;')
    header = 'static FILE *cache=fopen("features","wb"), *ppmLog=fopen("levels","wb");\n'
    (w/'adaptive_expert.h').write_text(header+src)
    sp.run(['g++','-O3','-ffp-contract=off','-I',w,X/'suffix/probe.cpp','-o',w/'probe'],check=True)
    with (w/'control').open('wb') as out:
        sp.run([w/'probe',path,'18022496'],cwd=w,stdout=out,check=True)
