"""Rebuild cold forecasts and independent ELFs for final log-score feedback."""
import hashlib
import json
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .bench import HERE, edit, s
from .local import descriptor


def expert(src):
    # Preserve the auxiliary bit and word cross-entropy heads. Add the
    # final logit residual through feature 18 and the pre-update row paths.
    src = edit(src, 'void observe(U y){', 'void observe(U y,float feedback){')
    src = edit(src, 'float(y)-prediction,', 'float(y)-prediction+feedback,')
    src = edit(src, 'observe(y);ppm.learn', 'observe(y,feedback);ppm.learn')
    src = edit(src, 'void learn(U y){for(int i=0;i<16;i++)active[i]+=(y-finalP)*0.00390625f*hidden[i];',
               '''void learn(U y){
        float residual=float(y)-codingP;
        float feedback=0;''')
    src = edit(src, '(float(y)-prob)', 'residual')
    return edit(src, 'float step=e;', '''
            float path=1.f+active[j];
            feedback+=.25f*residual*path*rows[j][18];
            active[j]+=residual*.00390625f*hidden[j];
            float step=e*path;''')


def modes():
    src = (HERE/'local.h').read_text()
    src = edit(src, 'namespace spectral', 'namespace localLog')
    src = edit(src, 'void learn(int y)', 'void learn(int y,long long step)')
    src = edit(src, '(y*scale-mixed)*activation[j]/4096',
               'int(step*activation[j]/128)')
    return src + (HERE/'loggain.h').read_text()


def build(root, w, kind):
    src = root/'single_keep-keys'
    joint = kind == 'joint'
    for mode in ('encode', 'decode'):
        d = w/mode
        s.setup(d, src)
        code = s.variant((src/'decoder.cpp').read_text(), mode == 'encode')
        raster = (s.X/'dequant/stream/src/raster.h').read_text()
        if kind != 'control':
            head = d/'adaptive_expert.h'
            head.write_text(expert(head.read_text()))
            code = 'static float codingP;\n'+code
            code = edit(code, 'int e=((y<<12)-pr[i])*7;',
                        'int e=((y<<12)-(3*pr[i]+int(codingP*4096))/4)*7;')
            code = edit(code,'post.learn(y);pru();',
                        'codingP=b/65536.f;post.learn(y);pru();')
        if joint:
            code = modes()+code
            code = edit(code,'cursor=11+side;',
                        'cursor=11+side; cursor+=localLog::load(packet+cursor);')
            code = edit(code,'216,bbStart);','216,bbStart+7);')
            if mode == 'encode':
                code = edit(code,'256*packet[2]+ti]', '256*packet[2]+7+ti]')
            code = edit(code,'post.forecast(pr)*2',
                        'spectral::forecast(post.forecast(pr),32768)*2')
            code = edit(code,'codingP=b/', 'spectral::learn(y);codingP=b/')
            raster = edit(raster,'Word mid=low+', 'p=spectral::forecast(p,65536); Word mid=low+')
            raster = edit(raster,'if(bit)low=', 'spectral::learn(bit); if(bit)low=')
        (d/'raster.h').write_text(raster)
        s.image(d,code,bytes(16),extra_flags=s.FLAGS)
    # Same raster model and arithmetic coder, in the original packing mode.
    prefix = code[:code.index('#include "composition.h"')]
    setup = 'localLog::load(a+513216);' if joint else ''
    pack = '#include <cstdio>\n#define PACK_FIELDS\n'+prefix+'#include <initializer_list>\n'+raster+'''
int main(){
    static unsigned char a[513223];
    if(fread(a,1,sizeof a,stdin)!=sizeof a)return 1;
    '''+setup+'''
    raster::run(a,513216,216,nullptr);
}'''
    (w/'pack.cpp').write_text(pack)
    subprocess.run(['g++','-O3','-I',s.X,'pack.cpp','-o','pack'],cwd=w,check=True)
    subprocess.run(['g++','-O3','-I',d,s.HERE/'charge.cpp','-o','charge'],cwd=w,check=True)


