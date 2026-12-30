"""Exact partition search over a byte grid. Run with Lean 4 on PATH."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from core.pack import pack
from minarc import HEADER, FRAME, VARIABLE, MIB, ROOT, check, digest, recover

LIMIT = 1024 * MIB


def encode(data, folder):
    if data.count(data[:1]) == len(data):
        return b'R' + data[:1], {'repeat': 2, 'literal': len(data)+1}
    # All modeled packets carry at least 12 header bytes, a model and
    # eight length-prefixed terminated streams. Tiny literals always win.
    if len(data) <= 40:
        return b'\0' + data, {'literal': len(data)+1}
    source, packet = folder/'raw', folder/'packet'
    source.write_bytes(data)
    receipt = pack(source, packet, all_trees=True)
    check(packet.stat().st_size == min(receipt['options'].values()), 'packet size')
    return packet.read_bytes(), receipt['options']


def search(src, folder, grid):
    length = src.stat().st_size
    cuts = [*range(0, length, grid), length]
    price, prev, edges = [HEADER.size], [], []
    with src.open('rb') as f:
        for j, end in enumerate(cuts[1:], 1):
            best = None
            for i in range(j-1, -1, -1):
                n = end - cuts[i]
                if n > LIMIT:
                    break
                f.seek(cuts[i])
                data = f.read(n)
                check(len(data) == n, 'input changed')
                with tempfile.TemporaryDirectory(dir=folder) as tmp:
                    packet, options = encode(data, Path(tmp))
                for amount in sorted(set(options.values())):
                    edges.append((i, j, FRAME.size + amount))
                cost = FRAME.size + len(packet)
                total = price[i] + cost
                if best is None or total < best:
                    best = total
                    parent = (i, j, cost)
                    (folder/str(j)).write_bytes(packet)
            check(best is not None, 'unreachable grid vertex')
            price.append(best)
            prev.append(parent)
    route = []
    v = len(prev)
    while v:
        route.append(prev[v-1])
        v = route[-1][0]
    return cuts, edges, price, route[::-1]


def certificate(edges, price, route, cuts, archive):
    def rows(items):
        return '[' + ',\n'.join(f'⟨{i},{j},{c}⟩' for i,j,c in items) + ']'
    return (ROOT/'proofs/Optimal.lean').read_text() + f"""
-- Archive SHA-256 {digest(archive)}
-- Byte offsets {cuts}
open MinArc
set_option maxRecDepth 10000
set_option maxHeartbeats 4000000
def measured : List Edge := {rows(edges)}
def chosen : List Edge := {rows(route)}
def prices : List Nat := {price}
theorem archive_optimal : Optimal measured {len(cuts)-1} {archive.stat().st_size} := by
  apply certify measured chosen prices
  all_goals decide +kernel
#print axioms archive_optimal
"""


def compress(src, dest, grid):
    check(1 <= grid <= LIMIT, 'grid must be between 1 and 1073741824 bytes')
    proof = Path(str(dest) + '.lean')
    check(not os.path.lexists(dest) and not os.path.lexists(proof), 'destination exists')
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        folder = Path(td).resolve()
        archive, script = folder/'result', folder/'Certificate.lean'
        original = digest(src)
        cuts, edges, price, route = search(src, folder, grid)
        with archive.open('xb') as out:
            out.write(HEADER.pack(VARIABLE, cuts[-1], LIMIT, bytes.fromhex(original)))
            for i,j,cost in route:
                packet = (folder/str(j)).read_bytes()
                check(len(packet)+FRAME.size == cost, 'frame size')
                out.write(FRAME.pack(cuts[j]-cuts[i], len(packet), hashlib.sha256(packet).digest()))
                out.write(packet)
        check(price[-1] == archive.stat().st_size, 'archive size')
        recover(archive, folder/'decoded', folder, [])
        check(digest(src) == original, 'input changed')
        script.write_text(certificate(edges, price, route, cuts, archive))
        subprocess.run(['lean', str(script)], check=True, cwd=ROOT, stdout=None)
        os.link(script, proof)
        os.link(archive, dest)
        return dict(bytes=price[-1], boundaries=[0]+[cuts[j] for _,j,_ in route],
                    edges=len(edges), sha256=digest(archive))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path)
    cli.add_argument('destination', type=Path)
    cli.add_argument('--grid-bytes', type=int, default=8*MIB)
    args = cli.parse_args()
    if not shutil.which('lean'):
        cli.error('Lean 4 required to check the certificate')
    os.environ.setdefault('OMP_NUM_THREADS','4')
    os.environ.setdefault('OMP_STACKSIZE','32M')
    for key in ('CHECKPOINT','SAVE_REGIONS','MINARC_AUDIT'):
        os.environ.pop(key, None)
    print(json.dumps(compress(args.source, args.destination, args.grid_bytes)))
