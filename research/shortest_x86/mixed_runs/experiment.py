"""Mixed-radix byte-run continuation on the pinned posterior neural trace."""
from pathlib import Path
from hashlib import sha256
import json
import resource
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
import tempfile
from ..output_search import benford_neural as base
from ..association.models import generate as neural, once
from ..suffix import bench

HERE = Path(__file__).resolve().parent
MODES = [(2,256,1,4),(2,16,1,4),(2,2,1,4),(2,256,0,4)]
TARGET = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def header(mode):
    if mode not in MODES:
        raise ValueError(mode)
    keys = ('FIRST','SECOND','SPLIT','STEP')
    return (''.join(f'#define {key} {n}\n' for key,n in zip(keys,mode,strict=True))
            +(HERE/'model.h').read_text()+''.join(f'#undef {k}\n' for k in keys))


def adapter(mode):
    # Reuse the existing 15-bit replay driver. Both paths call the same functions.
    return header(mode)+"""
namespace bf {
    unsigned predict15(unsigned p) { return runmodel::predict(p); }
    void learn15(unsigned y) { runmodel::learn(y); }
}
"""


def generate(mode, clocks=False):
    src,trie = neural('clocks' if clocks else 'posterior')
    src = once(src,'return v>32767?32767:v;', 'return runmodel::predict(v>32767?32767:v);')
    src = once(src,'void learn(U y){for','void learn(U y){runmodel::learn(y);for')
    return header(mode)+src,trie


def verify(out, row, target):
    image=min(row['images'],key=lambda x:x['total'])
    blob=(out/(image['sha']+'.run')).read_bytes()
    if len(blob)!=image['total'] or sha256(blob).hexdigest()!=image['sha']:
        raise ValueError('image changed')
    with tempfile.TemporaryDirectory(dir=out) as td:
        exe=Path(td)/'reader'
        exe.write_bytes(blob)
        exe.chmod(0o700)
        start=bench.r.clock()
        run=subprocess.run([exe],cwd=td,env={},stdin=subprocess.DEVNULL,capture_output=True,check=True)
        if run.stderr or run.stdout!=target:
            raise ValueError('native mismatch')
        return dict(sha=image['sha'],output=sha256(run.stdout).hexdigest(),
                    size=len(run.stdout),peak_kib=resource.getrusage(-1).ru_maxrss,cost=bench.r.elapsed(start))


def price(out, forecast, incumbent, clocks):
    return base.measure(out,forecast,MODES,incumbent,render=lambda m: generate(m,clocks),
                        correction=adapter,clocks=clocks)


def main(out, forecast, incumbent, corpus):
    target=corpus.read_bytes()
    if sha256(target).hexdigest()!=TARGET:
        raise ValueError('expected Calgary in manifest order')
    clocks=incumbent.stat().st_size==569379
    rows=price(out,forecast,incumbent,clocks)
    for r in sorted(rows,key=lambda r:min(x['total'] for x in r['images'])):
        # Separate process so peak RSS excludes compilation and other decoders.
        with ProcessPoolExecutor(max_workers=1) as worker:
            r['native']=worker.submit(verify,out,r,target).result()
        (out/'verified.json').write_text(json.dumps(rows,indent=2)+'\n')


if __name__=='__main__':
    main(*(Path(s).resolve() for s in sys.argv[1:]))
