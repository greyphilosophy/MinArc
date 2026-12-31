"""Check the actual hand-off to the Calgary decoder and certify the finite menu."""
from pathlib import Path
import tempfile
import json
import subprocess as sp
from .search import BASE, N, choose, clock, elapsed, menu, parse_masks, require, sha, target, write
import time, sys, os

def handoff(elf):
    # Observe our own child after the second exec. No modification of its image.
    with tempfile.TemporaryDirectory() as name:
        p=Path(name)/'winner'
        p.write_bytes(elf)
        p.chmod(0o700)
        with sp.Popen(['./winner'],cwd=name,stdin=sp.DEVNULL,stdout=sp.DEVNULL,env={}) as child:
            try:
                deadline=time.monotonic()+90
                path=Path(f'/proc/{child.pid}/exe')
                while time.monotonic()<deadline and child.poll() is None:
                    try:
                        if os.readlink(path).startswith('/memfd:'):
                            return path.read_bytes()
                    except FileNotFoundError:
                        pass
                    time.sleep(.01)
                raise RuntimeError('inner handoff unavailable')
            finally:
                if child.poll() is None: child.kill()
                child.wait()

def compare(base,winner,corpus):
    t=clock()
    raw,manifest=target(corpus)
    a=base.read_bytes()
    b=winner.read_bytes()
    require(sha(a)==BASE,'control')
    inner=handoff(a)
    require(inner==handoff(b) and len(inner)==N+len(a)-14229,'handoff')
    return dict(control=sha(a),winner=sha(b),inner=sha(inner),output=sha(raw),
                manifest=manifest,cost=elapsed(t))

def certify(out):
    p,d,h=[json.loads((out/(n+'.json')).read_text()) for n in ('prefix','direct','handoff')]
    require(p['manifest']==d['manifest']==h['manifest'] and p['inner']==h['inner'],'inputs')
    require(h['control']==BASE and h['winner']==sha((out/'final').read_bytes()),'handoff')
    masks=parse_masks((out/'control').read_bytes()[998:1102])
    require(sha((out/'control').read_bytes())==BASE,'base')
    require([x['name'] for x in p['rows']]==[m[0] for m in menu(masks)],'coverage')
    require([(x['mode'],x['fix']) for x in d['rows']]==[(m,0) for m in range(6)]+[(5,1),(5,2)],'direct')
    a=json.loads((out/'adaptive.json').read_text())
    require(a['manifest']==p['manifest'] and
            [(x['mode'],x['fix']) for x in a['rows']]==[(1,3),(1,4),(5,3),(5,4)],'adaptive')
    d['rows'].extend(a['rows'])
    for x in d['rows']:
        require(x['size']==x['reader']+x['packet'] and x['output']==p['output']==h['output'],'direct cost')
    from .refine import proposals
    extra=json.loads((out/'refine.json').read_text())['rows']
    require([r['name'] for r in extra]==[s[0] for s in proposals(p['rows'],masks)],'refinement')
    require(p['winner']==choose([r['size'] for r in p['rows']]),'screen winner')
    p['rows'].extend(extra)
    from .spacing import extended
    spacing=json.loads((out/'spacing.json').read_text())['rows']
    require([r['name'] for r in spacing]==[s[0] for s in extended(masks)],'spacing')
    p['rows'].extend(spacing)
    for x in p['rows']:
        require(x['size']==x['reader']+x['packet']+x['digits']+p['tail'],'prefix cost')
    costs=[x['size'] for x in p['rows']+d['rows']]
    k=choose(costs)
    require(p['rows'][k]['hash']==h['winner'] and
            (out/'final').stat().st_size==costs[k],'minimum')
    source=f"""import Std
namespace Moving
def measured : List Nat := {costs}
set_option maxRecDepth 4096
theorem attained : measured[{k}]? = some {costs[k]} := by decide
theorem lower : measured.all (fun x => decide ({costs[k]} ≤ x)) = true := by decide
end Moving
"""
    (out/'Minimum.lean').write_text(source)
    print(k,costs[k],p['rows'][k]['name'],len(costs))

if __name__=='__main__':
    out,corpus=map(Path,sys.argv[1:])
    write(out/'handoff.json',compare(out/'control',out/'final',corpus))
    certify(out)
