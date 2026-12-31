"""Opt-in full Calgary research. CI only reads the small ledger."""
import argparse
from pathlib import Path
from .measure import run, check
from .audit import audit, read, validate
from .models import PLANS
from ..champions.native import verify_pinned


def main(args):
    p=argparse.ArgumentParser(prog='python3 -m optimization.x86 admission')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('audit')
    for command in ('bench','native'):
        parser=sub.add_parser(command)
        for field in ('directory','seed','signals'):
            parser.add_argument(field,type=Path)
        if command=='native':
            parser.add_argument('corpus',type=Path)
    opts=p.parse_args(args)
    best=audit()
    if opts.command=='audit':
        print(best)
        return
    w=opts.directory.resolve()
    w.mkdir()
    records=[run(w/name,opts.seed.resolve(),opts.signals.resolve(),name) for name in PLANS]
    expected=read('ledger.json')
    check(validate(records)==validate(expected))
    for row,prior in zip(records,expected):
        check(row['forecast']==prior['forecast'])
    if opts.command=='native':
        exe=w/best['name']/f"{int(best['columns'])}.run"
        verify_pinned(exe,opts.corpus,w/'native.json',best['total'],best['sha'])
    print(best)
