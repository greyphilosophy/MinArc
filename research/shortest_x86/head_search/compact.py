"""Equivalent single-bank long20 readers for the fixed coded decision sequence."""
import json
from pathlib import Path
import shutil
import subprocess
from .model import once
from .oracle import MAIN, digest, reader_inputs, HERE
from ..inheritance.model import render
from ..tier_sharing import direct as d

MASKS = (0,1,4,5,16,17,20,21)
STREAM = '45771bb613a4e482d5d8b6a0ac1c7fe06ef1bf6ad3b4d4208f97f9dc8e30fda8'



def edit(src, mask):
    if mask not in MASKS:
        raise ValueError(mask)
    # hist already tracks every event, including implied object decisions.
    gain = '(p>>12)*0xef372u' if mask&1 else '(p>>12)*2*0x9e3779b9u'
    update = 'if(predicted<0)e+=int(y*32768)-int(p)-d;'
    if mask&4:
        update = 'if(predicted<0)e+=(y<<15)-p-d;'
    prob = 'p+d*int(p<16384?p:32767-p)/65536'
    code = f'''static int err[1<<20];
    unsigned p=post.forecast(pr);
    int &e=err[(post.hist^({gain}))&0xfffff];
    int d=e/64;
    unsigned prob={prob};
    U3 b=prob*2+1,mid='''
    src = once(src,'U3 b=post.forecast(pr)*2+1,mid=',code)
    return once(src,'post.learn(y);pru();',
                ('post.learn(y);'+update if mask&16 else update+'post.learn(y);')+'pru();')


def recode(root, source):
    if digest(source)!=MAIN:
        raise ValueError('expected the single_keep forecast')
    return filter_stream(root,source)


def filter_stream(root,source):
    reader_inputs(root)
    subprocess.run(['g++','-std=c++17','-O3','-I',root,HERE/'long20.cpp','-o',root/'filter'],
                   check=True)
    dst=root/'corrected'
    with source.open('rb') as f, dst.open('xb') as out:
        subprocess.run([root/'filter'],stdin=f,stdout=out,check=True)
    return dst


def run(root, seed, corpus, forecast, masks=MASKS):
    root.mkdir(mode=0o700)
    corrected=recode(root,forecast)
    rows=[]
    for mask in masks:
        name=f'compact{mask}'
        w=root/name
        w.mkdir()
        row=d.pack_forecast(root,seed,corpus,name,corrected,lambda _:render('single_keep'),
                            {},d.r.clock(),reader_edit=lambda s:edit(s,mask))
        if digest(w/'main')!=STREAM or row['main']!=492914:
            raise ValueError('long20 arithmetic mismatch')
        rows.append(row)
    winner=min(rows,key=lambda r:min(x['total'] for x in r['layouts']))
    native=d.verify(root,corpus,winner)
    if not native['exact']:
        raise ValueError('standalone recovery failed')
    shutil.copy(root/(winner['name']+'-keys')/'winner.run',root/'best.run')
    report=dict(rows=rows,winner=winner['name'],native=native)
    (root/'report.json').write_text(json.dumps(report,indent=2))
    return native


def audit():
    data=json.loads((HERE/'compact.json').read_text())
    rows=data['rows']
    d.r.check([row['name'] for row in rows]==[f'compact{x}' for x in MASKS])
    d.r.check(len({row['forecast'] for row in rows})==1)
    packed=[]
    for row in rows:
        d.r.check(row['main']==492914 and row['fixed']==61369)
        d.r.check([x['coded'] for x in row['groups']]==[15875936,2138496])
        d.r.check([(v['columns'],v['key']) for v in row['layouts']]==
                  [(True,0),(True,87),(False,0),(False,87)])
        for v in row['layouts']:
            d.r.check(v['total']==row['main']+row['fixed']+v['packed'])
            d.r.check(len(bytes.fromhex(v['sha']))==32)
            packed.append(v['packed'])
    name,best=min(((row['name'],v) for row in rows for v in row['layouts']),
                  key=lambda pair:pair[1]['total'])
    d.r.check(data['winner']==name and best['total']==569115)
    d.r.check('def packed : List Nat := '+str(packed)+'\n' in (HERE/'Compact.lean').read_text())
    native=data['native']
    d.r.check(native['exact'] is True and native['sha']==best['sha'] and native['size']==3141622)
    d.r.check(native['output']=='3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
    return best
