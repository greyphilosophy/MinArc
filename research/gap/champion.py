"""Add accounting probes to the hash-pinned Calgary decoder in a fresh directory."""
from pathlib import Path
import hashlib

def instrument():
    files={'c.C':'20b557d8a1eef86a91e8e65514e0e31d378f12b4910299f9de429cc1311588d9',
           'd':'7e81007c3d144e4122049d0664aaeb49cc5bdb91b8e5d8bc4b86fa78a99a3531',
           'r':'a2cf21ca79cbd3771cacae38f7aac7034d8ea65455160a0a32de6c8af1cd55cc'}
    for name,sha in files.items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=sha:
            raise ValueError(name)
    s=Path('c.C').read_text()
    def replace(a,b):
        nonlocal s
        if s.count(a)!=1: raise ValueError(a)
        s=s.replace(a,b)
    replace('b E(b c){b k=x+', 'b E(b c){++decisions;b k=x+')
    replace('for(int k=4;k--;)t.L();for(auto&t:r)',r'''for(int k=4;k--;)t.L();
    auto report=[](const char*name){
        struct rusage u;
        getrusage(RUSAGE_SELF,&u);
        fprintf(stderr,"charge %s %ld %llu %.6f %.6f %ld\n",name,ftell(t.c),decisions,
                double(clock())/CLOCKS_PER_SEC,omp_get_wtime(),u.ru_maxrss);
    };
    report("init");for(auto&t:r)''')
    replace('if(h==12&&l==200){x.J(o);','if(h==12&&l==200){report("samples");x.J(o);')
    replace('if(h<4)f.J(h,c,e);','report("primary");if(h<4)f.J(h,c,e);')
    replace('fclose(d))return 1;', 'fclose(d))return 1;report(t.q);')
    with Path('trace.C').open('x') as f:
        f.write('#include <omp.h>\n#include <sys/resource.h>\nstatic unsigned long long decisions;\n'+s)
    with Path('trace.sh').open('x') as f:
        f.write(Path('r').read_text().replace('g++ c.C','g++ trace.C'))
if __name__=='__main__':
    instrument()
