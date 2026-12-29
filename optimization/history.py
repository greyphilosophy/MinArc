"""Replay public byte ledgers without re-encoding the source corpora."""
import csv
import json
from pathlib import Path
from .optimizer import solve, verify

DATA = Path(__file__).resolve().parents[1] / 'evidence'


def table(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def replay():
    verify(solve([5], [[(6, []), (3, [0])]]*2, "closure"))
    triangle = [[(0, [i]), (0, [(i+1)%3])] for i in range(3)]
    for method in ("dual", "branch", "dp"):
        verify(solve([1]*3, triangle, method))
    rows = json.loads((DATA / 'historical-feedback.json').read_text())['rows']
    names = ('original', 'proposal', 'selected')
    regions = table('historical-regions.csv')
    assert len(regions) == 15
    for name in names:
        row = rows[name]
        assert sum(int(r[name]) for r in regions) == row['payload']
        assert row['tree'] + row['payload'] + row['framing'] == row['total']
        assert row['framing'] == 567
    fees = [rows[n]['tree'] for n in names]
    menu = [[(int(r[n]) + (567 if i == 0 else 0), [j])
             for j, n in enumerate(names)] for i, r in enumerate(regions)]
    for method in ('branch', 'dp', 'dual'):
        result = solve(fees, menu, method)
        print('regions', {k:v for k,v in result.items() if k != 'proof'}, flush=True)
        assert result['lower'] <= 167465290 <= result['cost']
        if method != 'dual':
            assert result['optimal'] and result['indices'] == [2]*15
            assert result['pruned' if method == 'branch' else 'hits'] > 0
        verify(result)
    files = table('historical-files.csv')
    assert len(files) == 36
    names = ('flex', 'joint', 'extended')
    assert [sum(int(r[n]) for r in files if r['group'] != 'Edge')
            for n in names] == [56391056, 51812861, 48823764]
    # Single-file archives are independent. Compare closure on two complete
    # alternatives, treating the extended archive as a one-use setup.
    for r in files:
        a,b,c = (int(r[n]) for n in names)
        assert solve([c], [[(min(a,b), []), (0,[0])]], 'closure')['cost'] == min(a,b,c)
    menu = [[(int(r[n]), []) for n in names] for r in files]
    result = solve([], menu, 'dp')
    assert result['removed'] == 72
    assert result['cost'] == sum(min(int(r[n]) for n in names) for r in files)
    print('36 separate archives', result['cost'], flush=True)
    verify(result)


if __name__ == '__main__':
    replay()
