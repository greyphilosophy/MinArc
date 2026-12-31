"""Calgary-specific widths estimated from the existing line-break trace."""
import json,subprocess,sys
from pathlib import Path
import stream_attack as st
from stream_attack import r,require,HERE

def fit(events,target):
    import numpy as np
    rows=np.frombuffer(events,dtype='<u4').reshape(-1,6)
    widths=[]
    for _,_,_,_,pos,_ in rows[(rows[:,0]==0)&(rows[:,1]<200)&(rows[:,5]==1)]:
        d=int(pos)
        start=max(111261,target.rfind(b'\n',max(111261,d-128),d)+1)
        k=d+1
        while target[k]>32:k+=1
        if d-start+.72*(k-d-1)<=42:continue
        def freq(s):
            return np.bincount(np.frombuffer(s,dtype=np.uint8),minlength=128)
        widths.append(freq(target[start:d])+.72*freq(target[d+1:k]))
    A=np.asarray(widths,dtype=np.float32).astype(float)
    for _ in range(5):
        w=np.linalg.solve(A.T@A+10*np.eye(128),A.T@np.full(len(A),520)+100)
        e=A@w-520
        A=A[abs(e)<np.std(e)*2.5]
    return np.clip(np.rint(w),1,26).astype(int).tolist()

def reader(code,widths,step):
    require(len(widths)==128 and min(widths)>0 and max(widths)<=26 and step>0)
    table=','.join(map(str,widths))
    code=r.once(code,' int col=0;',f''' static const U8 widths[]={{{table}}};
 int col=0;''')
    code=r.once(code,'   int w=0;','   int w=0,actual=0;')
    code=r.once(code,'<95)w++;','<95){actual+=widths[output[j+w+1]];w++;}')
    code=r.once(code,'min(100,col+w*(!fnu?3:fnu==1?2:4)/4)/(!fnu?2:fnu==1?5:3)',
        f'(!fnu?min(63,(col+actual*3/4)/{step}):min(100,col+w*(fnu==1?2:4)/4)/(fnu==1?5:3))')
    return r.once(code,'col=b==10?0:col+1;', 'col=b==10?0:col+(fnu?1:widths[b]);')

def prepare(w,prior,cal):
    start=r.clock()
    w.mkdir()
    for name,sha in [('events','b08b0d967cb7df31f71ab0140ab5755e7aecd02bda3d1c8ed01ec3a9e7db9e1b'),
                     ('forecast','27c5abe94d560253e68dff5ee5fb05c9417c68e643a57085fc272de797ff4da1'),
                     ('main','f532345d8038e2c8f9375c9586c19fe4eab0a869de5d12b76dd5f0d76be44d9c')]:
        require(r.digest((prior/name).read_bytes())==sha)
        (w/name).symlink_to((prior/name).resolve())
    target=dict(r.cases(cal))['calgary-solid']
    widths=fit((w/'events').read_bytes(),target)
    side=st.side_encode(w,cal,widths)
    d=dict(widths=widths,side=len(side),setup=r.elapsed(start))
    (w/'setup.json').write_text(json.dumps(d))
    print(d,flush=True)

def trial(w,old,cal,fast):
    start=r.clock()
    widths=json.loads((w/'setup.json').read_text())['widths']
    main=(w/'main').read_bytes()
    side=(w/'wrap').read_bytes()
    inner=st.decoder(w/('check' if fast else 'reader'),old,main,side,fast,lambda src:reader(src,widths,13))
    if fast:
        data=subprocess.check_output(['./image'],cwd=w/'check')
        require(data==dict(r.cases(cal))['calgary-solid'])
        row=dict(bytes=len(data),sha=r.digest(data),cached=True)
    else:
        row=st.package(w/'pack',inner,main,side)
    row['stage']=r.elapsed(start)
    (w/('replay.json' if fast else 'link.json')).write_text(json.dumps(row))
    print(row,flush=True)

def with_lanes(code,n,prior):
    code=r.once(code,'class Der{',f'''#include "obj_lanes.h"
static Lanes<{n},{prior}> lanes;
class Der{{''')
    code=r.once(code,'U3 b=post.forecast(pr)*2+1,mid=', '''U3 v=post.forecast(pr);
if(fnu==11)v=lanes.forecast(v);
U3 b=v*2+1,mid=''')
    return r.once(code,'post.learn(y);pru();','if(fnu==11)lanes.learn(y);post.learn(y);pru();')

def link_lanes(w,old,n,prior):
    start=r.clock()
    a=w/'a'
    widths=json.loads((a/'setup.json').read_text())['widths']
    main=(w/f'm{n}_{prior}').read_bytes()
    side=(a/'wrap').read_bytes()
    inner=st.decoder(w/f'reader{n}_{prior}',old,main,side,False,
                     lambda src:with_lanes(reader(src,widths,13),n,prior))
    row=st.package(w/f'pack{n}_{prior}',inner,main,side)
    row.update(n=n,prior=prior,stage=r.elapsed(start))
    (w/f'lane{n}_{prior}.json').write_text(json.dumps(row))
    print(row,flush=True)

