"""Recheck the six archived samples against the fixed residual baseline."""
import csv
import hashlib
import json
from pathlib import Path
import sys

from bank_codec import Bank


def replay(source):
    evidence = Path(__file__).resolve().parent / 'evidence'
    with (evidence/'bank.csv').open() as f:
        rows = list(csv.DictReader(f))
    previous = (evidence/'residual.jsonl').read_text().splitlines()
    for row, prior in zip(rows, map(json.loads, previous), strict=True):
        source.seek(prior['offset'])
        data = source.read(262144)
        if hashlib.sha256(data).hexdigest() != prior['sha256']:
            raise ValueError('unexpected enwik9 sample')
        with Bank() as enc:
            packet, sizes = enc.encode(data)
        with Bank() as dec:
            if dec.decode(packet, len(data)) != data:
                raise ValueError('bank round trip failed')
        # sizes already include the path byte. One header and one frame.
        values = [prior['offset'],prior['residual'],*(v+88 for v in sizes),
                  min(prior['residual'],len(packet)+88)]
        if values != list(map(int,row.values())):
            raise ValueError(f'changed sizes at {prior["offset"]}: {values}')
        print(*values)


if __name__ == '__main__':
    with Path(sys.argv[1]).open('rb') as stream:
        replay(stream)
