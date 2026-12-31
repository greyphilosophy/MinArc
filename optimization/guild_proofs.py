"""Emit Lean obligations for the changed subroutes of an 8 KiB Guild report.

The caller must check the registry semantics and the intermediate width.
This tool never executes a submitted operation or interpolates report text
into Lean. A missing certificate is not evidence of inequivalence.
"""
import argparse
import json
import sys
from pathlib import Path

PLANES = {'planes2': '.two', 'planes4': '.four', 'planes8': '.eight'}
POINTWISE = frozenset('catalog/' + op for op in (
    'gray', 'ungray', 'fold-two', 'unfold-two', 'successor', 'predecessor',
    'rotate-right', 'rotate-left', 'swap-pairs', 'half-turn', 'triangular',
    'zigzag', 'unzigzag')) | {'local/characters/rank_c13_3'}

BYTE_RULES = {
    (('catalog/fold-two',) * 3, ('catalog/unfold-two',)): 'fold_three',
    (('catalog/gray',) * 4, ('catalog/unfold-two',) * 2): 'gray_four',
    (('catalog/ungray',) * 4, ('catalog/unfold-two',) * 2): 'ungray_four',
    (('catalog/gray',) * 2, ('catalog/fold-two',)): 'gray_pair',
    (('catalog/ungray',) * 2, ('catalog/unfold-two',)): 'ungray_pair',
}

IMPORTS = """import proofs.GuildRecipes
open MinArc.Guild MinArc.Guild.Planes
"""


def difference(row):
    a, b = list(row['old']), list(row['new'])
    while a and b and a[-1] == b[-1]:
        a.pop()
        b.pop()
    while a and b and a[0] == b[0]:
        a.pop(0)
        b.pop(0)
    return tuple(a), tuple(b)


def planes(route):
    return '[' + ','.join(PLANES[op] for op in route) + ']'


def obligation(a, b):
    """Return the modeled identity. Lean checks plane sums independently."""
    def split(route):
        rest = [op for op in route if op not in PLANES]
        if len(rest) != 1 or rest[0] not in POINTWISE:
            return None
        i = route.index(rest[0])
        return rest[0], planes(route[:i]), planes(route[i+1:])

    if all(op in PLANES for op in a + b):
        return (f'example (x : Block) : run {planes(a)} x = run {planes(b)} x := '
                'Planes.rewrite _ _ (by decide) x')
    left, right = split(a), split(b)
    if left and right and left[0] == right[0]:
        _, p, q = left
        _, r, s = right
        return (f'example (x : Block) (f : UInt8 → UInt8) : '
                f'run {q} (f ∘ run {p} x) = run {s} (f ∘ run {r} x) := '
                'around _ _ _ _ f (by decide) x')
    rule = BYTE_RULES.get((a, b))
    if rule:
        def apply_ops(route):
            names = {'catalog/fold-two': 'fold', 'catalog/unfold-two': 'unfoldTwo',
                     'catalog/ungray': 'ungray', 'catalog/gray': 'gray'}
            term = 'x'
            for key in route:
                term = f'(Bytes.{names[key]} {term})'
            return term
        return (f'example (x : UInt8) : {apply_ops(a)} = {apply_ops(b)} := '
                f'Bytes.{rule} x')
    if (a, b) == (('bp/1b1454470102070700060d000d010f020d030d040f05',),
                  ('catalog/predecessor',)):
        return """example (xs s : List UInt8) :
  History.trans (History.residual (Tables.stage ∘ Tables.stage ∘ History.oldest))
    History.advance s xs = xs.map (fun x => x - 1) := Tables.predecessor xs s"""
    if (a, b) == (('bp/16064500',), ('bp/170f19',)):
        return """example (f : UInt8 → Nat) (g : Nat → Nat)
  (h : ∀ x, f (Tables.cube x) = g (Tables.span x))
  (h0 : f (Tables.cube 0) = 0) (h1 : f (Tables.cube 1) = 1) :
  History.blockResidual (fun x => UInt8.ofNat (Tables.quotient x)) =
  History.blockResidual (fun x => UInt8.ofNat (f (Tables.cube x))) :=
    (Tables.common_residual f g h h0 h1).symm"""
    return None


def emit(report, out, log):
    if report['width'] != 8192:
        raise ValueError('only 8192-byte windows are modeled')
    print(IMPORTS, file=out)
    unique = {}
    missing = 0
    for i, row in enumerate(report['verified']):
        pair = difference(row)
        proof = obligation(*pair)
        if proof is None:
            print(f'unsupported row {i}', file=log)
            missing += 1
        else:
            unique.setdefault(proof, []).append(i)
    for text, ids in unique.items():
        print('-- rows', *ids, file=out)
        print(text, file=out)
    print(f'{len(report["verified"]) - missing} modeled, {missing} unsupported', file=log)
    return missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    emit(json.loads(args.report.read_text()), sys.stdout, sys.stderr)


if __name__ == '__main__':
    main()
