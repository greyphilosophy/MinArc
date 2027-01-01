"""Cross vocabulary size, specialized keys and residual readouts, then test long20."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from . import compact, model, search, twelve

# The four old corners are computed by byte-identical generators.
GRID = {f'v{v}_h{m:02d}': (v,f'h{m:02d}') for v in (4096,22000) for m in (0,2,16,18)}
CACHED = {'v4096_h00':'h00','v4096_h02':'h02','v4096_h16':'h16',
          'v22000_h00':'shared22000'}
FIXED = 61369
TARGET = 569115


def generate(name):
    if name not in GRID:
        raise ValueError(name)
    vocab, mask = GRID[name]
    return model.generate(mask,vocab)


def portable(name):
    if name not in GRID:
        raise ValueError(name)
    vocab, mask = GRID[name]
    return model.portable(mask,vocab)


def validate(cache):
    hashes = twelve.validate(cache)
    rows = json.loads((twelve.o.HERE/'twelve.json').read_text())
    if hashes != {x['name']:x['sha256'] for x in rows}:
        raise ValueError('wrong joint cache')
    return hashes


def forecast(root, cache, signals, name):
    if name in CACHED:
        return cache/(CACHED[name]+'.forecast')
    path=root/(name+'.forecast')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        w=Path(tmp)
        search.b.compile_model(w,name,portable)
        with path.open('xb') as f:
            subprocess.run([w/'probe',signals,str(search.b.d.r.N)],stdout=f,check=True)
    return path


def price(root,path):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        main, groups=search.price_trace(Path(tmp),path)
    return dict(main=main,groups=groups,forecast=twelve.o.digest(path),
                max_packed_to_win=TARGET-1-FIXED-main)


def pair(root,path,keep=None):
    raw=price(root,path)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        corrected=compact.filter_stream(Path(tmp),path)
        filtered=price(root,corrected)
        if keep is not None:
            corrected.rename(keep)
    return dict(raw=raw,long20=filtered)


def envelope(root,cache):
    paths={n:cache/(n+'.forecast') for n in twelve.SIZES}
    paths.update({n:root/(n+'.forecast') for n in GRID if n not in CACHED})
    for n in ('single_keep',*GRID):
        paths[n+'+long20']=root/(n+'.long20')
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        w=Path(tmp)
        twelve.o.reader_inputs(w)
        subprocess.run(['g++','-O3','-I',w,twelve.o.HERE/'oracle.cpp','-o',w/'oracle'],check=True)
        first,*rest=paths.values()
        with first.open('rb') as f:
            output=subprocess.check_output([w/'oracle',*rest],cwd=w,stdin=f)
    rows=[tuple(map(int,line.split())) for line in output.splitlines()]
    twelve.o.check(rows)
    expected=json.loads((twelve.o.HERE/'twelve.json').read_text())
    if rows[:12]!=[(i,x['changed'],x['charge'],x['replay']) for i,x in enumerate(expected)]:
        raise ValueError('twelve-way oracle mismatch')
    return [dict(name=n,changed=count,charge=q,floor=(q+(1<<27)-1)>>27,replay=size)
            for n,(_,count,q,size) in zip(paths,rows,strict=True)]


def run(root,cache,signals):
    if sys.byteorder!='little':
        raise ValueError('little endian required')
    search.b.signals(signals)
    validate(cache)
    root.mkdir(mode=0o700)
    control=pair(root,cache/'single_keep.forecast',root/'single_keep.long20')
    if [control[x]['main'] for x in ('raw','long20')]!=[493002,492914]:
        raise ValueError('single-bank control mismatch')
    report=dict(control=control,rows={})
    for name in GRID:
        start=time.monotonic()
        path=forecast(root,cache,signals,name)
        row=pair(root,path,root/(name+'.long20'))
        if name in CACHED and row['raw']['main']!=twelve.SIZES[CACHED[name]]:
            raise ValueError('cached arithmetic replay mismatch')
        row['seconds']=time.monotonic()-start
        report['rows'][name]=row
        (root/'wide.json').write_text(json.dumps(report,indent=2)+'\n')
        print(name,row['raw']['main'],row['long20']['main'],flush=True)
    report['envelope']=envelope(root,cache)
    (root/'wide.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def native(root,seed,corpus,source,name,correct):
    """Rebuild one chosen design from its raw forecast, then require exact recovery."""
    from . import tiers
    generator = tiers.render if name in tiers.GRID else generate
    if name not in GRID and name not in tiers.GRID:
        raise ValueError(name)
    root.mkdir(mode=0o700)
    w=root/name
    w.mkdir()
    path=compact.filter_stream(root,source) if correct else source
    row=search.b.d.pack_forecast(root,seed,corpus,name,path,generator,{},search.b.d.r.clock(),
                                 reader_edit=(lambda s:compact.edit(s,1)) if correct else None)
    row['long20']=correct
    row['native']=search.b.d.verify(root,corpus,row)
    if not row['native']['exact']:
        raise ValueError('reader mismatch')
    (root/'report.json').write_text(json.dumps(row,indent=2))
    return row
