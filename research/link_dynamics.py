"""Link one selected x86 stream against the independent stream_attack checkpoint."""
import hashlib,sys,shutil
from pathlib import Path

def emit(desc):
    if not 1<=desc[0]<=4 or len(desc)!=1+4*desc[0]:
        raise ValueError('program length')
    declarations='static unsigned past;\n'
    predict='unsigned hq=post.forecast(pr)*2+1,hbin=hq>>11;int sum=1048576;\n'
    learn='past=past*2+y;\n'
    sizes=[2048,32768,8192,65536,32768,65536,16384,8192]
    addresses=['(past&255)*8+i','(past&4095)*8+i','(past&255)*32+hbin',
               'past&65535','(fnu+16*i)*32+hbin','fnu*4096+(past&4095)',
               'fnu*16+i*256','(past&31)*256+fnu*8+i']
    for j in range(desc[0]):
        k,a,b,d=desc[1+4*j:5+4*j]
        declarations+=f'static int bank{j}[{sizes[k]}];\n'
        predict+=f'int &v{j}=bank{j}[{addresses[k]}];sum+=v{j};\n'
        learn+=f'''{{int c=hq<32768?32768-hq:hq-32768;
        int rt=({a}*(32768-c)+{b}*c+16384)>>15;
        int val=v{j}+rt*(y*65536-int(pred))/256-{d}*v{j}/4096;
        v{j}=val < -524288?-524288:min(524288,val);}}\n'''
    predict+='''unsigned long long ha=hq*1ULL*(sum<524288?524288:min(sum,2097152));
    unsigned long long hb=ha+(65536-hq)*1048576ULL;
    unsigned pred=(ha*65536+hb/2)/hb;
    if(!pred)pred=1;if(pred>=65536)pred=65535;
    U3 b=pred|1,mid='''
    return declarations,predict,learn

def link(checkpoint,reader,work,stream,side=None):
    sys.path.insert(0,str(checkpoint))
    import stream_attack as st,grammar
    dec=reader/'decoder.cpp'
    assert hashlib.sha256(dec.read_bytes()).hexdigest()=='67f45f715214cdef9be006a7e17e7d0f28e2412384f3de2d388a54caf8bcb920'
    desc=list(map(int,stream.name.strip('_').split('_')[1:]))
    decl,pred,learn=emit(desc) if desc else ('','U3 b=post.forecast(pr)*2+1,mid=','')
    main=stream.read_bytes()
    tail=(reader/'payload').read_bytes()
    wrap=tail[-23517:-18275]
    src=dec.read_text().replace('class Der{',decl+'class Der{').replace('U3 b=post.forecast(pr)*2+1,mid=',pred)
    src=src.replace('post.learn(y);',learn+'post.learn(y);').replace('packet+539607','packet+'+str(42581+len(main)))
    if side:
        wrap=side.read_bytes()
        src=src.replace('5242',str(len(wrap)))
        trigger='else rd(mt[i],mmt[i]),mmt[i]+=inc,b=10;'
        assert src.count(trigger)==1
        src=src.replace(trigger,trigger+"""
   if(mt[i]+mmt[i]>=512){
      mt[i]=(mt[i]+1)>>1;
      mmt[i]=(mmt[i]+1)>>1;
   }""")
    wd=work/'reader'
    wd.mkdir(parents=True)
    for name in ['packet.S','c','learned.inc']:shutil.copy(reader/name,wd/name)
    (wd/'decoder.cpp').write_text(src)
    flags='''-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2
    -fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib
    -ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables
    -fno-exceptions -fno-rtti -fno-pie -no-pie'''.split()
    st.r.s.backend().tool(wd,'g++','-I',wd,'-I',checkpoint,'-I',checkpoint/'../../core/sfx',
                          '-DPOLICY=0',*flags,'-c','decoder.cpp','-o','decoder.o')
    image,_=grammar.emit(wd,True,tail[:42581]+main+wrap+tail[-18275:])
    return st.package(work/'packed',image,main,wrap)
if __name__=='__main__':
    link(*(Path(a).resolve() for a in sys.argv[1:]))
