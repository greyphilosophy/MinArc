"""Cross-check the 63 linked prices against the successful standalone replay."""
from pathlib import Path
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ELF = '68fcdbfbb2383e93c0b53037543c5cc92a288c0df163b0606d5a2ec036da6244'
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def evidence():
    return {name: json.loads((HERE / 'evidence' / (name + '.json')).read_text())
            for name in ('receipt', 'meter', 'joint', 'history/search')}


def require(condition):
    if not condition:
        raise ValueError('Calgary evidence mismatch')


def audit(data):
    ledger, receipt = data['joint'], data['receipt']
    require(hashlib.sha256((HERE / 'Joint.lean').read_bytes()).hexdigest() == ledger['source'])
    plans = {r['name']: r for r in data['history/search']['rows']}
    require(len(plans) == 21 and len(ledger['rows']) == 63)
    pairs = {(r['name'], r['loader']) for r in ledger['rows']}
    require(pairs == {(n, l) for n in plans for l in (1094, 1091, 1086)})
    for row in ledger['rows']:
        original = plans[row['name']]
        require(row['main'] == original['main'] and row['plan'] == original['plan'])
        require(row['total'] == row['main'] + row['packed'] + row['loader'] + 61758)
    winner = min(ledger['rows'], key=lambda x: x['total'])
    require(winner == ledger['minimum'] and winner['sha'] == ELF == receipt['elf'])
    require(receipt['size'] == winner['total'] == 572801)
    require(receipt['status'] == 'PASS' and receipt['exit'] == data['meter']['exit'] == 0)
    require(receipt['stderr_bytes'] == 0 and receipt['output'] == OUTPUT)
    manifest = (HERE.parents[1] / 'calgary.sha256').read_text().splitlines()
    require(len(receipt['files']) == len(manifest) == 14)
    offset = 0
    for line, item in zip(manifest, receipt['files']):
        digest, name = line.split()
        require(item['file'] == name and item['sha256'] == digest)
        require(item['equal'] is True and item['offset'] == offset and item['size'] > 0)
        offset += item['size']
    require(offset == receipt['bytes'] == 3141622)
    return winner['total']


if __name__ == '__main__':
    size = audit(evidence())
    if len(sys.argv) == 2:
        blob = Path(sys.argv[1]).read_bytes()
        require(len(blob) == size and hashlib.sha256(blob).hexdigest() == ELF)
    print('Verified recorded minimum and replay receipt for', size, 'bytes')
