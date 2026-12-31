"""Regenerate programs and check the external prices. No execution of ledger data."""
import argparse
import json
from optimality import check_claim
from pathlib import Path

from invent import HERE, calgary, check, digest, generate, specialize


def audit(data, receipt):
    check_claim(receipt)
    prior = json.loads((HERE/'residual.json').read_text())
    check(prior)
    if digest(data) != receipt['target'] or receipt['target'] != prior['target']:
        raise ValueError('wrong manifest')
    screen = prior['screen']
    base = specialize(data, screen, 'failed')[1]
    header, log = generate(data, screen, 3)
    paired, _ = generate(data, screen, 3, paired=True)
    if json.loads(json.dumps(log)) != receipt['search']:
        raise ValueError('different expression ranking')
    rows = receipt['rows']
    if [row['plan'] for row in rows] != ['control', 'invent', 'paired']:
        raise ValueError('incomplete measurement')
    for code, row in zip((base, header, paired), rows):
        if (digest(code.encode()) != row['header'] or
                row['output'] != receipt['target'] or row['source'] != len(data) or
                min(row['packet'], row['overhead']) <= 0 or
                row['packet'] + row['overhead'] != row['bytes']):
            raise ValueError('inconsistent program or cost')
    best = min(rows, key=lambda row: row['bytes'])
    if (receipt['winner'], receipt['bytes']) != (best['sha'], best['bytes']):
        raise ValueError('invalid incumbent')
    return best


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('--ledger', type=Path, default=HERE/'invent.json')
    args = parser.parse_args()
    print(audit(calgary(args.target), json.loads(args.ledger.read_text())))
