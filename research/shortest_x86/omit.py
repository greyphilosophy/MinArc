"""Compile pinned obj2 omission rules into both interval paths."""
from fork_search import HERE,inject,st,r,require,Path,json,subprocess,sys

def header(m):
    s=(HERE/'fork_short.h').read_text()
    if m&1:
        s=s.replace('while(d>=8){','''unsigned id=2;
    while(d>=4){
        if(d<8){
            unsigned j=0;
            while(obj[25879+8*j]<id)++j;
            unsigned end=j;
            while(end<450 && obj[25879+8*end]==id)++end;
            unsigned value=d<6?8*j:end-j;
            return (d&1)?value&255:value>>8;
        }
        ++id;''')
    return s

def skip(m,b,x,i):
    return (f'(({x})-39447u<245484-39447 && (({x})&1) && word({b}+({x})-3)==0x4ead && {i}>=5)' if m&2 else 'false')

def edit(src,m):
    s=r.once(inject(src,3),(HERE/'fork_short.h').read_text(),header(m))
    return r.once(s,'else if(x<=mid)++y,z=mid;',f"""else if{('('+skip(m,'(output+1991901)','dst-1991901u','i')+')')}y=i==6;
else if(x<=mid)++y,z=mid;""")

def trial(w,old,m):
    t=r.clock()
    s=(HERE/'fork_stream.cpp').read_text().replace('#include "fork_jump.h"',header(m))
    s=s.replace('if(pred<0)ac.add',f'''if(n>=first && pred<0 && {skip(m,'obj','(n-first)/8','(n%8)')}){{
            if(s.y!=((n%8)==6))return 6;
            skipped++;
        }}else if(pred<0)ac.add''')
    s=s.replace('unsigned y=p<0?',f"unsigned y=n>=first && p<0 && {skip(m,'obj','(n-first)/8','(n%8)')} ? (n%8==6) : p<0?")
    s=s.replace('360*16','360*16+'+str(416*(m&1)+23910*(m>>1)))
    (w/'enc.cpp').write_text(s)
    subprocess.run(['g++','-O3','-DJUMPS','-I',HERE,'-I',(w/'forecast').resolve().parent,'enc.cpp','-o','enc'],cwd=w,check=True)
    with (w/'forecast').open('rb') as f:
        subprocess.run(['./enc'],stdin=f,cwd=w,check=True)
    data=(w/'mapstream').read_bytes()
    side=(w/'wrap').read_bytes()
    inner=st.decoder(w/f'd{m}',old,data,side,False,lambda s:edit(s,m))
    row=st.package(w/f'p{m}',inner,data,side)
    row.update(mask=m,stage=r.elapsed(t))
    print(row,flush=True)
    return row

def replay(cache,cal):
    t=r.clock()
    b=subprocess.check_output([cache/'jump/check3/image'])
    require(b==dict(r.cases(cal))['calgary-solid'])
    return dict(stage=r.elapsed(t),size=len(b),sha=r.digest(b))

def run(w,cache,old,cal):
    t=r.clock()
    w.mkdir()
    for n in ['forecast','wrap']:(w/n).symlink_to(cache/n)
    rows=[trial(w,old,m) for m in [1,2,3]]
    base=json.loads((HERE/'fork.json').read_text())['linked'][3]
    require(r.digest((cache/'jump/packed3/packed').read_bytes())==base['sha'])
    require(min(x['total'] for x in rows)>=base['total'])  # regression for pinned build
    (w/'report.json').write_text(json.dumps(dict(rows=rows,winner=min([base]+rows,key=lambda x:x['total']),run=r.elapsed(t),cached=replay(cache,cal)),indent=2)+'\n')
if __name__=='__main__':run(*(Path(p).resolve() for p in sys.argv[1:]))
