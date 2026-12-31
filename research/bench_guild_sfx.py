"""Price complete standalone images, including every decoder byte."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from research.bench_guild import samples


def measure(name, data):
    with tempfile.TemporaryDirectory() as folder:
        src, exe = (Path(folder)/p for p in ('input', 'image'))
        src.write_bytes(data)
        report = json.loads(subprocess.check_output(
            [sys.executable, 'minarc.py', 'sfx', src, exe, '--lean']))
        src.unlink()
        if subprocess.check_output([exe], cwd='/', env={}) != data:
            raise ValueError('standalone replay failed')
        rows = report['candidates']
        old = min((r for r in rows if not r['name'].startswith('guild')),
                  key=lambda r: r['bytes'])
        guild = min((r for r in rows if r['name'].startswith('guild')),
                    key=lambda r: r['bytes'])
        winner = min(rows, key=lambda r: r['bytes'])
        if winner['bytes'] != exe.stat().st_size:
            raise ValueError('size mismatch')
        return dict(name=name, prior=old['name'], prior_bytes=old['bytes'],
                    guild=guild['name'], program=guild['program'],
                    guild_bytes=guild['bytes'], saved=old['bytes']-winner['bytes'],
                    **report)


if __name__ == '__main__':
    for name, data in samples():
        print(json.dumps(measure(name, data)), flush=True)
