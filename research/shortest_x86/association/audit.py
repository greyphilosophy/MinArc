"""Check the measured matrix and bind the Lean price list to the receipts."""
from pathlib import Path
import json
from .models import PLANS
from .run import select

ROOT = Path(__file__).resolve().parent


def proof(rows):
    winner = select(rows)
    key = lambda row: (row['name'], row['columns'])
    def pair(row):
        return f"({row['main']}, {row['packed']})"
    prices = ',\n  '.join(pair(x) for x in sorted(rows, key=key))
    return f"""import Association
namespace Association

-- Sorted by plan name, non-column layout first within each pair.
def measured : List (Nat × Nat) := [
  {prices}]

theorem measured_minimum :
    {pair(winner)} ∈ measured ∧
    ∀ r ∈ measured, {winner['total']} ≤ cost r := by
  exact minimum measured {pair(winner)} (by decide) (by decide)

end Association
"""


def audit():
    rows = json.loads((ROOT/'results.json').read_text())['rows']
    winner = select(rows)
    for plan in PLANS:
        a, b = (r for r in rows if r['name'] == plan)
        for field in ('main', 'forecast', 'groups'):
            if a[field] != b[field]:
                raise ValueError('layout changed the stream')
        if a['geo'] != 42267 or b['geo'] != 42267:
            raise ValueError('unexpected GEO charge')
        if sum(x['coded'] for x in a['groups']) != 18022496 - 8064:
            raise ValueError('incomplete trace')
    native = json.loads((ROOT/'native.json').read_text())
    if not (native['sha'] == winner['sha'] and native['exact'] is True and
            native['native'] is True and native['status'] == 0 and
            native['size'] == 3141622 and native['output'] ==
            '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'):
        raise ValueError('missing exact native witness')
    if proof(rows) != (ROOT/'Prices.lean').read_text():
        raise ValueError('stale Lean price list')
    return winner


if __name__ == '__main__':
    print(audit()['total'])
