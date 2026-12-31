"""Check the full-stream experiment and bind the Lean costs to its receipts."""
from pathlib import Path
import json
import subprocess
import sys
import time

import minarc as m


def read(path):
    return json.loads(path.read_text())


def audit(root,name):
    folder = root/(name+'-new')
    row = read(folder/'encode.json')
    t = time.monotonic()
    chk = subprocess.run([root/'verify', root/(name+'.events'), root/(name+'.log'),
                          root/(name+'.candidates'),folder/'selected'],
                         check=True,capture_output=True,text=True)
    wall = time.monotonic()-t
    count,packet = map(int,chk.stdout.split())
    assert count==len(row['ledger']) and packet==row['winner']['packet']
    times = chk.stderr.split()
    assert times[0]=='cpu_s' and times[2]=='rss_KiB'
    weights = dict(verified=count,winning_packet=packet,cpu=float(times[1]),
                   wall=wall,peak_kib=int(times[3]))
    check = subprocess.run([sys.executable,m.ROOT/'check_controller.py',root/name,
                           folder/'encode.json'],check=True,capture_output=True,text=True)
    audit = dict(weights=weights,pages=json.loads(check.stdout))
    (folder/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(name,audit,flush=True)


def certificate(r):
    name = r['source']
    o = r['overhead']
    groups = ''.join(' + '+str(g['bytes']) for g in o['specialized'])
    prices = ', '.join(f"({p['side']},{p['body']})" for p in r['ledger'])
    terms = [v for k,v in r['offers'].items() if k!='geometry']
    terms.extend([r['splice_min'],r['audit']['pages']['shallow_member']])
    return f'''def {name}Fixed := 48 + 40 + {o['regional']}{groups}
def {name}Prior := 88 + best {terms[0]} {terms[1:]}
def {name}Prices : List (Nat × Nat) := [{prices}]
theorem {name}Minimum :
    {name}Prior = {r['prior']} ∧
    best {name}Prior ({name}Prices.map (archive {name}Fixed)) = {r['bytes']} ∧
    archive {name}Fixed ({r['winner']['side']},{r['winner']['body']}) = {r['bytes']} := by
  decide'''


def validate(row):
    fixed = row['overhead']['fixed']
    old = next(t for t in read(m.ROOT/'evidence/controller.json')['results']
               if t['source']==row['source'])
    assert old['bytes']==row['prior']==fixed+row['prior_packet']
    assert row['overhead']['header']==48 and row['overhead']['frame']==40
    assert fixed==88+row['overhead']['regional']+sum(g['bytes'] for g in row['overhead']['specialized'])
    assert old['offers']=={k:v for k,v in row['offers'].items() if k!='geometry'}
    assert old['splice_min']==row['splice_min'] and old['native_stages']==row['cached']
    assert row['pool']['near_bits'] <= row['pool']['best_estimate_bits']+8.0001
    assert old['raw_sha256']==row['raw_sha256']==row['decoded_sha256'] and row['exact']
    assert row['labels_exact'] and row['input_bytes']==old['input_bytes']
    assert row['events']==8*(row['input_bytes']-sum(x['raw'] for x in row['overhead']['specialized']))
    assert row['audit']['pages']['shallow_member']==old['independent']['shallow_member']
    assert row['audit']['weights']['verified']==len(row['ledger'])
    assert len({tuple(x['rates']) for x in row['ledger']})==len(row['ledger'])
    assert row['ledger'][0]['rates']==row['prior_rates']
    assert row['fit']['native_cpu']<=row['fit']['cpu']+0.001
    assert row['fit']['wall']>0
    for p in row['ledger']:
        assert len(bytes.fromhex(p['description']))==p['side']
        assert p['packet']==p['body']+p['side']
        assert (p['mode']==17 and p['side']==6) or (p['mode']==64 and 1<=p['side']<6)
    winner = min(row['ledger'],key=lambda x:x['packet'])
    assert row['winner']==winner and row['bytes']==fixed+winner['packet']<row['prior']
    assert row['audit']['weights']['winning_packet']==winner['packet']
    assert row['bytes']==88+min(row['offers'].values())
    assert abs(sum(x['cpu'] for x in row['cached'])-row['prior_cpu'])<1e-5
    assert abs(row['encode_cpu']-row['prior_cpu']-row['fit']['cpu']-row['frame']['cpu'])<1e-5


def collect(root,build=None):
    """Use the benchmark reader for decode costs and inventory the integrated build separately."""
    build = build or m.CORE
    control = read(m.ROOT/'evidence/controller.json')
    images = read(m.ROOT/'evidence/image-refinement.json')
    baseline = dict(control['components'])
    # The controller ledger predates the concurrent Walsh CLI change.
    # The unchanged front end is the same on both sides of the rebase.
    baseline['minarc.py']=(m.ROOT/'minarc.py').stat().st_size
    for key in ('core/joint','core/joint_read'):
        assert baseline[key]==images['base']['components'][key]
        baseline[key]=images['trial']['components'][key]
    def tool(k):
        return build/Path(k).name if k in ('core/joint','core/joint_read') else m.ROOT/k
    comp = {k:tool(k).stat().st_size for k in control['components']}
    hashes = {k:m.digest(tool(k)) for k in control['native_hashes']}
    for key,sha in hashes.items():
        if key not in ('core/joint','core/joint_read'):
            assert sha==control['native_hashes'][key]
    report = dict(base='9b696eaacd5af6e295f9fc304c24f21b3df980f7',
                  integrated_base='e5e3c48a6b9f6e3019c4a1a2aee3fe9fcd11fc10',
                  baseline_components=baseline,
                  scope='One 8 MiB chunk. Cached controller members, splice cuts, shallow V and fully priced additional ordinary-group finalists. Excludes unsent estimates.',
                  platform=control['platform'],threads=1,components=comp,native_hashes=hashes,
                  prior_reader=sum(baseline[k] for k in ('core/joint_read','core/restore','minarc.py','bank_codec.py')),
                  prior_install=sum(baseline.values()),
                  reader=sum(comp[k] for k in ('core/joint_read','core/restore','minarc.py','bank_codec.py')),
                  install=sum(comp.values()),corpora={})
    if (root/'joint_read').exists() and (root/'joint').exists():
        report['benchmark_binaries']={key:dict(bytes=(root/key).stat().st_size,sha256=m.digest(root/key))
                                      for key in ('joint','joint_read')}
    for name in ('Calgary','Canterbury'):
        d = root/(name+'-new')
        r = read(d/'result.json')
        r['audit']=read(d/'audit.json')
        if r['fit']['wall'] is None:
            wall, full = map(float,(root/(name+'.timing')).read_text().split())
            r['encode_cpu']+=full-r['fit']['cpu']
            r['fit'].update(wall=wall,native_cpu=r['fit']['cpu'],cpu=full)
        latest = next(t['trial'] for t in images['rows'] if t['source']==name)
        start = next(t for t in control['results'] if t['source']==name)
        assert latest['archive']==start['archive_sha256'] and latest['exact']
        r['integrated_image_stage']=latest['encode']
        r['integrated_encode_cpu']=r['encode_cpu']-r['cached'][-1]['cpu']+latest['encode']['cpu']
        assert m.digest(d/'selected')==r['archive_sha256'] and m.digest(d/'recovered')==r['raw_sha256']
        r['pipeline_cpu']=r['encode_cpu']+r['decode']['cpu']+r['compare_cpu']
        r['audit_cpu']=r['trace_audit']['cpu']+sum(x['cpu'] for x in r['audit'].values())
        validate(r)
        report['corpora'][name]=r
        print(certificate(r))
    (root/'geometry.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    base = Path(sys.argv[1]).resolve()
    if len(sys.argv)>2 and sys.argv[2]=='--build':
        collect(base,Path(sys.argv[3]))
    elif len(sys.argv)>2:
        audit(base,sys.argv[2])
    else:
        collect(base)
