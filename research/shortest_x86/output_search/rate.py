"""Search adaptive learning policies using the independent output grammar."""
import argparse
import json
from pathlib import Path
import resource
import tempfile

from specialize import screen
from predict import build, calgary, clock, digest, elapsed

POLICIES = ('fixed', 'age', 'energy', 'error', 'agreement', 'warm', 'specialize', 'competition', 'blend', 'screened')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, help='file or Calgary directory')
    parser.add_argument('out', type=Path, help='new directory')
    args = parser.parse_args()
    start = clock()
    target = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    if not 0 < len(target) < 1 << 24:
        parser.error('expected 1..16777215 bytes')
    args.out.mkdir()
    rows = []
    report = dict(target=digest(target), size=len(target), rows=rows)
    with tempfile.TemporaryDirectory() as tmp:
        for policy, name in enumerate(POLICIES):
            gains = None
            if name == 'screened':
                report['screen'] = screen(target)
                gains = report['screen']['best']
            blob, row = build(Path(tmp), target, target, 9, False, policy=policy, gains=gains)
            rows.append(dict(row, policy=policy, name=name))
            if len(blob) < report.get('bytes', 1<<40):
                (args.out/'winner.run').write_bytes(blob)
                report.update(bytes=len(blob), winner=row['sha'])
            report['total'] = elapsed(start)
            report['peak_KiB_self_child'] = [resource.getrusage(j).ru_maxrss for j in (0,-1)]
            (args.out/'rates.json').write_text(json.dumps(report,indent=2)+'\n')
            print(name,len(blob),row['total'],flush=True)


if __name__ == '__main__':
    main()
