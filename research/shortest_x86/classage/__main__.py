"""Run a prefix screen or build a single pair of layouts."""
import argparse
from pathlib import Path
from ..suffix import bench, screen
from .models import MENU, generate

p = argparse.ArgumentParser()
p.add_argument('work', type=Path)
p.add_argument('signals', type=Path)
p.add_argument('--build', choices=MENU)
p.add_argument('--seed', type=Path)
p.add_argument('--corpus', type=Path)
a = p.parse_args()
if a.build:
    if not (a.seed and a.corpus):
        p.error('provide --seed and --corpus for a full build')
    bench.run(a.work.resolve(), a.seed.resolve(), a.corpus.resolve(),
              a.signals.resolve(), (a.build,), generate)
else:
    screen.screen(a.work.resolve(), a.signals.resolve(), MENU, generate)
