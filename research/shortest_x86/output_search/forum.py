"""Price five causal corrections separately and jointly on direct model 9."""
import argparse
import json
import tempfile
from pathlib import Path
from multiprocessing import Pool
from predict import build, calgary, digest, clock, elapsed
import resource

MASKS = (0, 1, 2, 4, 8, 16, 31)


def trial(job):
    mask, data, out = job
    with tempfile.TemporaryDirectory() as tmp:
        flags = [f'-DFORUM={mask}'] if mask else []
        image, row = build(Path(tmp), data, data, 9, False, definitions=flags)
    (out/f'{mask}.run').write_bytes(image)
    row.update(mask=mask, peak_child_kib=resource.getrusage(-1).ru_maxrss)
    print(mask, row['bytes'], flush=True)
    return row


def main():
    start = clock()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    data = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    if not 0 < len(data) < 1 << 24:
        parser.error('expected 1..16777215 bytes')
    args.out.mkdir()
    with Pool(3, maxtasksperchild=1) as pool:
        rows = pool.map(trial, [(k, data, args.out) for k in MASKS])
    winner = min(rows, key=lambda r: r['bytes'])
    report = dict(target=digest(data), rows=rows, winner=winner['mask'],
                  elapsed=elapsed(start))
    (args.out/'forum.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
