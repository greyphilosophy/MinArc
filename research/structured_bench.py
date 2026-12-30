"""Run the entire SFX menu and check each Calgary file against the winner."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def corpus(folder):
    blocks = {}
    for line in (ROOT/'research/calgary.sha256').read_text().splitlines():
        digest, name = line.split()
        block = (folder/name).read_bytes()
        if hashlib.sha256(block).hexdigest() != digest:
            raise ValueError(f'Calgary digest mismatch for {name}')
        blocks[name] = block
    return blocks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--causal', action='store_true', help='include five causal alternatives')
    parser.add_argument('folder', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    blocks = corpus(args.folder)
    with tempfile.TemporaryDirectory() as td:
        src, regions = Path(td)/'stream', Path(td)/'regions.json'
        src.write_bytes(b''.join(blocks.values()))
        regions.write_text(json.dumps(list(map(len, blocks.values()))))
        exe = args.destination.absolute()
        report = json.loads(subprocess.check_output([
            sys.executable, ROOT/'minarc.py', 'sfx', src, exe, '--regions', regions, '--lean',
            *(['--causal'] if args.causal else [])]))
    recovered = subprocess.check_output([exe], env={}, cwd='/')
    offset = 0
    for name, original in blocks.items():
        if recovered[offset:offset+len(original)] != original:
            raise ValueError(f'recovery failed for {name}')
        offset += len(original)
    if len(recovered) != offset:
        raise ValueError('unexpected trailing output')
    print(json.dumps(dict(report, verified_files=list(blocks)), indent=2))


if __name__ == '__main__':
    main()
