"""Learn next-byte embeddings from causal four-byte dictionary matches."""
import json
from pathlib import Path

from . import dual

MODES = ('plain', 'latest', 'continue')


def candidate(data, mode):
    if not 4 <= len(data) <= 1 << 26:
        raise ValueError('expected 4 bytes through 64 MiB')
    return dual.build_plan(data, MODES[mode], (1, 32, 27), verify=True,
                           rate64=7, differ=12, guide=(8, 1),
                           phase=(9, 3, 65536), match_feature=mode)


def search(data):
    rows = []
    best = None
    for mode in range(len(MODES)):
        blob, row = candidate(data, mode)
        rows.append(row)
        if best is None or len(blob) < len(best):
            best = blob
    return best, dict(input_sha256=dual.sfx.sha(data), input_bytes=len(data),
                      selected=min(rows, key=lambda r: r['total'])['name'], rows=rows)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    image, report = search(args.source.read_bytes())
    if args.output:
        dual.standalone.write(args.output, image)
    print(json.dumps(report, indent=2))
