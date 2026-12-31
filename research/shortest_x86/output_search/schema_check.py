"""Check standalone output, ELF prices and measurements for output-schema."""
import argparse
import json
import tempfile
from pathlib import Path

from distant import choose
from search import calgary, digest, verify


def check(report, data, folder):
    if report['target'] != digest(data):
        raise ValueError('wrong input')
    rows = report['rows']
    names = [r['plan'] for r in rows]
    expected = ['control']+[m for m in ('digits', 'headers', 'counts') if m in report['specs']]
    if names != expected or report['best'] != choose(rows)['plan']:
        raise ValueError('plans or selection')
    for row in rows:
        if (row['source'] != len(data) or row['output'] != report['target']
                or min(row['packet'], row['overhead']) < 0
                or row['bytes'] != row['packet'] + row['overhead']):
            raise ValueError('invalid price or output')
        image = (folder/(row['plan']+'.run')).read_bytes()
        if len(image) != row['bytes'] or digest(image) != row['sha']:
            raise ValueError('changed image')
        with tempfile.TemporaryDirectory() as tmp:
            print(row['plan'], verify(image, data, Path(tmp)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Replay trusted locally built images only')
    parser.add_argument('target', type=Path)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    data = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    check(json.loads((args.folder/'report.json').read_text()), data, args.folder)
