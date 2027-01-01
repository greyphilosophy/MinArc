from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import sys
from ..suffix import bench
from ..width_tiers import repack
from .model import MENU, render


def measure(name, out, seed, cal, signals):
    source = out/name
    bench.run(source, seed, cal, signals, [name], render)
    keys = repack.run(out/(name+'-keys'), source, name, render)
    return dict(forecast=json.loads((source/'results.json').read_text()), repack=keys)


def run(out, seed, cal, signals):
    out.mkdir()
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs = {n: pool.submit(measure, n, out, seed, cal, signals) for n in MENU}
        grid = {n: job.result() for n, job in jobs.items()}
    (out/'grid.json').write_text(json.dumps(grid, indent=2)+'\n')
    from .diagnostics import losses
    (out/'loss.json').write_text(json.dumps(losses(out, grid), indent=2)+'\n')


if __name__ == '__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
