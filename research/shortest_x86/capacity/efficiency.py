"""Measure the one-step effect of mixer updates on the archived FIFO traces."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from .architecture import FIXED, INCUMBENT
from .acquisition import UNIT

HERE = Path(__file__).resolve().parent
FIELDS = 'coded improved harmed fixed broken errors after before saved lost'.split()


def check(ok):
    if not ok:
        raise ValueError('inconsistent one-step update evidence')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def compile_stats(work):
    from ..sharing.run import reader_inputs
    reader_inputs(work)
    exe = work/'compare'
    subprocess.run(['g++','-std=c++17','-O3','-I',work,HERE/'efficiency.cpp','-o',exe],check=True)
    return exe


def collect(exe, folder, plan):
    after,before = folder/'after',folder/'before'
    check(digest(after)==plan['trace'])
    with after.open('rb') as f, tempfile.TemporaryDirectory() as tmp:
        output = subprocess.check_output([exe.resolve(),before.resolve()],stdin=f,cwd=tmp).splitlines()
    prefix = json.loads((HERE/'velocity.json').read_text())[plan['name']]
    check(list(map(int,output[0].split()))==[prefix[k] for k in ('first','changed','peak','total')])
    main,delayed = map(int,output[1].split())
    check(main==plan['main'])
    return dict(trace=plan['trace'],paired=digest(before),main=main,delayed=delayed,
                groups=[dict(zip(FIELDS,map(int,line.split()),strict=True)) for line in output[2:]])


def measure(path):
    from .models import render
    from ..suffix.screen import signals
    from .audit import snapshot
    signals(path)
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        exe = compile_stats(w)
        for plan in snapshot()['full']:
            name = plan['name']
            src,trie = render(name)
            (w/'adaptive_expert.h').write_text(src)
            (w/'backoff.h').write_text(trie)
            subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,HERE/'velocity.cpp',
                            '-o',w/'probe'],check=True)
            with path.open('rb') as f,(w/'after').open('wb') as out:
                subprocess.run([w/'probe',w/'before'],stdin=f,stdout=out,check=True)
            result[name] = collect(exe,w,plan)
    return result


def validate_group(g,n):
    check(set(g)==set(FIELDS) and all(type(x) is int and x>=0 for x in g.values()))
    check(g['coded']==n and g['improved']+g['harmed']<=n)
    check(g['fixed']<=min(g['improved'],n-g['errors']))
    check(g['broken']<=min(g['harmed'],g['errors']))
    check(g['before']+g['lost']==g['after']+g['saved'])
    check(g['lost']<=min(g['after'],2*UNIT*g['harmed']))
    check(g['saved']<=min(g['before'],2*UNIT*g['improved']))


def summarize(g,packed,target=INCUMBENT):
    changed = g['improved']+g['harmed']
    net = g['saved']-g['lost']
    floor = FIXED+packed+(g['after']-g['lost']+UNIT-1)//UNIT
    return dict(changed=changed,unchanged=g['coded']-changed,net_q24=net,
                bits_per_change=net/(changed*(1<<24)) if changed else None,
                net_errors_prevented=g['fixed']-g['broken'],
                selective_floor=floor,excluded=floor>target,
                max_extra_bytes_to_tie=target-floor)


def record():
    return json.loads((HERE/'efficiency.json').read_text())


def report(snapshot, evidence):
    check(set(evidence)=={d['name'] for d in snapshot['full']})
    results = {}
    for plan in snapshot['full']:
        name = plan['name']
        row = evidence[name]
        check(row['trace']==plan['trace'] and len(bytes.fromhex(row['paired']))==32)
        groups = row['groups']
        check(len(groups)==2)
        for g,n in zip(groups,(15875936,2138496)):
            validate_group(g,n)
        totals = {k:sum(g[k] for g in groups) for k in FIELDS}
        check(totals['after']==plan['units'])
        check(row['main']==plan['main'] and type(row['delayed']) is int)
        check(totals['before']<=row['delayed']*UNIT)
        packed = min(x['packed'] for x in plan['rows'])
        results[name] = dict(**totals,packed_required=packed,
                             stream_bytes_saved=row['delayed']-row['main'],**summarize(totals,packed))
    return results


if __name__ == '__main__':
    import sys
    print(json.dumps(measure(Path(sys.argv[1])),indent=2))


def certificate(data):
    lines = ['namespace Capacity.Efficiency']
    for i,r in enumerate(report(data,record()).values()):
        saved,lost,after,before = (r[k] for k in ('saved','lost','after','before'))
        tests = [f"{after} + {saved} = {before} + {lost}",
                 f"{r['improved']} + {r['harmed']} + {r['unchanged']} = 18014432",
                 f"{r['fixed']} ≤ {r['improved']}",f"{r['broken']} ≤ {r['harmed']}",
                 f"{r['selective_floor']} = 61369 + {r['packed_required']} + ({after}-{lost}+134217727)/134217728"]
        if r['excluded']:
            tests.append(f"{INCUMBENT} < {r['selective_floor']}")
        else:
            tests.append(f"{r['selective_floor']} ≤ {INCUMBENT}")
        lines.append(f"theorem paired{i} : " + ' ∧ '.join(tests) + ' := by decide')
    return '\n'.join(lines+['end Capacity.Efficiency',''])
