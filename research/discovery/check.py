"""Check the published ledger, recompute discovery and replay a supplied winner."""
import json
from pathlib import Path
import subprocess
import sys

from bench import discover, sfx


def check(report, corpus, exe):
    parts = []
    for name, size, digest in report['files']:
        data = (corpus/name).read_bytes()
        if len(data) != size or sfx.sha(data) != digest:
            raise ValueError(name)
        parts.append(data)
    raw = b''.join(parts)
    if len(raw) != report['size'] or sfx.sha(raw) != report['source']:
        raise ValueError('source')
    rows = report['rows']
    routes = [('identity', raw, b'', 0), *discover(raw)]
    for row, (name, _, plan, gain) in zip(rows, routes, strict=True):
        if (row['name'] != name or report['plans'][name] != plan.hex()
                or row['selectors'] != len(plan) or row['proxy_payload_gain'] != gain
                or row['total'] != row['payload'] + len(plan) + row['reader']
                or row['recovered'] != report['source']):
            raise ValueError(name)
    best = min(rows, key=lambda r: r['total'])
    if (report['winner'] != best['name'] or exe.stat().st_size != best['total']
            or sfx.sha(exe.read_bytes()) != best['sha256']):
        raise ValueError('winner')
    if subprocess.check_output([exe.resolve()], cwd='/', env={}) != raw:
        raise ValueError('decode')
    print('Verified plans, ledger and standalone output')


if __name__ == '__main__':
    check(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]), Path(sys.argv[3]))
