"""Run the smallest full ELF of each policy in an independent process."""
import json
from pathlib import Path
import sys
from ..champions.native import verify_pinned
from ..tempering.build import r
from .model import MENU


def replay(out, cal, name):
    r.check(name in MENU)
    path = out/(name+'-keys')
    rows = json.loads((path/'repack.json').read_text())['rows']
    best = min(rows, key=lambda x: x['total'])
    verify_pinned(path/'winner.run', cal, out/(name+'.json'), best['total'], best['sha'])


if __name__ == '__main__':
    replay(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