def measure(w, cache, files, i):
    start = time.monotonic()
    name = s.FILES[i]
    d = w/name
    d.mkdir()
    rows = json.loads((cache/'rows.json').read_text())
    side = (cache/'packet').read_bytes()[535269:539842]
    a,sp,k,r = rows[i-1] if 0<i<12 else (0,5,int.from_bytes(side[1:5],'big'),4294967295)
    extra = side[sp:rows[i][1]] if i<5 else b''
    header = struct.pack('<BHII',i,len(extra),k,r)+extra
    bins = json.loads((HERE/'amplitude.json').read_text())[name]['bins']
    spec = descriptor(bins,7) if w.name=='joint' else b''
    if i==13:
        stream = subprocess.check_output([w/'pack'],input=files[name]+(spec or bytes(7)))
    else:
        with (cache/'forecast').open('rb') as f:
            f.seek(a)
            raw = f.read(rows[i][0]-a)
        elf = s.link(w,'encode',d,header+spec+raw[3::4])
        out,_ = s.run(d,elf,'encode')
        s.check(out[len(raw):]==files[name] and out[3:len(raw):4]==raw[3::4])
        subprocess.run([w/'charge',str(i)],input=out[:len(raw)],cwd=d,check=True)
        stream = (d/'coded').read_bytes()+bytes(4)
    elf = s.link(w,'decode',d,header+spec+stream)
    path = d/'candidate'
    path.write_bytes(elf)
    path.chmod(0o700)
    enc = time.monotonic()-start
    print(w.name,name,len(stream),len(elf),'linked',flush=True)
    empty = d/'empty'
    empty.mkdir()
    start = time.monotonic()
    result = subprocess.check_output([path],cwd=empty,stdin=subprocess.DEVNULL,env={})
    s.check(result==files[name])
    row = dict(model=w.name,reader=len(elf)-len(header)-len(spec)-len(stream),
               header=len(header),selector=len(spec),stream=len(stream),total=len(elf),
               sha=hashlib.sha256(elf).hexdigest(),output=hashlib.sha256(result).hexdigest(),
               encode_seconds=round(enc,3),decode_seconds=round(time.monotonic()-start,3))
    (d/'receipt.json').write_text(json.dumps(row,indent=2)+'\n')
    print(w.name,name,'verified',flush=True)
    return row


def menu(name):
    return ['control','network','joint']


def certify(data):
    manifest = {}
    for line in (s.X.parent/'calgary.sha256').read_text().splitlines():
        sha,name = line.split()
        manifest[name] = sha
    prior = json.loads((HERE/'amplitude.json').read_text())
    lines = ['import Std', '', 'namespace MinArc.LogPrices', '',
             'structure Price where', '  reader : Nat', '  header : Nat',
             '  selector : Nat', '  stream : Nat', '',
             'def cost (p : Price) := p.reader + p.header + p.selector + p.stream', '']
    s.check(set(data)=={'book1','obj2','pic'})
    for name in sorted(data):
        rows = data[name]
        s.check([r['model'] for r in rows]==menu(name))
        ref = prior[name]['rows'][0]
        names = []
        for row in rows:
            s.check(row['output']==manifest[name] and len(bytes.fromhex(row['sha']))==32)
            parts = [row[k] for k in ('reader','header','selector','stream')]
            s.check(all(type(x) is int and x>=0 for x in parts))
            s.check(sum(parts)==row['total'] and row['header']==ref['header'])
            s.check(row['selector']==(7 if row['model']=='joint' else 0))
            if row['model']=='control':
                s.check(row['stream']==ref['stream'])
            key = name+'_'+row['model']
            names.append(key)
            lines.append('def '+key+' : Price := ⟨%d, %d, %d, %d⟩' % tuple(parts))
        # Preserve the earlier smaller reader as a separate observed
        # alternative even when the matched rebuild has different layout.
        names.append(name+'_prior')
        lines.append('def '+names[-1]+' : Price := ⟨%d, %d, %d, %d⟩' % tuple(
            ref[k] for k in ('reader','header','selector','stream')))
        rows = rows+[ref]
        winner = min(range(len(rows)),key=lambda i:rows[i]['total'])
        best = names[winner]
        lines += [f'theorem {name}_minimum :',
                  f'    cost {best} = {rows[winner]["total"]} ∧',
                  '    '+' ∧ '.join(f'cost {best} ≤ cost {k}' for k in names)+' := by decide','']
    return '\n'.join(lines+['end MinArc.LogPrices',''])


def run(root,cache,cal,work):
    files = s.corpus(cal)
    work.mkdir()
    for kind in menu('book1'):
        w = work/kind
        w.mkdir()
        build(root,w,kind)
    with ThreadPoolExecutor(2) as pool:
        jobs = {s.FILES[i]:[pool.submit(measure,work/k,cache,files,i)
                             for k in menu(s.FILES[i])] for i in (11,0,13)}
        data = {n:[j.result() for j in jobs[n]] for n in sorted(jobs)}
    (work/'logloss.json').write_text(json.dumps(data,indent=2)+'\n')
    (work/'LogPrices.lean').write_text(certify(data))


if __name__=='__main__':
    if len(sys.argv)==1:
        expected = certify(json.loads((HERE/'logloss.json').read_text()))
        s.check(expected==(HERE/'LogPrices.lean').read_text())
    else:
        run(*(Path(x).resolve() for x in sys.argv[1:]))
