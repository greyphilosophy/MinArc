"""Recurrence vote on the pinned width-64 recall reader."""
import json
import subprocess
from pathlib import Path
from ..compact_routes.proof import CONTROL
from ..five_experts.model import generate
from ..tempering import audit
from ..tempering.global_fit import configure
from ..tempering.build import link, r
from ..word_retention.models import once

HERE = Path(__file__).resolve().parent
TRACE = 'd88f3e6c0ac3211c453cd3a01aa478633c4561eb32c98383361e15c44cad8f30'
PLANS = [(s,b,p) for s in range(1,14) for b in range(2) for p in range(2)]


def select(costs):
    return min((n,i) for i,n in enumerate(costs))


def specialize(reader, plan):
    prefix = (r.X/'joint_windows/router.h').read_text().split('struct Router {')[0]
    header = prefix+'}\n'+(HERE/'vote.h').read_text()
    args = ','.join(map(str,plan))
    src = once(reader,'class Der{',header+f'\nstatic FibVote<{args}> fib;\nclass Der{{')
    src = once(src,'post.forecast(pr)*2','fib.predict(post.forecast(pr))*2')
    return once(src,'post.learn(y);pru();','fib.learn(y,predicted>=0);post.learn(y);pru();')


def price(w,packet,src):
    from struct import unpack_from
    from ..classes.transform_classes import safe
    from ..tempering.build import compile_inner
    inner,payload = compile_inner(w,packet,True,src,493023)
    masks = min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda x:x['total'])
    words = r.parse_masks(bytes.fromhex(masks['digits']))
    elf,packed,count = r.outer(w,inner,payload[4800:],words)
    # Long payloads can place the filter across a 64 KiB boundary.
    start = unpack_from('<I',elf,0x349)[0]+5
    end = unpack_from('<I',elf,0x31c)[0]
    if safe(start,end):
        elf = r.compact(elf,words,count)
    else:
        packed += 18
    main = (w/'main').stat().st_size
    r.check(len(elf)==61369+packed+main and r.handoff(elf)==inner)
    return elf,dict(geo=42267,columns=True,main=main,packed=packed,total=len(elf),
                    sha=r.sha256(elf).hexdigest())


def measure(w,control,forecast):
    start = r.clock()
    w.mkdir()
    raw = control.read_bytes()
    r.check(r.sha256(raw).hexdigest()==CONTROL and len(raw)==569173)
    r.check(r.sha256(forecast.read_bytes()).hexdigest()==TRACE)
    packet = r.handoff(raw)[-(42267+493023+22826):]
    (w/'side').write_bytes(packet[-22826:-18253])
    header = configure(w,audit.read('descent')['winner'],audit.read('pool')['params'],64)
    (w/'composition.h').write_text(header)
    src,trie = generate('recall')
    (w/'backoff.h').write_text(trie)
    original = (w/'reader').read_text()
    (w/'main').write_bytes(packet[42267:-22826])
    elf,base = link(w,packet,True,src,old_main=493023)
    r.check(elf==raw)
    (w/'plans.inc').write_text(''.join(
        f'case {i}: run<{s},{b},{p}>(); break;\n' for i,(s,b,p) in enumerate(PLANS)))
    subprocess.run(['g++','-O3','-I',w,HERE/'replay.cpp','-o',w/'replay'],check=True)
    data = dict(base=base,setup=r.elapsed(start),rows=[])
    for i,plan in enumerate(PLANS):
        t = r.clock()
        (w/'reader').write_text(specialize(original,plan))
        with forecast.open('rb') as f:
            count = int(subprocess.check_output([w/'replay',str(i)],cwd=w,stdin=f))
        elf,row = price(w,packet,src)
        (w/f'{i}.run').write_bytes(elf)
        data['rows'].append(dict(row,plan=plan,changed=count,cost=r.elapsed(t)))
        (w/'grid.json').write_text(json.dumps(data,indent=2)+'\n')
        print(plan,row['main'],row['packed'],row['total'],count,flush=True)
    return data


def validate(data):
    base = data['base']
    r.check((base['sha'],base['main'],base['packed'],base['total']) ==
            (CONTROL,493023,14781,569173))
    rows = data['rows']
    r.check([tuple(row['plan']) for row in rows]==PLANS)
    for row in [base,*rows]:
        r.check(row['columns'] is True and row['geo']==42267)
        r.check(all(type(row[k]) is int and row[k]>0 for k in ('main','packed','total')))
        r.check(row['total']==61369+row['main']+row['packed'])
        r.check(len(bytes.fromhex(row['sha']))==32)
    for row in rows:
        r.check(0<row['changed']<=r.N-8064)
    return select([row['total'] for row in rows])


def certificate(data):
    best,i = validate(data)
    values = ',\n  '.join(f"(({s},{b},{p}),{row['main']},{row['packed']})"
                           for (s,b,p),row in zip(PLANS,data['rows'],strict=True))
    return f"""import Champion
namespace FibChampion
def charges : List ((Nat × Nat × Nat) × Nat × Nat) := [
  {values}]
def totals := charges.map fun x => price x.2.1 x.2.2
theorem coverage : charges.map Prod.fst = plans ∧ plans.Nodup ∧ plans.length = 52 := by
  decide
theorem attained : totals[{i}]? = some {best} ∧
    totals.all (fun n => decide ({best} ≤ n)) = true := by decide
theorem minimum (n : Nat) (h : n ∈ price 493023 14781 :: totals) :
    {min(569173,best)} ≤ n := by
  rcases List.mem_cons.mp h with h | h
  · rw [h]
    decide
  · have hmin : {best} ≤ n := of_decide_eq_true (List.all_eq_true.mp attained.2 n h)
    omega
end FibChampion
"""


def check(data):
    from ..suffix.audit import verify_native
    from ..suffix.runner import cpu
    best,i = validate(data)
    verify_native(data['base'], data['control'])
    verify_native(data['rows'][i],data['native'])
    if "pilot" in data:
        verify_native(data["rows"][PLANS.index((6,1,1))], data["pilot"])
    r.check((HERE/'Charges.lean').read_text()==certificate(data))
    return dict(best_vote=best,plan=data['rows'][i]['plan'],minimum=min(569173,best),
                search_cpu=cpu(data['setup'])+sum(cpu(row['cost']) for row in data['rows']),
                control_cpu=cpu(data['control']['cost']),vote_cpu=cpu(data['native']['cost']))


def main():
    import argparse
    from ..champions.native import verify_pinned
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    commands.add_parser('audit')
    bench = commands.add_parser('bench')
    for key in ('folder','control','forecast','calgary'):
        bench.add_argument(key,type=lambda p:Path(p).resolve())
    args = parser.parse_args()
    if args.action=='audit':
        data = json.loads((HERE/'results.json').read_text())
    else:
        w = args.folder
        data = measure(w,args.control,args.forecast)
        best,i = validate(data)
        verify_pinned(args.control,args.calgary,w/'control.json',569173,CONTROL)
        verify_pinned(w/f'{i}.run',args.calgary,w/'native.json',best,data['rows'][i]['sha'])
        for key in ('control','native'):
            data[key] = json.loads((w/f'{key}.json').read_text())
        (w/'results.json').write_text(json.dumps(data,indent=2)+'\n')
        (w/'Charges.lean').write_text(certificate(data))
    print(json.dumps(check(data),indent=2))
