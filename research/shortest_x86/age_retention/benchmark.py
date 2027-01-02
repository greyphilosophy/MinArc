"""Full Calgary benchmark. Run one policy per process."""
import argparse
import json
from pathlib import Path
from functools import partial
from unittest.mock import patch

from research.shortest_x86.champions.native import verify_pinned
from research.shortest_x86.suffix import bench
from research.shortest_x86.tempering.build import r
from research.shortest_x86.width_tiers import repack
from .model import SCORES, render


def measure(out, seed, cal, signals, name, compact):
    # No file can contribute more word-clock increments
    # than all bytes in the neural stream. Keep the signed conversion exact.
    if name == 'signed' and r.N // 8 >= 2**24:
        raise ValueError('recheck signed age domain for larger inputs')
    out.mkdir(parents=True, exist_ok=True)
    root = out / (name+'-paired' if compact else name)
    layouts = out / (root.name+'-keys')
    flags = ['-fno-guess-branch-probability'] if compact else []
    with patch.object(r, 'image', partial(r.image, extra_flags=flags)):
        bench.run(root, seed, cal, signals, [name], render)
        repack.run(layouts, root, name, render)
    rows = json.loads((layouts/'repack.json').read_text())['rows']
    best = min(rows, key=lambda row: row['total'])
    print(best, flush=True)
    verify_pinned(layouts/'winner.run', cal, out/(root.name+'.json'),
                  best['total'], best['sha'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('out', 'seed', 'cal', 'signals'):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    parser.add_argument('name', choices=SCORES)
    parser.add_argument('--compact', action='store_true')
    measure(**vars(parser.parse_args()))
