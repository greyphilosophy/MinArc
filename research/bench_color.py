"""Replay the image stage over the measured ordinary members, one worker per input."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from research.check_images import MNA, ROOT, read, sha, layout
from research.decode_refinement import usage, decode
from research.ordinary_images import jobs

CONTROL = ROOT/'evidence/image-refinement.json'


def bench(lab, target, row):
    import minarc as m
    name = row['source']
    src, d = lab/'sources'/name, target/name
    d.mkdir()
    raw = src.read_bytes()
    assert sha(raw)==row['sha256']
    packets = lab/'ordinary'/name
    for key, digest in row['ordinary_digests'].items():
        assert m.digest(packets/key)==digest
    old = (lab/'trial'/name/'wire').read_bytes()
    assert sha(old)==row['trial']['archive']
    # Repeat the current automatic selector on both sides of the comparison.
    with tempfile.TemporaryDirectory(dir=d) as tmp, patch.object(m,'member',return_value=old[MNA:]) as member:
        m.pack(src,d/'before',Path(tmp),8*m.MIB,(),automatic=True)
        member.assert_called_once()
    assert old==(d/'before').read_bytes()
    seen=[]
    run=m.run

    def replay(exe,args,cwd,dest=None,stdin=None):
        if exe=='pack.py':
            seen.append('packet')
            os.link(packets/'packet',args[1])
        elif exe=='online' and args[0]=='pair':
            seen.append('online')
            os.link(packets/'online',dest)
            os.link(packets/'expert',args[2])
        elif exe=='joint' and args[0]=='c':
            seen.append('joint')
            os.link(packets/'joint',dest)
        else:
            assert exe=='joint' and args[0]=='i'
            return run(exe,args,cwd,dest,stdin)
        return 0

    wire=d/'wire'
    os.environ['MINARC_VERBOSE']='1'
    start=usage()
    with tempfile.TemporaryDirectory(dir=d) as tmp,patch.object(m,'run',replay):
        m.pack(src,wire,Path(tmp),8*m.MIB,(),ledger=[],automatic=True)
    enc=round(usage()-start,6)
    assert seen==jobs(src)
    dec=decode(ROOT,wire,d/'out')
    assert (d/'out').read_bytes()==raw and dec['sha256']==row['sha256']
    # Keep the decoder backwards compatible with previously installed modes.
    legacy=decode(ROOT,d/'before',d/'legacy')
    assert (d/'legacy').read_bytes()==raw and legacy['sha256']==row['sha256']
    data=wire.read_bytes()
    assert len(data)<=len(old) and (len(data)<len(old) or data==old)
    plan=layout(data,raw)
    mode=plan['groups'][0][1] if plan['tag']=='JX01' and len(plan['groups'])==1 else None
    sys.stderr.flush()
    lines=(target/(name+'.log')).read_text().splitlines()
    assert 'image declined' not in lines and all('Skipping' not in s for s in lines)
    all_prices=[list(map(int,x.split()[1:])) for x in lines if x.startswith('image ')]
    assert [o for o in all_prices if o[0]<=30]==row['trial']['whole']
    offers=[o for o in all_prices if o[0]>30]
    assert len(data)==min([len(old)]+[MNA+c for _,c,_,_ in offers])
    if len(data)<len(old):
        assert any(k==mode and MNA+c==len(data) for k,c,_,_ in offers)
    result=dict(source=name,prior=len(old),selected=len(data),mode=mode,offers=offers,
                archive=sha(data),restored=dec['sha256'],legacy=legacy['sha256'],
                stage_cpu=enc,decode_cpu=dec['cpu'],legacy_cpu=legacy['cpu'])
    (d/'result.json').write_text(json.dumps(result))
    print(name,len(old)-len(data),mode,flush=True)


def main(lab,target,workers):
    rows=read(CONTROL)['rows'][2:]
    target.mkdir()
    def run(row):
        with (target/(row['source']+'.log')).open('w') as log:
            subprocess.run([sys.executable,'-m','research.bench_color',lab,target,
                            'one',row['source']],stderr=log,check=True)
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(run,sorted(rows,key=lambda r:-r['n'])))
    res=[read(target/r['source']/'result.json') for r in rows]
    print('Saved',sum(r['prior']-r['selected'] for r in res))
    (target/'rows.json').write_text(json.dumps(res,indent=2)+'\n')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    lab,target=map(lambda s:Path(s).resolve(),sys.argv[1:3])
    if sys.argv[3]=='one':
        bench(lab,target,next(r for r in read(CONTROL)['rows'][2:] if r['source']==sys.argv[4]))
    else:
        main(lab,target,int(sys.argv[3]))
