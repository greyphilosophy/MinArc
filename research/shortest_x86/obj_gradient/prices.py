"""Offline factorial evidence and pinned Linux replay."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import tempfile
import time
from .audit import HERE, CONTROL, digest, require
from .expand import PIN, build

EVIDENCE = HERE/'factorial.json'
PROOF = HERE/'JointPrices.lean'
OUTPUT = '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'


def check(rows):
    require([v['plan'] for v in rows] == list(range(-1,45)), 'grid')
    control = rows[0]
    require((control['sha'],control['stream'],control['total'],control['main']) ==
            (PIN,CONTROL,569139,493002), 'control')
    for row in rows:
        key = row['plan']
        require(row['main'] + row['packed'] + 61369 == row['total'], 'ELF')
        require(row['main'] > 450341 and row['packed'] > 4800, 'stream bounds')
        size = 0
        if 0 <= key < 32:
            width = 512 if key & 1 else 64
            heads = 512 if key & 8 else 32
            size = 4*(8192 + (65536 + heads + 258)*width)
        if key >= 32:
            size = 32768 if key < 37 else 16777216
        require(row['network_arrays'] == size, 'dimensions')
        for field in ('sha','stream'):
            require(len(bytes.fromhex(row[field])) == 32, field)
        require(min(row[f] for f in ('wall','child_cpu','peak_kib','obj_cpu')) > 0, 'cost')
    return min(rows,key=lambda v:v['total'])


def interaction(rows, field):
    return sum(v[field]*(-1)**i.bit_count() for i,v in enumerate(rows))


def proof(rows):
    best = check(rows)
    dense = rows[1:33]
    winner = min(dense,key=lambda r:r['total'])
    shortest = min(dense,key=lambda r:r['main'])
    lines = [f"  ⟨{r['main']}, {r['packed']}⟩" for r in rows[1:]]
    result = """import Simultaneous
namespace ObjJoint

-- Indices 0..31 are the complete two-rate cube. 32..44 are readout controls.
def prices : List Price := [
""" + ',\n'.join(lines) + """
]

def price (i : Nat) : Price := prices[i]?.getD base

set_option maxRecDepth 4096
set_option maxHeartbeats 2000000
"""
    result += f"""
theorem denseCertificate :
    prices.length = 45 ∧
    (price {winner['plan']}).total = {winner['total']} ∧
    (price {shortest['plan']}).main = {shortest['main']} ∧
    menu.all (fun p => decide ({winner['total']} ≤ (price p.key).total ∧
      {shortest['main']} ≤ (price p.key).main)) = true := by decide

theorem everyPlan (p : Plan) :
    {winner['total']} ≤ (price p.key).total ∧ {shortest['main']} ≤ (price p.key).main := by
  exact of_decide_eq_true (List.all_eq_true.mp denseCertificate.2.2.2 p (exhaustive p))

theorem minimum :
    (price {best['plan']}).total = {best['total']} ∧
    gap (price {best['plan']}) = {best['total']-569139+9106} ∧
    (base :: prices).all (fun x => decide ({best['total']} ≤ x.total)) = true := by decide

theorem simultaneousBills :
    (price 15).total = {rows[16]['total']} ∧ (price 31).total = {rows[32]['total']} ∧
    cross (fun i => gap (price i)) = {interaction(dense[:16],'total')} ∧
    cross (fun i => gap (price (16+i))) = {interaction(dense[16:],'total')} := by decide

end ObjJoint
"""
    return result


def native(work,cal,row):
    reader = work/str(row['plan'])/'model.run'
    require(digest(reader)==row['sha'], 'unpinned executable')
    raw = bytearray()
    for line in (HERE.parents[1]/'calgary.sha256').read_text().splitlines():
        sha,name = line.split()
        data = (cal/name).read_bytes()
        require(hashlib.sha256(data).hexdigest()==sha, name)
        raw.extend(data)
    with tempfile.TemporaryDirectory() as tmp:
        e = Path(tmp)/'reader'
        e.write_bytes(reader.read_bytes())
        e.chmod(0o700)
        t = time.monotonic()
        proc = subprocess.run([e],cwd=tmp,env={},capture_output=True,stdin=subprocess.DEVNULL)
        u = resource.getrusage(resource.RUSAGE_CHILDREN)
        receipt = dict(sha=row['sha'],status=proc.returncode,
                       output=hashlib.sha256(proc.stdout).hexdigest(),size=len(proc.stdout),
                       exact=proc.stdout==raw and not proc.stderr and proc.returncode==0,
                       wall=round(time.monotonic()-t,3),cpu=round(u.ru_utime+u.ru_stime,3),
                       peak_kib=u.ru_maxrss)
        require(receipt['exact'] and receipt['output']==OUTPUT,'native recovery')
        print(receipt)


def audit(data):
    rows=data['rows']
    require(proof(rows)==PROOF.read_text(),'stale Lean witness')
    for k in ('15','31','38'):
        row=rows[int(k)+1]
        replay=data['native'][k]
        duplicate=data['rebuild'][k]
        require(all(row[f]==duplicate[f] for f in
                    ('sha','stream','main','packed','total','plan')), 'duplicate')
        require(replay['exact'] and replay['sha']==row['sha'] and replay['status']==0
                and replay['output']==OUTPUT and replay['size']==3141622, 'standalone')
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action')
    for cmd in ['build','native']:
        p=sub.add_parser(cmd)
        p.add_argument('root',type=Path,help='inheritance outputs for build, corpus for native')
        p.add_argument('work',type=Path)
        p.add_argument('plan',type=int,choices=range(-1,45))
    args=parser.parse_args()
    data=json.loads(EVIDENCE.read_text())
    rows=audit(data)
    if args.action:
        row=rows[args.plan+1]
        if args.action=='build':
            build(args.root.resolve(),args.work.resolve(),args.plan)
            output=args.work/str(args.plan)
            require(digest(output/'model.run')==row['sha'] and
                    digest(output/'main')==row['stream'],'rebuild')
        else:
            native(args.work,args.root,row)
        return
    print('plan   main  packed    ELF  stream saved  net saved')
    for v in sorted(rows,key=lambda x:x['total']):
        print(f"{v['plan']:4} {v['main']:7} {v['packed']:6} {v['total']:7}"
              f" {493002-v['main']:10} {569139-v['total']:9}")


if __name__=='__main__':
    main()
