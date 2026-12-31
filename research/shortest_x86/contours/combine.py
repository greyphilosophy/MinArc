"""Repack the identical verified raster streams with the cross4096 word model."""
from pathlib import Path
import json
import sys
from . import run as port

r = port.r


def combine(w,first,control,corpus):
    start=r.clock()
    report=json.loads((first/'results.json').read_text())
    expected=json.loads((port.HERE/'results.json').read_text())['rows']
    blob=control.read_bytes()
    r.check(port.digest(blob)==port.CROSS['sha'])
    original=r.handoff(blob)[-(port.GEO+port.SECOND+port.SIDE+port.PIC):]
    w.mkdir()
    rows=[]
    for j,name in enumerate(port.PLANS):
        t=r.clock()
        source=report['rows'][2*j]
        r.check(source['name']==name and source['columns'])
        prior=(first/name/'columns.run').read_bytes()
        r.check(port.digest(prior)==source['sha'])
        r.check(source['pic']>4 and source['stream']==expected[2*j]['stream'])
        coded=prior[4-source['pic']:]+bytes(4)
        r.check(port.digest(coded)==source['stream'])
        if name=='base':
            r.check(coded==original[-port.PIC:])
        path=w/name
        path.mkdir()
        port.init(path,'cross4096')
        (path/'raster.h').write_text(port.model(name))
        for columns in (True,False):
            link=r.clock()
            data,packed=port.build(path,original[:-port.PIC]+coded,columns,port.SECOND)
            rows.append(dict(name=name,columns=columns,pic=len(coded),packed=packed,
                             total=len(data),sha=port.digest(data),stream=port.digest(coded),
                             link=r.elapsed(link)))
            if name=='base' and columns:
                r.check(data==blob)
            (path/('columns.run' if columns else 'rows.run')).write_bytes(data)
            print(name,columns,len(data),flush=True)
        rows[-1]['pair_cost']=r.elapsed(t)
    best=min(rows,key=lambda v:v['total'])
    result=dict(control=port.CROSS['sha'],output=port.CROSS['output'],rows=rows,cost=r.elapsed(start))
    (w/'combined.json').write_text(json.dumps(result,indent=2)+'\n')
    exe=w/best['name']/('columns.run' if best['columns'] else 'rows.run')
    receipt=w/'combined-native.json'
    port.native.verify_pinned(exe,corpus,receipt,best['total'],best['sha'])
    port.verify(result,json.loads(receipt.read_text()),True)
    enabled=min((v for v in report['rows']+rows if port.MASK[v['name']]),
                key=lambda v:v['total'])
    source=first if enabled in report['rows'] else w
    exe=source/enabled['name']/('columns.run' if enabled['columns'] else 'rows.run')
    receipt=w/'port-native.json'
    port.r.check(enabled['sha'] in {v['sha'] for n in ('results.json','combined.json')
                                   for v in json.loads((port.HERE/n).read_text())['rows']})
    port.native.verify_pinned(exe,corpus,receipt,enabled['total'],enabled['sha'])
    (w/'Prices.lean').write_text(port.prices(report['rows'],rows))


if __name__=='__main__':
    combine(*(Path(v).resolve() for v in sys.argv[1:]))
