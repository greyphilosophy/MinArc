from pathlib import Path
import sys
from .model import MENU, render
from .audit import audit, check, collect, validate
from ..suffix import bench
from ..width_tiers import repack
from ..champions.native import verify_pinned


def measure(out, seed, cal, signals, name):
    if name not in MENU:
        raise ValueError(name)
    src = out/name
    out.mkdir(parents=True, exist_ok=True)
    bench.run(src, seed, cal, signals, [name], render)
    repack.run(out/(name+'-keys'), src, name, render)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['audit']:
        audit()
    elif len(args) == 3 and args[0] == 'verify':
        import json
        out, cal = map(Path, args[1:])
        data = dict(grid=collect(out))
        rows = validate(data['grid'])
        for label in MENU:
            subset = [x for x in rows if x['name'] == label]
            best = min(subset, key=lambda x:x['total'])
            receipt = out/(label+'.json')
            verify_pinned(out/(best['name']+'-keys')/'winner.run', cal, receipt,
                          best['total'], best['sha'])
            data[label] = json.loads(receipt.read_text())
        best = min(rows, key=lambda x:x['total'])
        print('Winner:', best)
        (out/'FisherPrices.lean').write_text(check(data))
        (out/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    elif len(args) == 5:
        measure(*(Path(p).resolve() for p in args[:-1]), args[-1])
    else:
        sys.exit('apm-fisher audit | OUT SEED CAL SIGNALS MODE | verify OUT CAL')
