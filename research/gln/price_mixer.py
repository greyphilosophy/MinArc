"""Replay the discrete minimum from an eight-image mixer report."""
from mixer import ROOT, MASKS, Path, json, sfx, sys, tempfile


def replay(record):
    rows = record['rows']
    if [r['mask'] for r in rows] != list(MASKS):
        raise ValueError('wrong subset schedule')
    terms = []
    for row in rows:
        if any(type(row[k]) is not int or row[k] < 0 for k in ('total', 'payload', 'overhead')):
            raise ValueError('invalid byte counts')
        if (row['total'] != row['payload'] + row['overhead'] or
                row['name'] != MASKS[row['mask']] or row['recovered_sha256'] != record['sha256']):
            raise ValueError('inconsistent trial')
        terms.append(f"⟨rename identity, {row['payload']}, {row['overhead']}⟩")
    best = min(rows, key=lambda row: row['total'])
    if record['winner'] != best['name']:
        raise ValueError('winner mismatch')
    source = (ROOT/'research/gln/Gln.lean').read_text().split('open Gln in')[0]
    source += f"""
open Gln
def first : Offer := {terms[0]}
def others : List Offer := [{','.join(terms[1:])}]
example : cost (best first others) = {best['total']} := by decide
example : ∀ x ∈ first::others, cost (best first others) ≤ cost x := minimum first others
"""
    with tempfile.TemporaryDirectory() as tmp:
        sfx.tool(Path(tmp), 'lean', '--stdin', data=source.encode())
    print('Lean price replay passed', best['name'], best['total'])


if __name__ == '__main__':
    t = sfx.cpu()
    replay(json.loads(Path(sys.argv[1]).read_text()))
    print('Price audit CPU seconds', sfx.cpu()-t)
