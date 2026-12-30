"""Integration and negative tests for the MNP1 partition certificates."""
import itertools
from pathlib import Path
import subprocess
import sys
import tempfile

from minarc import HEADER, FRAME, ROOT
from optimal import search


def run(*args, ok=True):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    if (result.returncode == 0) != ok:
        raise RuntimeError(result.stdout[-800:] + result.stderr[-800:])
    return result.stdout


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    src = d/'source'
    for name, data, grid, size in [
        ('empty', b'', 32, 48),
        ('tiny', bytes(range(30)), 10, 119),
        ('pair', b'a'*1024 + b'b'*1024, 1024, 132),
        ('model', b'<example>MinArc</example>\n'*100, 4096, None),
    ]:
        src.write_bytes(data)
        archive = d/(name+'.min')
        proof = d/(name+'.min.lean')
        target = d/(name+'.raw')
        result = run(sys.executable, 'optimal.py', src, archive, '--grid-bytes', str(grid))
        assert 'sorryAx' not in result and 'Lean.ofReduceBool' not in result
        assert archive.read_bytes()[:4] == b'MNP1'
        if name=='pair':
            legacy=d/'legacy.min'
            legacy.write_bytes(b'MNA2'+archive.read_bytes()[4:])
            run(sys.executable, 'minarc.py', 'decompress', legacy, d/'legacy.raw')
            assert (d/'legacy.raw').read_bytes() == data
            # A fixed-chunk MNA2 must still reject a short nonfinal member.
            bad=bytearray(legacy.read_bytes())
            bad[12:16]=(1<<20).to_bytes(4,'little')
            legacy.write_bytes(bad)
            run(sys.executable, 'minarc.py', 'test', legacy, ok=False)
        if size is not None:
            assert archive.stat().st_size == size
        else:
            assert archive.read_bytes()[HEADER.size+FRAME.size:][:1] not in (b'R', b'\0')
        run(sys.executable, 'minarc.py', 'decompress', archive, target)
        assert target.read_bytes() == data
        run(sys.executable, 'optimal.py', src, archive, ok=False)
        if name == 'pair':
            # Keep the old route and inject a cheaper direct edge.
            bad = d/'Bad.lean'
            bad.write_text(proof.read_text().replace('List Edge := [', 'List Edge := [⟨0,2,80⟩,', 1))
            assert 'feasible' in run('lean', bad, ok=False)
            # Keep the claimed price but remove the route.
            source = proof.read_text()
            bad.write_text(source[:source.index('def chosen')] +
                           'def chosen : List Edge := []\n' + source[source.index('def prices'):])
            assert 'follows' in run('lean', bad, ok=False)
            broken = bytearray(archive.read_bytes())
            broken[48:52] = bytes(4)
            archive.write_bytes(broken)
            run(sys.executable, 'minarc.py', 'test', archive, ok=False)

    # Exhaust every subset of interior cuts independently of the DP.
    src.write_bytes(b'a'*8 + b'b'*16 + b'c'*8 + b'd'*7)
    cuts, edges, prices, route = search(src, d, 8)
    assert cuts == [0,8,16,24,32,39]
    costs = {}
    for i,j,c in edges:
        costs[i,j] = min(c, costs.get((i,j), c))
    assert len(costs) == 15
    totals = []
    for flags in itertools.product((False,True), repeat=4):
        path = [0]+[i for i,use in enumerate(flags,1) if use]+[5]
        totals.append(48 + sum(costs[a,b] for a,b in itertools.pairwise(path)))
    assert min(totals) == prices[-1] == 48 + sum(c for _,_,c in route)
print('PASS: MNP1 round trips, exhaustive partitions and rejected false certificates')
