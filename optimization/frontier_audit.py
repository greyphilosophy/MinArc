"""Inspect the V program space or replay an independently checked page certificate."""
import argparse
import json
from pathlib import Path

from . import bitpack
from .frontier import decision, search
from .frontier_check import verify
from .transforms import LAGS, NAMES, OPS, MAX_DEPTH, reach, run, step


def _describe(path):
    return [NAMES[i] for i in path]


def first_steps(data, depth, limit=None):
    """Which first instructions can improve on the untransformed page?

    Solve each restriction independently. Global equivalence pruning alone
    would lose information about alternative first instructions.
    """
    identity = 1 + bitpack.quote(data, len(data))[0]
    if depth < 1:
        return []
    rows = []
    for op in OPS:
        branch = search(step(data,op),depth-1,limit)
        lo, hi = branch.lower+1, branch.upper+1
        rows.append(dict(first=NAMES[op], lower=lo, upper=hi, gap=hi-lo,
                         improves_identity=decision(lo,hi,identity-1),
                         witness=[NAMES[op]]+_describe(branch.path)))
    return sorted(rows, key=lambda row: row['upper'])


def _lean_op(op):
    if op < 16:
        return ('.delta ' if op < 8 else '.xorLag ') + str(LAGS[op%8])
    return '.' + NAMES[op]


def lean(data, cert, groups, concrete=False):
    """Group by depth and evidence kind, retaining each class minimum."""
    low, high = cert['lower'], cert['upper']
    rows = []
    for (d, measured), price in sorted(groups.items()):
        floor, amount = (0, f'some {price}') if measured else (price-d-1, 'none')
        rows.append(f'⟨{d+1},0,{floor},{amount}⟩')
    lines = ['import proofs.TransformPage', 'open MinArc.Frontier',
             'set_option maxHeartbeats 4000000', 'set_option maxRecDepth 16000',
             'def ledger : List Entry := [' + ', '.join(rows) + ']',
             f'example : Bracket ledger {low} {high} := by apply checkSound; decide +kernel']
    if concrete:
        ops = ', '.join(map(_lean_op, bytes.fromhex(cert['winner'])))
        lines.extend(['namespace MinArc.TransformPage', 'open TransformBytes',
                      f'def input : Bytes := {list(data)}',
                      f'def path : List Op := [{ops}]',
                      f'example : proved input path {cert["depth"]} {low} {high} := by',
                      '  apply sound', '  decide +kernel', 'end MinArc.TransformPage'])
    return '\n'.join(lines) + '\n'


def _read(path):
    with path.open('rb') as f:
        raw = f.read(bitpack.LIMIT+1)
    if not 1 <= len(raw) <= bitpack.LIMIT:
        raise ValueError('supply one page of 1..4096 bytes')
    return raw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--depth',type=int,choices=range(MAX_DEPTH+1))
    p.add_argument('--limit',type=int, help='full evaluations per search, identity free')
    p.add_argument('--goal',type=int, help='maximum page record bytes')
    p.add_argument('--target',type=Path, help='exact desired transformed bytes')
    p.add_argument('--branches',action='store_true',help='analyze each first opcode separately')
    io = p.add_mutually_exclusive_group()
    io.add_argument('--save',type=Path, help='write a new JSON search certificate')
    io.add_argument('--verify',type=Path, help='check a saved certificate instead of searching')
    p.add_argument('--lean',type=Path,help='write a new grouped Lean ledger')
    p.add_argument('--concrete',action='store_true',help='include input bytes and full Lean menu check')
    args = p.parse_args()
    if args.concrete and not args.lean:
        p.error('--concrete needs --lean')
    if args.verify and (args.depth is not None or args.limit is not None):
        p.error('--verify uses the saved search and its depth')
    try:
        raw = _read(args.source)
        if args.verify:
            cert = json.loads(args.verify.read_text())
            stats = {}
        else:
            depth = args.depth if args.depth is not None else 2
            result = search(raw,depth,args.limit,True)
            cert, stats = result.certificate, result.stats
        groups = verify(raw,cert)
        depth = cert['depth']
        lo, hi = cert['lower'], cert['upper']
        info = dict(depth=depth, lower=lo, upper=hi, gap=hi-lo, verified=True,
                    identity=1+bitpack.quote(raw,len(raw))[0],
                    winner=_describe(bytes.fromhex(cert['winner'])), **stats)
        if args.goal is not None:
            info['goal'] = decision(lo,hi,args.goal)
        if args.target:
            target = _read(args.target)
            witness = reach(raw,target,depth)
            if witness is not None and run(raw,witness) != target:
                raise ValueError('target replay failed')
            info['target'] = dict(reachable=witness is not None,
                                  shortest=None if witness is None else _describe(witness))
        if args.branches:
            info['branches'] = first_steps(raw,depth,args.limit)
        if args.save:
            with args.save.open('x') as out:
                json.dump(cert,out,sort_keys=True)
        if args.lean:
            with args.lean.open('x') as out:
                out.write(lean(raw,cert,groups,args.concrete))
        print(json.dumps(info))
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == '__main__':
    main()
