"""Verify the finite prices, control identities and local execution receipts."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
PINS = {'raw': '8a0197cedbb2e383a780fb9ac00951c540b1c8b54795ff2325d996e25b472264',
        'long20': '86c69fb588dd1c41735eb89b354d274ee2a2643f7c810361bcdcb014a8306f06'}
FORECAST = 'e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379'
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def require(condition):
    if not condition:
        raise ValueError('inconsistent shared prediction evidence')


def minimum(rows):
    keys = [(mode, i) for mode in PINS for i in range(48)]
    require([(row['mode'], row['index']) for row in rows] == keys)
    for row in rows:
        require(row['main'] == (493002 if row['mode'] == 'raw' else 492914))
        require(type(row['packed']) is int and row['packed'] > 0)
        require(row['total'] == row['main'] + row['packed'] + 61369)
        require(len(bytes.fromhex(row['sha'])) == 32)
        if row['index'] == 0:
            require(row['sha'] == PINS[row['mode']])
    return min(rows, key=lambda r: r['total'])


def audit():
    rows = json.loads((HERE/'grid.json').read_text())
    best = minimum(rows)
    proof = (HERE/'Sharing.lean').read_text()
    require('def packed : List Nat := ' + str([r['packed'] for r in rows]) + '\n' in proof)
    require(f'def bestIndex : Nat := {rows.index(best)}\n' in proof)
    require(f'def bestSize : Nat := {best["total"]}\n' in proof)
    report = json.loads((HERE/'checks.json').read_text())
    for row in (best, minimum_raw(rows)):
        run = report[row['mode']]
        require(run['sha'] == row['sha'] and run['size'] == 3141622)
        require(run['output'] == OUTPUT and run['native'] and run['exact'] and run['status'] == 0)
        require(report['forecasts'][str(row['index'])] == FORECAST)
    return best


def minimum_raw(rows):
    return min((r for r in rows if r['mode'] == 'raw'), key=lambda r: r['total'])


if __name__ == '__main__':
    print(audit())