def bank_header(bank=None,shift=0):
    s=(HERE/'adaptive_expert.h').read_text()
    if bank is None:
        rule='if(file==11 && bank>=0) idx[bank]=19000+((cursorPPM&15)*256)+((hist>>shift)&255);'
    else:
        require(bank in (8,9,14,15) and shift in (0,24))
        rule=f'if(file==11)idx[{bank}]=19000+(((pos&1)*8+bpos)*256)+((hist>>{shift})&255);'
    return r.once(s,'        float base=stretchOdds(p);','        '+rule+'\n        float base=stretchOdds(p);')

def link_bank(w,old):
    start=r.clock()
    bank,shift,length=min([list(map(int,row.split())) for row in (w/'banks').read_text().splitlines()][1:],key=lambda x:x[2])
    widths=json.loads((w/'setup.json').read_text())['widths']
    main=(w/f'bank{bank}_{shift}').read_bytes()
    require(len(main)==length)
    side=(w/'wrap').read_bytes()
    def emit(code):
        return r.once(reader(code,widths,13),'#include "adaptive_expert.h"',bank_header(bank,shift))
    inner=st.decoder(w/'reuse',old,main,side,False,emit)
    row=st.package(w/'reuse_pack',inner,main,side)
    row.update(bank=bank,shift=shift,stage=r.elapsed(start))
    (w/'reuse.json').write_text(json.dumps(row))

def read_rows(path,cast=int):
    return [list(map(cast,row.split())) for row in path.read_text().splitlines()]

def report(w):
    a=w/'a'
    load=lambda file:json.loads(file.read_text())
    return dict(setup=load(a/'setup.json'),grid=read_rows(w/'gridlog'),
                text=read_rows(w/'textlog',float),objects=read_rows(w/'objlog',float),
                lanes=read_rows(w/'lanes'),banks=read_rows(a/'banks'),
                linked=[load(x) for x in (a/'link.json',w/'lane1_16.json',
                        w/'lane4_64.json',a/'reuse.json')],replay=load(a/'replay.json'))

def audit(d):
    widths=d['setup']['widths']
    require(len(widths)==128 and all(1<=v<=26 for v in widths))
    require(len(d['grid'])==189 and min(d['grid'])==[1870,1,13,3,5])
    require(len(d['text'])==23 and len(d['objects'])==37)
    require(len(d['banks'])==9 and len(d['lanes'])==11)
    require(d['banks'][0]==[-1,0,497026])
    rows=d['linked']
    require(len(rows)==4)
    for row in rows:
        require(row['total']==sum(row[k] for k in ('packed','loader','main','side','geo','pic')))
        require((row['side'],row['loader'],row['geo'],row['pic'])==(4628,1102,37781,18275))
    for row in rows[1:3]:
        require([row['n'],row['prior'],row['main']] in d['lanes'])
    require([rows[3]['bank'],rows[3]['shift'],rows[3]['main']]==min(d['banks'],key=lambda x:x[2]))
    require(rows[0]['main']==497026 and rows[0]['sha']=='38a1b2ea7f98308fe85ba6093df7c6588c5edb0440270d122efbf208c02a545e')
    require(d['replay']['bytes']==3141622 and d['replay']['cached'] and
            d['replay']['sha']==json.loads((HERE/'adaptive_reference.json').read_text())['output'])
    require(rows[0]['total']==min(row['total'] for row in rows))
    return rows[0]['total']

def search(w,prior,old,cal):
    start=r.clock()
    w.mkdir()
    a=w/'a'
    prepare(a,prior,cal)
    (w/'widths').write_bytes(bytes(json.loads((a/'setup.json').read_text())['widths']))
    (w/'events').symlink_to(prior/'events')
    (a/'levels').symlink_to(prior/'levels')
    (a/'bank_expert.h').write_text(bank_header())
    def screen(source,out,work=w,flags=(),signal=False,target=None):
        exe=work/source
        subprocess.run(['g++','-O3','-ffp-contract=off','-I',prior,'-I',work,*flags,
                        HERE/(source+'.cpp'),'-o',exe],cwd=work,check=True)
        if target is not None:
            data=subprocess.check_output([exe],cwd=work,input=target)
        else:
            with (prior/('input' if signal else 'forecast')).open('rb') as f:
                data=subprocess.check_output([exe],cwd=work,stdin=f)
        (work/out).write_bytes(data)
    screen('width_screen','gridlog',target=dict(r.cases(cal))['calgary-solid'])
    screen('word_residual','objlog')
    screen('word_residual','textlog',flags=['-DTEXT_SCREEN'])
    screen('obj_lanes','lanes')
    screen('verify_lanes','verified')
    screen('bank_screen','banks',a,signal=True)
    require((a/'bank-1_0').read_bytes()==(a/'main').read_bytes())
    trial(a,old,cal,False)
    for n,p in [(1,16),(4,64)]:link_lanes(w,old,n,p)
    link_bank(a,old)
    trial(a,old,cal,True)
    d=report(w)
    print(audit(d))
    d['search']=r.elapsed(start)
    (w/'typeset.json').write_text(json.dumps(d,indent=2)+'\n')

if __name__=='__main__':
    if len(sys.argv)==1:
        print(audit(json.loads((HERE/'typeset.json').read_text())))
    else:
        search(*(Path(x).resolve() for x in sys.argv[1:]))
