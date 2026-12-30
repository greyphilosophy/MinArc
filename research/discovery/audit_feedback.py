"""Check a feedback report and replay a trusted, matching executable in isolation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def sha(data):
    return hashlib.sha256(data).hexdigest()


def audit(report, corpus, executable):
    raw = b''
    manifest = Path(__file__).parents[1]/'calgary.sha256'
    for line in manifest.read_text().splitlines():
        digest, name = line.split()
        part = (corpus/name).read_bytes()
        if sha(part) != digest:
            raise ValueError(name)
        raw += part
    if report['source'] != sha(raw) or report['size'] != len(raw):
        raise ValueError('wrong input stream')
    for row in report['rows']:
        if (row['payload'] + row['selectors'] + row['reader'] != row['total']
                or row['recovered'] != report['source']):
            raise ValueError(row['name'])
    winner = min(report['rows'], key=lambda r: r['total'])
    image = executable.read_bytes()
    if (winner['name'] != report['winner'] or sha(image) != winner['sha256']
            or len(image) != winner['total']):
        raise ValueError('wrong image')
    if subprocess.check_output([executable.resolve()], cwd='/', env={}) != raw:
        raise ValueError('output mismatch')
    print('Calgary ledger, manifest and standalone output verified')


if __name__ == '__main__':
    audit(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]), Path(sys.argv[3]))
