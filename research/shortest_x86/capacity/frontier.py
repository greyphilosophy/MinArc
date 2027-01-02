"""Controlled parallel-expert grids for raw input, with standalone replay."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import tempfile
from . import discovery as d
from . import dual

COUNTS = (32,48,64,96,128)
RATES = (6,9,12)
WIDTHS = (768,1536)


def plans():
    return [[1,k,w,r] for k in COUNTS for w in [*(c//k for c in WIDTHS),27]
            for r in RATES]


def build(data, p):
    m,k,w,r = p
    blob, row = dual.build_plan(data,str(p),(m,k,w),rate64=r,verify=False)
    return blob, dict(plan=p,stream=row['stream'],sizes=[row['builds'][o] for o in d.OPTIONS],
                      ram=row['ram'],sha256=dual.sfx.sha(blob))


def winners(rows):
    if [r['plan'] for r in rows] != plans():
        raise ValueError('missing or reordered frontier observations')
    return [min(range(i,i+3), key=lambda j:min(rows[j]['sizes']))
            for i in range(0,len(rows),3)]


def proof(rows):
    cells = winners(rows)
    idx = min(cells,key=lambda j:min(rows[j]['sizes']))
    if any(r['stream'] > min(r['sizes']) for r in rows):
        raise ValueError('negative reader length')
    return (Path(__file__).with_name('Frontier.lean').read_text().removeprefix('import Std') +
            d.certificate(rows,idx,adaptive=True) + '''
open MinArc.Frontier
namespace Measured
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000
theorem exhaustive : plans = grid := by decide
theorem perCell : (List.range 15).all
    (validCell (rows.map Row.price)) = true := by decide
theorem cellBounds (i : Nat) (hi : i < 15) :
    ∃ n ∈ cell (rows.map Row.price) i,
      ∀ cost ∈ cell (rows.map Row.price) i, n ≤ cost :=
  cellMinimum _ i ((List.all_eq_true.mp perCell) i (List.mem_range.mpr hi))
end Measured
''')


def verify(data, image, row):
    if len(image) != min(row['sizes']) or dual.sfx.sha(image) != row['sha256']:
        raise ValueError('inconsistent ELF')
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'reader'
        dual.standalone.write(exe,image)
        dual.replay(exe,data)
    return row['sha256']


def search(data, jobs):
    if not 0 < len(data) <= 1 << 26:
        raise ValueError('input must contain 1 byte through 64 MiB')
    with ThreadPoolExecutor(jobs) as pool:
        entries = list(pool.map(lambda p:build(data,p),plans()))
        rows = [r for _,r in entries]
        cells = winners(rows)
        d.lean(proof(rows))
        hashes = list(pool.map(lambda i:verify(data,*entries[i]),cells))
    idx = min(cells,key=lambda i:min(rows[i]['sizes']))
    return entries[idx][0],dict(input_sha256=dual.sfx.sha(data),rows=rows,
                                selected=idx,verified=hashes)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    image, report = search(args.source.read_bytes(),args.jobs)
    if args.output:
        dual.standalone.write(args.output,image)
    print(json.dumps(report,indent=2))
