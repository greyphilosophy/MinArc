"""Price a bounded warm-up grid on a target prefix, then promote one reader."""
import itertools
from pathlib import Path
import tempfile

from predict import HERE, MODELS, command, clock, elapsed


GRID = (list(itertools.product((1,3,6), (6,12), (6,12))) +
        list(itertools.product((9,12,16), (3,6), (3,6))))


def screen(data, grid=GRID):
    start = clock()
    sample = data[:131072]
    orders, mix, extra, shift, bits = MODELS[9]
    flags = ['gcc','-std=c11','-O3','-DENCODE','-fno-pie','-no-pie','-DPOLICY=9',
             f'-DSIZE={len(sample)}', f'-DORDER={sum(1<<i for i in orders)}',
             f'-DMIX={mix}', f'-DEXTRA={extra}', f'-DRATE={shift}', f'-DBITS={bits}']
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        command(folder, *flags, '-DSCREEN', HERE/'predict.c', '-o', 'screen')
        rows = []
        for g, local, context in grid:
            packet = command(folder,'./screen',str(g),str(local),str(context),data=sample)
            rows.append(dict(gains=[g,local,context], packet=len(packet)))
    return dict(rows=rows, best=min(rows,key=lambda r:r['packet'])['gains'],
                size=len(sample), total=elapsed(start))
