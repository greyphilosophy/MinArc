"""Reprice Calgary main, object and line-break streams from cached causal decisions."""
from pathlib import Path
import subprocess, json, struct, sys
import adaptive as a, shared as sh
from adaptive import HERE,r,boot

def require(cond):
    if not cond: raise ValueError('stream evidence mismatch')

def trace(w,code,inner):
    require(r.digest(code.encode())=='6b127af84a38014ac9b39b013e17e2e16a89a4a6e754f29e139425b76610fa35')
    require(r.digest(inner)==a.INNER)
    (w/'side').write_bytes(inner[-23977:-18275])
    prefix="""#include <cstdio>
#include <cstring>
#include <cctype>
#include <algorithm>
using namespace std;
using U3=unsigned; using U8=unsigned char;
int tf,fnu,dst;
U8 output[3141622];
#define putc(c,w) (output[dst++]=(c))
struct Der{
int dec(){
    U8 c=0;
    for(int i=0;i<8;i++){
        unsigned short row[16];
        if(fread(row,32,1,stdin)!=1 || (row[6]>>8)!=fnu)abort();
        c=c*2+(row[0]&1);
    }
    if(tf&&(c-43&235)==0)c^=16;
    return c;
}
};
"""
    body=code[code.index('char *dx['):code.index('#define INPUTS 16')]+code[code.index('void rd(U3'):code.index('using Init =')]
    body=r.once(body,'if(k/(r/=(mt[i]+mmt[i]))<mt[i])','''bool wrap=k/(r/=(mt[i]+mmt[i]))>=unsigned(mt[i]);
unsigned ev[6]={unsigned(fnu),unsigned(ff-le),lc,c,unsigned(dst),unsigned(wrap)};
fwrite(ev,4,6,events);
if(!wrap)''')
    body=r.once(body,'if(et==0)et=2-(k/(r/=2)<1),rd(et-1,1);','''if(et==0){et=2-(k/(r/=2)<1);rd(et-1,1);
ev[1]=~0u;ev[5]=et-1;fwrite(ev,4,6,events);}''')
    loop=code[code.index('    char *q=words0;'):code.index('  for (Z i = 0; i < sizeof output;)')]
    loop=r.once(loop,'auto bbStart=packet+539607;memcpy(bb,bbStart,5702);','''if(fread(bb,1,5702,fopen("side","rb"))!=5702)return 9;
    for(int j=0;j<5;j++)k=k*256+bb[sp++];''')
    loop=loop[:loop.index('cursor=42581;')]+'''Der e;
    for(auto &row:table){
      if(fnu>=12)break;
      dst=row[1];
      '''+loop[loop.index('U3 of=row'):].replace('zf=1,m.init();','{}')
    src=prefix+'FILE *events;\n'+body+'int main(){events=fopen("events","wb");if(fread(bb,1,4,stdin)!=4)return 1;\n'+loop+'''
    if(getchar()!=EOF || sp!=5702)return 8;
    fwrite(output,1,sizeof output,stdout);
}
'''
    (w/'capture.cpp').write_text(src)
    subprocess.run(['g++','-O1','capture.cpp','-o','capture'],cwd=w,check=True)

def capture(w,cal,signals):
    target=bytearray(dict(r.cases(cal))['calgary-solid'])
    for file,off in [('geo',1490888),('pic',2374075)]:
        n=(cal/file).stat().st_size
        target[off:off+n]=bytes(n)
    with signals.open('rb') as f:
        data=subprocess.check_output(['./capture'],cwd=w,stdin=f)
    require(data==target)
    print('verified',r.digest(data),flush=True)

