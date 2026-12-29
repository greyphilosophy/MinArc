"""Generate the Lean problem from published region costs, including control."""
import csv
from pathlib import Path


def problem():
    path = Path(__file__).resolve().parents[1] / 'evidence/historical-regions.csv'
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if [int(r['region']) for r in rows] != list(range(15)):
        raise ValueError('missing, repeated or reordered region')
    fields = ('original', 'control', 'proposal', 'selected')
    costs = [[int(row[n]) for n in fields] for row in rows]
    if any(v < 0 for row in costs for v in row):
        raise ValueError('negative byte count')
    # Give every model and every region switch zero cost.
    print('import proofs.Competition')
    print('namespace MinArc.Recorded')
    print('open MinArc.Joint MinArc.Optimize MinArc.Competition')
    print('def menu : Menu := [')
    print(',\n'.join('  [' + ', '.join(f'⟨{v},[]⟩' for v in row) + ']' for row in costs))
    print(']')
    print('def witness : Plan := [' + ','.join(f'⟨{min(r)},[]⟩' for r in costs) + ']')
    print('def prices : Prices := [' + ','.join(f'({min(r)},[])' for r in costs) + ']')
    print("end MinArc.Recorded")


if __name__ == '__main__':
    problem()
