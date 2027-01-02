import json
from ..fisher import audit
from ..champions.native import verify_pinned
from pathlib import Path
from .model import MENU, render
from ..suffix import bench
from ..width_tiers import repack


HERE = Path(__file__).resolve().parent


def measure(out, seed, cal, signals, name):
    if name not in MENU:
        raise ValueError(name)
    out.mkdir(parents=True,exist_ok=True)
    bench.run(out/name,seed,cal,signals,[name],render)
    repack.run(out/(name+'-keys'),out/name,name,render)


def check(data):
    rows = audit.validate(data['grid'], MENU, render)
    audit.receipts(data, rows, MENU)
    return audit.certificate(rows, MENU, 'RegionalPrices')


def verify(out, cal):
    data = dict(grid=audit.collect(out, MENU))
    rows = audit.validate(data['grid'], MENU, render)
    for name in MENU:
        best = min((x for x in rows if x['name']==name),key=lambda x:x['total'])
        receipt = out/(name+'.json')
        verify_pinned(out/(name+'-keys')/'winner.run',cal,receipt,best['total'],best['sha'])
        data[name] = audit.read(receipt)
    (out/'RegionalPrices.lean').write_text(check(data))
    (out/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    print('Winner:',min(rows,key=lambda x:x['total']))


def main(args):
    if args == ['audit']:
        expected = check(audit.read(HERE/'results.json'))
        audit.r.check(expected == (HERE/'RegionalPrices.lean').read_text())
    elif len(args)==3 and args[0]=='verify':
        verify(Path(args[1]).resolve(),Path(args[2]).resolve())
    elif len(args)==5:
        measure(*(Path(p).resolve() for p in args[:4]),args[4])
    else:
        raise SystemExit('regional-mixer OUT SEED CAL SIGNALS MODE | verify OUT CAL | audit')


if __name__=='__main__':
    import sys
    main(sys.argv[1:])
