import argparse
from pathlib import Path
from ..champions.native import verify_pinned
from .bench import run, check
from .audit import audit, read, validate
from .screen import screen
from .replay import replay
import json


def main(args):
    p=argparse.ArgumentParser(prog='python3 -m optimization.x86 successors')
    commands=p.add_subparsers(dest='command',required=True)
    commands.add_parser('audit')
    for command in ('bench','native'):
        parser=commands.add_parser(command)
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
    path=opts.signals.resolve()
    run(w,opts.seed.resolve(),path)
    rows=json.loads((w/'ledger.json').read_text())['rows']
    check(validate(rows)['sha']==best['sha'])
    for a,b in zip(rows,read('ledger.json')['rows']):
        for key in ('name','columns','main','total','sha','forecast'):
            check(a[key]==b[key])
    screen(w,path,w/'levels')
    check(json.loads((w/'screen.json').read_text())['rows']==read('screen.json')['rows'])
    if opts.command=='native':
        replay(w,opts.corpus)
        exe=w/(best['name']+'-'+str(int(best['columns']))+'.run')
        verify_pinned(exe,opts.corpus,w/'native.json',best['total'],best['sha'])
