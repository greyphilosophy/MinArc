"""Full Calgary operand ablations. Pass a fresh directory, fork cache, b0 and corpus."""
from fork_search import HERE,inject,st,r,require,Path,json,subprocess,sys

def edit(src,m,k):
    h='#define MASK %d\n#define STRENGTH %d\n'%(m,k)+(HERE/'rebase.h').read_text()
    src=r.once(inject(src,3),'class Der{',h+'\nclass Der{')
    return r.once(src,',mid=q+((unsigned long long)(z-q)*b>>16);',
        ';b=adjust(output+1991901,dst-1991901u,i,b>>1)*2+1;U3 mid=q+((unsigned long long)(z-q)*b>>16);')

def run(w,cache,old,cal):
    start=r.clock()
    w.mkdir()
    for name in ['forecast','wrap']:
        (w/name).symlink_to(cache/name)
    side=(w/'wrap').read_bytes()
    src=(HERE/'fork_stream.cpp').read_text().replace('fork_jump.h','fork_short.h"\n#include "rebase.h').replace(
        'obj[off]=','s.p=trace[n].p=adjust(obj,off,n%8,s.p);obj[off]=')
    (w/'enc.cpp').write_text(src)
    rows=[]
    for m in [1,2]:
        t=r.clock()
        costs=[]
        for k in ([3,5,7] if m==2 else [0,1,2,3]):
            subprocess.run(['g++','-O3','-DJUMPS',f'-DMASK={m}',f'-DSTRENGTH={k}','-I',HERE,'-I',(cache/'forecast').resolve().parent,'enc.cpp','-o','enc'],cwd=w,check=True)
            with (w/'forecast').open('rb') as f:
                subprocess.run(['./enc'],stdin=f,cwd=w,check=True)
            data=(w/'mapstream').read_bytes()
            costs.append((len(data),k,data))
        _,k,data=min(costs)
        inner=st.decoder(w/f'd{m}',old,data,side,False,lambda s:edit(s,m,k))
        row=st.package(w/f'p{m}',inner,data,side)
        row.update(mask=m,shift=k,screen=[v[:2] for v in costs],stage=r.elapsed(t))
        rows.append(row)
        print(row,flush=True)
        (w/'rows.json').write_text(json.dumps(rows,indent=2))
    best=min(rows,key=lambda v:v['total'])

    proof=json.loads((HERE/'fork.json').read_text())
    require(r.digest((cache/'jump/packed3/packed').read_bytes())==proof['linked'][3]['sha'])
    (w/'report.json').write_text(json.dumps(dict(rows=rows,run=r.elapsed(start),winner=min([best,proof["linked"][3]],key=lambda v:v["total"])),indent=2)+'\n')
if __name__=='__main__':
    run(*(Path(p).resolve() for p in sys.argv[1:]))
