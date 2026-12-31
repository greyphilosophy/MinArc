"""Cross the independent 5242-byte line-break stream with all retained forecasts."""
from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess as sp
import tempfile
from pathlib import Path
from ..search import clock,elapsed,sha,write,require
from ..model import parse_masks,encode_masks
from ..stream.build import compile_reader,reader_source
from ..stream.plan import change,X
from .packing import normalized,make_packer,pack,assemble
from . import route,screen
from .screen import read
from .outer import revise

BASE='dd49b16b955e472518053e28d5cc49b832bb0b8bdf0645bb8392259dad81946b'
INNER='b37b2e97e3e8d4fb24fe36fb983127561731475d98620b2fa0074e1794ba1c60'
SIDE='d72106d549e4c26aaa108c3f23816434b4d2cbe5f1b60f77d1e5a5258072c9df'

def line_reader(src,n):
    # Only files 0..4 use wrapped text, all 7-bit ASCII with LF endings.
    # Mark eligible spaces until the next word has been materialized.
    src=src.replace('5702',str(n)).replace('mt[256],mmt[256]','mt[2048],mmt[2048]')
    src=src[:src.index('if(pf&1){',src.index('void hp'))]+src[src.index('U3 i=c;',src.index('void hp')):]
    src=src[:src.index('int i=min(ff-le')]+'''bc=128+((lc-97)/3)*2+(c<97);
}
}
'''+src[src.index('++ff,putc(bc,wf);'):]
    return change(src,'hp(EOF);','''hp(EOF);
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

def side_data(out,path):
    b=path.read_bytes()
    require(len(b)==572220 and sha(b)==BASE,'line checkpoint')
    side=b[-23517:-18275]
    require(sha(side)==SIDE and b[998:1102]==route.DIGITS,'line data')
    inner=(out/'inner').read_bytes()
    require(sha(inner)==screen.INNER and b[-18275:]==inner[-18275:],'picture')
    return b,side,inner

def build(out,reader,inputs,edits,i,options=(4,5)):
    original,side,control=inputs
    source,table=reader
    src=out/f's{i}'
    stream=(src/'main').read_bytes()
    model=(src/'expert.h').read_text()
    receipt=read(src/'receipt.json')
    require(receipt['stream']==sha(stream) and receipt['model']==sha(model.encode()),'line inputs')
    payload=control[24680:24680+42581]+stream+side+control[-18275:]
    d=out/f'l{i}'
    d.mkdir()
    code=line_reader(reader_source(source,len(stream),15,True),len(side))
    inner=compile_reader(d,payload,code,model,table)
    if i==0:
        require(sha(inner)==INNER and original[13896:]==payload[4800:],'line control')
        raw=out/'b192'
        raw.mkdir()
        (raw/'candidate.run').write_bytes(original)
        reference=dict(id=192,stream=sha(stream),front=len(inner)-len(payload),main=len(stream),
                       packed=12794,digits=104,total=len(original),inner=sha(inner),sha=BASE)
        write(raw/'row.json',reference)
    front=len(inner)-len(payload)
    data=normalized(inner,front)
    make_packer(d,front+4800,routed=True)
    answer=[]
    for k in options:
        require(k in (4,5),'line wrapper')
        j=k*32+i
        folder=out/f'b{j}'
        folder.mkdir()
        masks=revise(parse_masks(route.DIGITS),edits if k==5 else [])
        packet=pack(d/'pack',masks,data)
        actual=assemble(folder,inner,front,encode_masks(masks),packet,routed=True)
        # assemble assumes the original 5702-byte side stream when reporting main.
        require(actual['main']+460==len(stream),'line size')
        actual['main']=len(stream)
        row=dict(id=j,stream=sha(stream),**actual)
        write(folder/'row.json',row)
        answer.append(row)
        print('line',j,row['total'],flush=True)
    return answer

def batch(out,reader,path,edits,jobs):
    start=clock()
    inputs=side_data(out,path)
    def task(i):
        return build(out,reader,inputs,edits,i)
    order=[0,4,1,5]+[i for i in range(32) if i not in (0,4,1,5)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=sorted((r for pair in pool.map(task,order) for r in pair),key=lambda r:r['id'])
    rows.append(read(out/'b192'/'row.json'))
    result=dict(rows=rows,jobs=jobs,control=BASE,side=SIDE,time=elapsed(start))
    write(out/'lines.json',result)
    return result

def readback(out,side,i):
    # The interval reader may consume four bytes of the following stream.
    # Recompute all predictions and test the new suffix as well.
    d=out/f'v{i}'
    d.mkdir()
    src=out/f's{i}'
    inner=out/f'l{i}'
    model=(inner/'expert.h').read_bytes()
    require(model==(src/'expert.h').read_bytes(),'same model')
    (d/'expert.h').write_bytes(model)
    (d/'side.bin').write_bytes(side)
    (d/'levels').symlink_to(out/'levels')
    (d/'main').symlink_to(src/'main')
    (d/'arithmetic.h').symlink_to(out/'arithmetic.h')
    bench=change((screen.HERE/'bench.cpp').read_text(),'int pass=0;','int pass=1;')
    (d/'check.cpp').write_text(bench)
    sp.run(['g++',*screen.FLAGS,'-I.','check.cpp','-o','check'],check=True,cwd=d)
    with (out/'signals').open('rb') as f:
        sp.run(['./check','full','alt'],cwd=d,stdin=f,stdout=sp.DEVNULL,check=True)
    print('checked line stream',i,flush=True)
    return dict(id=i,model=sha(model),stream=sha((d/'main').read_bytes()),
                side=sha(side),decisions=screen.N,readback=True)

def verify_streams(out,path,jobs):
    t=clock()
    _,side,_=side_data(out,path)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=list(pool.map(lambda i:readback(out,side,i),range(32)))
    result=dict(rows=rows,jobs=jobs,time=elapsed(t))
    write(out/'line_streams.json',result)
    return result

def verify_loaders(out):
    t=clock()
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        sp.run(['gcc','-O2',X/'handoff.c','-o','inspect'],cwd=d,check=True)
        for r in read(out/'lines.json')['rows']:
            i=r['id']
            elf=(out/f'b{i}'/'candidate.run').read_bytes()
            require(sha(elf)==r['sha'] and len(elf)==r['total'],'line binary')
            (d/'packed').write_bytes(elf)
            (d/'packed').chmod(0o700)
            inner=sp.check_output(['./inspect'],cwd=d,stdin=sp.DEVNULL,env={})
            require(sha(inner)==r['inner'] and inner==(out/f'l{i%32}'/'inner').read_bytes(),
                    'line handoff')
            rows.append(dict(id=i,sha=sha(elf),inner=sha(inner)))
    result=dict(rows=rows,time=elapsed(t))
    write(out/'line_handoffs.json',result)
    return result