def side_encode(w,cal,widths=None,step=13):
    target=dict(r.cases(cal))['calgary-solid']
    starts=[111261,880032,2238715,2291876,1593288]
    low=0
    span=0xffffffff
    out=bytearray()
    prev=-1
    for f,l,p,c,d,y in struct.iter_unpack('<6I',(w/'events').read_bytes()):
        if l==0xffffffff:
            require(y==1)
            continue
        if f!=prev:
            prev=f
            counts=[[1,1] for _ in range(2048)]
        col=min(d-starts[f],d-1-target.rfind(b'\n',max(starts[f],d-200),d))
        word=0
        while d+1+word<len(target) and target[d+1+word]>32:word+=1
        require(target[d+1]==c and target[d]==(10 if y else 32))
        key=2*((p-97)//3)+(c<97) if f<2 else 0
        idx=min(100,col+word*(3 if not f else 2 if f==1 else 4)//4)//(2 if not f else 5 if f==1 else 3)*32+key
        if widths is not None and f==0:
            # Earlier breaks are available. The next word is visible because
            # every undecided marker is also a word boundary.
            left=sum(widths[b] for b in target[d-col:d])
            right=sum(widths[b] for b in target[d+1:d+1+word])
            idx=min(63,(left+right*3//4)//step)*32+key
        cnt=counts[idx]
        span//=sum(cnt)
        low+=cnt[0]*span*y
        span*=cnt[y]
        require(span>0)
        cnt[y]+=2 if f==1 else 5
        if low>>32:
            j=len(out)-1
            while out[j]==255:
                out[j]=0
                j-=1
            out[j]+=1
            low&=0xffffffff
        while span<1<<24:
            out.append(low>>24)
            low=(low<<8)&0xffffffff
            span<<=8
    data=b'\0'+out+low.to_bytes(4,'big')
    (w/'wrap').write_bytes(data)
    return data

def line_reader(src,n):
    # Only files 0..4 use wrapped text, all 7-bit ASCII with LF endings.
    # Mark eligible spaces until the next word has been materialized.
    src=src.replace('5702',str(n)).replace('mt[256],mmt[256]','mt[2048],mmt[2048]')
    src=src[:src.index('if(pf&1){',src.index('void hp'))]+src[src.index('U3 i=c;',src.index('void hp')):]
    src=src[:src.index('int i=min(ff-le')]+'''bc=128+((lc-97)/3)*2+(c<97);
}
}
'''+src[src.index('++ff,putc(bc,wf);'):]
    return r.once(src,'hp(EOF);','''hp(EOF);
if(fnu<5){
 for(int j=0;j<2048;j++)mt[j]=mmt[j]=1;
 int col=0;
 for(int j=row[1];j<dst;j++){
  U8 &b=output[j];
  if(b>=128){
   int w=0;
   while(j+w+1<dst && U8(output[j+w+1]-33)<95)w++;
   int i=min(100,col+w*(!fnu?3:fnu==1?2:4)/4)/(!fnu?2:fnu==1?5:3)*32+(fnu<2?b-128:0);
   int inc=fnu==1?2:5;
   if(k/(r/=(mt[i]+mmt[i]))<mt[i])
     rd(0,mt[i]),mt[i]+=inc,b=32;
   else rd(mt[i],mmt[i]),mmt[i]+=inc,b=10;
  }
  col=b==10?0:col+1;
 }
}''')

def decoder(w,old,main,wrap,fast=False,edit=lambda s:s):
    import grammar
    tool=r.s.backend().tool
    base=(old/'image').read_bytes()
    require(r.digest(base)==a.INNER)
    src=line_reader((old/'decoder.cpp').read_text(),len(wrap))
    src=src.replace('packet+539607','packet+'+str(42581+len(main)))
    src=edit(src)
    w.mkdir()
    for n in ['c','learned.inc','packet.S']:(w/n).write_bytes((old/n).read_bytes())
    if fast:
        src=r.once(src,'class Der{','extern "C" const U8 trace[];unsigned ti;\nclass Der{')
        src=r.once(src,'U3 b=post.forecast(pr)*2+1','U3 b=(trace[ti]+trace[ti+1]*256)*2+1')
        src=r.once(src,'post.learn(y);pru();','if(ti>=72089984 || trace[ti+2]!=fnu || trace[ti+3]!=y)exit(17);ti+=4;')
        src=r.once(src,'  for (Z i = 0; i < sizeof output;)','if(ti!=72089984 || sp!='+str(len(wrap))+')exit(18);\n  for (Z i = 0; i < sizeof output;)')
        with (w/'packet.S').open('a') as f:
            f.write('.section .rodata,"a"\n.global trace\ntrace:\n.incbin "../forecast"\n')
    (w/'decoder.cpp').write_text(src)
    flags=('-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 '
           '-fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib '
           '-ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables '
           '-fno-exceptions -fno-rtti -fno-pie -no-pie').split()
    tool(w,'g++','-I',w,'-I',HERE,'-I',HERE/'../../core/sfx','-DPOLICY=0',*flags,
         '-c','decoder.cpp','-o','decoder.o')
    packet=base[24680:24680+42581]+main+wrap+base[-18275:]
    image,_=grammar.emit(w,True,packet)
    require(image.endswith(packet))
    return image

def package(w,inner,main,side):
    start=r.clock()
    tool=r.s.backend().tool
    w.mkdir()
    tail=37781+len(main)+len(side)+18275
    n=len(inner)-tail
    cut=n-4800
    sh.host(w)
    src=(w/'prefix.c').read_text().replace('24680',str(cut))
    (w/'prefix.c').write_text(src)
    tool(w,'gcc','-O3','-ffp-contract=off','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK',
         f'-DLENGTH={n}','host.c','-o','encode')
    best=min(json.loads((HERE/'shared.json').read_text())['rows'],key=lambda row:row['total'])
    digits=bytes.fromhex(best['digits'])
    mode=best['mode']
    stream,position=sh.encode(w,r.normalize(inner[:cut])+inner[cut:n],mode[:4],boot.expand(digits))
    source=sh.source(mode).replace('mov edx,558784',f'mov edx,{tail}')
    (w/'code.S').write_text(source)
    (w/'payload').write_bytes(stream+inner[n:])
    (w/'digits').write_bytes(digits)
    tool(w,'gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,loader.ld',
        f'-DLENGTH={n}',f'-DFILTER_SIZE={cut}',f'-DNDIGITS={len(digits)}',
        f'-DPACKED={len(stream)}','-DSMALL','code.S','-o','packed')
    r.s.backend().strip_sections(w/'packed')
    image=(w/'packed').read_bytes()
    require(image.endswith(digits+stream+inner[n:]) and inner.endswith(main+side+inner[-18275:]))
    require(subprocess.check_output(['./observe'],cwd=w,timeout=120)==inner)
    row=dict(sha=r.digest(image),inner=r.digest(inner),total=len(image),loader=len(image)-len(stream)-tail,
        packed=len(stream),main=len(main),side=len(side),geo=37781,pic=18275,cost=r.elapsed(start))
    (w/'receipt.json').write_text(json.dumps(row))
    print(row,flush=True)
    return row

def calibrated(src,mode):
    require(mode in (3,7))
    other='''else {
        if(m>=32 && m<64)t+=m>>3;
        if(m>=8192)t+=(16384-m)>>5;
    }''' if mode==7 else ''
    return r.once(src,'U3 b=post.forecast(pr)*2+1,mid=', '''U3 v=post.forecast(pr),m=v>=16384?32767-v:v,t=m;
    if(fnu<10){
        if(m<=3 && m)t--;
        if(m>=16 && m<128)t+=m>>3;
    }'''+other+'''
    U3 b=(v>=16384?32767-t:t)*2+1,mid=''')

def alternative(w,old,mode):
    start=r.clock()
    main=(w/f'main{mode}').read_bytes()
    side=(w/'wrap').read_bytes()
    image=decoder(w/f'reader{mode}',old,main,side,False,lambda src:calibrated(src,mode))
    row=package(w/f'packed{mode}',image,main,side)
    row['full_cost']=r.elapsed(start)
    (w/f'packed{mode}/full.json').write_text(json.dumps(row))

def forecasts(w,cache):
    # Reuse the arithmetic helpers and immutable capture from adaptive.py.
    import hashlib
    for name,sha in [('signals','c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b'),
                     ('levels','38ccad621d98dc275826ac2b9ead14cfb58625bfd6eed5af7d4c2956e1cddd8a')]:
        with (cache/name).open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==sha)
    (w/'levels').symlink_to(cache/'levels')
    with (w/'input').open('wb') as dest:
        import shutil
        dest.write((w/'side').read_bytes()[:4])
        with (cache/'signals').open('rb') as f:shutil.copyfileobj(f,dest)
    x,y=[(HERE/'pasqda'/n).read_text().split('#ifndef MINARC_CODER_ONLY')[0]
         for n in ('recode.cpp','validate.cpp')]
    x=r.once(r.once(x,'p>4095','p>32767'),'>>13','>>16')
    y=y.replace('8192','65536').replace('p>=4096','p>=32768')
    (w/'interval.h').write_text(x+y)
    src=r.once((HERE/'adaptive_encode.cpp').read_text(),'ac.add(p,y);',
       'putchar(p&255);putchar(p>>8);putchar(batch[j][6]>>8);putchar(y);ac.add(p,y);')
    (w/'cache.cpp').write_text(src)
    subprocess.run(['g++','-O3','-ffp-contract=off','-DPOLICY=0','-I',HERE,'cache.cpp','-o','cache'],cwd=w,check=True)
    with (w/'input').open('rb') as f,(w/'forecast').open('wb') as out:
        subprocess.run(['./cache'],cwd=w,stdin=f,stdout=out,check=True)
    require(r.digest((w/'forecast').read_bytes())=='27c5abe94d560253e68dff5ee5fb05c9417c68e643a57085fc272de797ff4da1')

def run(w,old,cache,cal):
    start=r.clock()
    w.mkdir()
    base=(old/'image').read_bytes()
    trace(w,(old/'decoder.cpp').read_text(),base)
    forecasts(w,cache)
    main=(w/'main').read_bytes()
    require(main==base[67261:-23977])
    capture(w,cal,w/'input')
    target=dict(r.cases(cal))['calgary-solid']
    side=side_encode(w,cal)
    require(len(side)==5242)
    for name,output,raw in [('line_screen','prices',target),('stream_calibrate','calibration',(w/'forecast').read_bytes())]:
        subprocess.run(['g++','-I',w,'-O3',HERE/(name+'.cpp'),'-o',name],cwd=w,check=True)
        (w/output).write_bytes(subprocess.check_output(['./'+name],cwd=w,input=raw))
    require((w/'main0').read_bytes()==main)
    image=decoder(w/'reader',old,main,side)
    package(w/'packed',image,main,side)
    for mode in [3,7]:alternative(w,old,mode)
    decoder(w/'check',old,main,side,True)
    require(subprocess.check_output(['./image'],cwd=w/'check')==target)
    print('full cached replay',r.digest(target),r.elapsed(start))

if __name__=='__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))

def audit(d):
    require(d['replay']['sha']==json.loads((HERE/'adaptive_reference.json').read_text())['output'])
    require(d['replay']['bytes']==3141622)
    require(len(d['screen'])==8 and all(len(row)==14 and row[0]==j and row[1]==0
        and sorted(row[1:])==row[1:] for j,row in enumerate(d['screen'])))
    require(len(d['linked'])==3)
    for row,mode in zip(d['linked'],(0,3,7)):
        require(row['main']==d['screen'][mode][-1] and row['side']==5242)
        require(row['loader']==1102 and row['geo']==37781 and row['pic']==18275)
        require(row['total']==sum(row[n] for n in ('loader','packed','main','side','geo','pic')))
    require(d['linked'][0]['sha']==d['replay']['candidate'])
    return min(572622,*(row['total'] for row in d['linked']))
