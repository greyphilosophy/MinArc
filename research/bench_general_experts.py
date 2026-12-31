"""One complete public CLI round trip, with process-tree CPU and elapsed time."""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t = time.monotonic()
    result = subprocess.run([sys.executable, ROOT/'minarc.py', *args], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    wall = time.monotonic()-t
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if result.stderr:
        raise RuntimeError(result.stderr.decode())
    row = json.loads(result.stdout)
    row.update(process_cpu_s=round(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,5),
               process_wall_s=round(wall,5))
    return row


def bench(source, folder, control=False):
    folder.mkdir()
    wire, restored = folder/'wire', folder/'restored'
    raw = source.read_bytes()
    enc = run('compress',source,wire,'-j','1',*(['--no-experts'] if control else ['--no-joint']))
    data = wire.read_bytes()
    if len(data)!=enc['output_bytes'] or data[:4]!=b'MNA1' or len(raw)>8<<20:
        raise ValueError('expected a single default chunk')
    costs = enc['member_offers'][0]
    if (not control and 'expert' not in costs) or 88+min(costs.values())!=len(data):
        raise ValueError('offer ledger mismatch')
    dec = run('decompress',wire,restored,'-j','1')
    if restored.read_bytes()!=raw:
        raise ValueError('byte mismatch')
    row = dict(input_sha256=hashlib.sha256(raw).hexdigest(), exact=True,
               method=data[88:92].decode('ascii'), header=48, frame=40,
               packet_header=12, arithmetic_with_termination=len(data)-100,
               encode=enc, decode=dec)
    (folder/'receipt.json').write_text(json.dumps(row,indent=2)+'\n')
    print(json.dumps(row))


if __name__=='__main__':
    bench(Path(sys.argv[1]),Path(sys.argv[2]),'--control' in sys.argv[3:])
