"""Run one reproducible screen or one or more complete layout pairs."""
import argparse
from pathlib import Path
from ..suffix import screen, bench
from .models import MENU, generate

p = argparse.ArgumentParser()
p.add_argument('dest', type=Path)
p.add_argument('signals', type=Path)
p.add_argument('--build', nargs=2, metavar=('SEED', 'CALGARY'), type=Path)
p.add_argument('--plans', nargs='+', choices=MENU, default=MENU)
args = p.parse_args()
w, signals = args.dest.resolve(), args.signals.resolve()
if args.build:
    seed, corpus = args.build
    bench.run(w, seed.resolve(), corpus.resolve(), signals, args.plans, generate)
else:
    screen.screen(w, signals, args.plans, generate)
