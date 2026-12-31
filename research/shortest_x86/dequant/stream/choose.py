"""Bind the complete price table to physical files and re-link the minimum."""
from pathlib import Path
import json
import tempfile
from .plan import BASE,SIGNALS,LEVELS,LAWS,keys,more,proposals
from ..search import INNER,clock,elapsed,sha,require,write,diagnostic,link,target,OTHER,FRONT
from ..model import parse_masks

def read(p):
    return json.loads(p.read_text())

def audit(data):
    rows=data['rows']
    require(data['control']==BASE and data['inner']==INNER and
            data['signals']==SIGNALS and data['levels']==LEVELS,'model checkpoints')
    expected=keys()+more(data['spectrum'])
    require(len(expected)==20 and data['keys']==[list(x) for x in expected] and
            data['laws']==[list(x) for x in LAWS],'plans')
    require(len(rows)==len(expected)*(len(LAWS)+1),'coverage')
    for i,r in enumerate(rows):
        require(r['id']==i and (divmod(i,len(LAWS)) if i<120 else (i-120,2))==(r['key'],r['law']),'order')
        require(r['main']>0 and 65536>r['front']>=256 and r['packed']>=4 and
                r['total']==1086+OTHER+r['main']+r['packed'],'accounting')
        for h in ('stream','sha','inner'):
            require(len(bytes.fromhex(r[h]))==32,'digest')
    require(rows[0]['sha']==BASE and rows[0]['total']==572849 and rows[0]['inner']==INNER,'control')
    for i in range(20):
        require(rows[120+i]['stream']==rows[i*6+2]['stream'],'shared body')
    best=min(rows,key=lambda r:r['total'])
    require((best['id'],best['sha'],best['total'])==
            (data['selected'],data['winner'],data['bytes']),'minimum')
    return best

def choose(out,cal):
    start=clock()
    out=out.resolve()
    meta=read(out/'setup.json')
    raw,parts=target(cal)
    require(meta['target']==sha(raw) and meta['manifest']==parts,'corpus')
    base=(out/'control').read_bytes()
    orig=(out/'inner').read_bytes()
    require(sha(base)==BASE and sha(orig)==INNER,'source')
    digits=base[986:1086]
    require(meta['masks']==parse_masks(digits),'masks')
    spectra=read(out/'spectrum.json')['rows']
    require(spectra==proposals(out),'spectral proposal')
    plans=read(out/'first.json')['keys']+read(out/'second.json')['keys']
    rows=read(out/'pack1.json')['rows']+read(out/'pack2.json')['rows']+read(out/'wide.json')['rows']
    best=min(rows,key=lambda r:r['total'])
    meta.update(rows=rows,selected=best['id'],bytes=best['total'],winner=best['sha'],
                spectrum=spectra,keys=plans,laws=list(map(list,LAWS)))
    audit(meta)
    for r in rows:
        i,k=r['key'],r['law']
        d=out/f"b{i}_{6 if r['id']>=120 else k}"
        spec=read(out/str(i)/'streams.json')
        require(spec['key']==plans[i] and spec['streams'][k]==
                dict(law=list(LAWS[k]),size=r['main'],sha=r['stream']),'encoder')
        stream=(out/str(i)/f'stream{k}').read_bytes()
        require(sha(stream)==r['stream'] and len(stream)==r['main'],'body')
        image=(d/'candidate.run').read_bytes()
        inner=(d/'inner').read_bytes()
        require(len(image)==r['total'] and sha(image)==r['sha'] and
                image[986:1086]==digits and sha(inner)==r['inner'],'binary')
        require(inner[r['front']:]==orig[FRONT:FRONT+42581]+stream+orig[-23977:] and
                image[1086+r['packed']:]==inner[r['front']+4800:],'packet')
        if best==r:
            winner=image
            args=digits,image[1086:1086+r['packed']],inner[r['front']+4800:],'9e-11',False,None
            with tempfile.TemporaryDirectory() as tmp:
                kw=dict(front=r['front'],main=len(stream))
                require(link(Path(tmp),*args,**kw)==winner and
                        diagnostic(Path(tmp),*args,**kw)==inner,'winner relink')
    (out/'winner.run').write_bytes(winner)
    (out/'winner.run').chmod(0o700)
    meta['selection']=elapsed(start)
    write(out/'search.json',meta)
    print(best,flush=True)
