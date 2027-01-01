"""Audit the finite search, rebuild one priced ELF or verify its standalone output."""
import argparse
import json
from pathlib import Path
from .bridge import HERE, PARENTS, PIN, build, digest, require
from .prices import OUTPUT, native


def table(rows):
    return ',\n'.join(f"  ({r['main']}, {r['packed']}, {int(r['hard_min_micro'])})" for r in rows)


def check(rows):
    require([r['plan'] for r in rows] == list(range(-1,48)), 'coverage')
    require(rows[0]['sha'] == PIN and rows[0]['total'] == 569117, 'control')
    stage = rows[1:33]
    selected = (min(stage,key=lambda r:r['total']),) + tuple(
        max(stage,key=lambda r:r[k]) for k in ('shared','gain','hard'))
    require(tuple(r['plan'] for r in selected) == PARENTS, 'selection')
    for r in rows:
        require(r['main']+61369+r['packed'] == r['total'], 'accounting')
        require((r['wrong'],r['severe']) == (98633,9447), 'pilot')
        require(r['lower'] <= r['gain'] + 1e-6, 'Taylor')
        for label in ('shared','hard'):
            require(r[label+'_min_micro'] <= r[label+'_max_micro'], 'bounds')
        for key in ('sha','stream'):
            require(len(bytes.fromhex(r[key])) == 32, key)
    require(table(rows) in (HERE/'SharedSearch.lean').read_text(), 'Lean prices')
    return min(rows,key=lambda r:r['total'])


def audit(data):
    winner = check(data['rows'])
    rec = data['native']
    require(rec['exact'] and rec['status']==0 and rec['sha']==winner['sha']
            and rec['size']==3141622 and rec['output']==OUTPUT, 'native')
    return winner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action')
    for cmd in ('build','native'):
        p = actions.add_parser(cmd)
        p.add_argument('root',type=Path)
        if cmd=='build':
            p.add_argument('cache',type=Path)
        p.add_argument('work',type=Path)
        p.add_argument('plan',type=int,choices=range(-1,48))
    args = parser.parse_args()
    data = json.loads((HERE/'shared_search.json').read_text())
    audit(data)
    if args.action:
        r = data['rows'][args.plan+1]
        if args.action=='native':
            native(args.work,args.root,r)
        else:
            build(args.root.resolve(),args.cache.resolve(),args.work.resolve(),args.plan)
            out = args.work/str(args.plan)
            require(digest(out/'model.run')==r['sha'] and digest(out/'main')==r['stream'], 'rebuild')
        return
    print('plan   main packed    ELF  saved   shared floor  severe floor (ideal bytes)')
    for r in sorted(data['rows'],key=lambda r:r['total']):
        print(f"{r['plan']:4} {r['main']:6} {r['packed']:6} {r['total']:6} {569117-r['total']:6}"
              f" {r['shared_min_micro']/1e6:14.3f} {r['hard_min_micro']/1e6:13.3f}")


if __name__=='__main__':
    main()
