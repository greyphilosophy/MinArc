"""Search recursive prefix recipes without changing the recovered inner ELF."""
import json
import subprocess
import tempfile
from pathlib import Path

from ..suffix.models import r
from ..champions.native import verify_pinned

HERE = Path(__file__).resolve().parent
SEED = 'd86daf397c9c9d7f13293f610471d3c7c2c146e2ec62de7ae7cfe781da960bb4'
INNER = 'd9d6af50183c62b260d890bec8ecabbaabc9dda11f430ff7e8647f95343fed80'
FIXED = 493661 + 61369
TAIL = 553954


def digest(data):
    return r.sha256(data).hexdigest()


def check(ok):
    if not ok:
        raise ValueError('invalid recursive evidence')


def lean(extra):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'Check.lean'
        path.write_text((HERE/'Recursive.lean').read_text() + '\nopen Recursive\n' + extra)
        return subprocess.check_output(['lean', '-DwarningAsError=true', path], text=True)


def menu():
    rows = json.loads(lean(proof_text() + '#eval menu (refineAt (fun _ => 0) 14419 root)\n'))
    check(len(rows) == 128 and all(k == n == i for i, (k,n,_,_) in enumerate(rows)))
    return [(speed, swaps) for _,_,speed,swaps in rows]


def masks(bits):
    best = min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda x:x['total'])
    words = r.parse_masks(bytes.fromhex(best['digits']))
    for i,(a,b) in enumerate(((1,4),(12,13),(20,21))):
        if bits >> i & 1:
            words[a], words[b] = words[b], words[a]
    return words


def next_key(todo, winner):
    # Test one-edit neighbors of a strict counterexample before longer edits.
    return min(todo, key=lambda k: ((k ^ winner).bit_count(), k ^ winner))


def price(w, seed):
    start = r.clock()
    blob = seed.read_bytes()
    check(digest(blob) == SEED)
    w.mkdir()
    inner = r.handoff(blob)
    check(digest(inner) == INNER)
    settings = menu()
    result = dict(seed=SEED, inner=INNER, rows=[])
    todo = set(range(len(settings)))
    winner, best = 0, len(blob)
    while todo:
        k = next_key(todo, winner)
        todo.remove(k)
        speed, swap = settings[k]
        words = masks(swap)
        before = best
        limit = best - FIXED if k else None
        row = dict(key=k, speed=speed, swap=swap, before=before)
        try:
            elf, n, digits = r.outer(w,inner,inner[-TAIL:],words,limit,speed_pm=speed)
        except subprocess.CalledProcessError as exc:
            if (exc.returncode != 73 or not limit or not isinstance(exc.output, bytes)
                    or len(exc.output) != limit or exc.cmd != [w/'host']):
                raise
            row.update(lower=limit, cut=True)
        else:
            small = r.compact(elf,words,digits)
            check(len(small) == FIXED+n and len(elf) == len(small)+18)
            check(small == blob if not k else len(small) < best)
            check(r.handoff(small) == inner)
            winner, best = k, len(small)
            row.update(lower=n, cut=False, sha=digest(small))
            (w/'winner.run').write_bytes(small)
            print(k,speed,swap,best,flush=True)
        result['rows'].append(row)
        result.update(winner=winner, total=best, cost=r.elapsed(start))
        (w/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    return result, settings


def run(w, seed, corpus):
    start = r.clock()
    result, settings = price(w, seed)
    winner, best = result['winner'], result['total']
    verify_pinned(w/'winner.run',corpus,w/'native.json',best,digest((w/'winner.run').read_bytes()))
    bounds, sha = validate(result, settings)
    check(sha == digest((w/'winner.run').read_bytes()))
    lean(certificate(bounds,winner,best))
    return dict(total=best, winner=winner, gap=0, cost=r.elapsed(start))


def proof_text():
    return (HERE/'Bounds.lean').read_text().removeprefix('import Recursive')


def certificate(bounds, winner, size):
    check(len(bounds) == 128 and all(type(x) is int and x > 0 for x in bounds))
    check(type(winner) is int and 0 <= winner < 128 and type(size) is int)
    return proof_text() + f'''
namespace Recursive
set_option maxRecDepth 8192
set_option maxHeartbeats 6000000
def observed : Vector Nat 128 := #v{bounds}
def floorAt (k : Key) := observed[k]
def best : Key := {winner}
theorem physical : fixed + floorAt best = {size} := by decide
theorem beatsSeed : charge floorAt (canonical best) < charge floorAt .seed := by decide
theorem closure : refineAt floorAt (floorAt best) root = [] := by decide
theorem result (prices : Key → Nat) (sound : ∀ k, floorAt k ≤ prices k)
    (attained : prices best = floorAt best) :
    ∀ p, charge prices (canonical best) ≤ charge prices p :=
  certified prices floorAt best _ sound attained closure
end Recursive
'''


def validate(data, settings):
    check(data['seed'] == SEED and data['inner'] == INNER)
    todo = set(range(128))
    bounds = [0]*128
    winner, best, sha = 0, 569449, SEED
    for row in data['rows']:
        k = row['key']
        check(type(k) is int and k in todo and k == next_key(todo,winner))
        todo.remove(k)
        check(settings[k] == (row['speed'],row['swap']) and row['before'] == best)
        n = row['lower']
        check(type(n) is int and n > 0 and type(row['cut']) is bool)
        bounds[k] = n
        if row['cut']:
            check(k != 0 and n+FIXED == best and 'sha' not in row)
        else:
            check((k == 0 and n+FIXED == best and row['sha'] == SEED)
                  or (k != 0 and n+FIXED < best))
            winner, best, sha = k, FIXED+n, row['sha']
            check(len(bytes.fromhex(sha)) == 32)
    check(not todo and data['winner'] == winner and data['total'] == best)
    return bounds, sha


def audit():
    start = r.clock()
    data = json.loads((HERE/'results.json').read_text())
    bounds, sha = validate(data,menu())
    lean(certificate(bounds,data['winner'],data['total']))
    from ..suffix.audit import verify_native
    from ..suffix.runner import cpu
    replay = json.loads((HERE/'native.json').read_text())
    verify_native(dict(sha=sha),replay)
    failed = json.loads((HERE/'seed-attempt.json').read_text())
    check(failed['status'] == -9 and failed['sha'] == SEED and failed['exact'] is False)
    costs = dict(search=cpu(data['cost']), native=cpu(replay['cost']), seed_attempt=cpu(failed['cost']))
    check(min(costs.values()) > 0)
    return dict(total=data['total'], winner=data['winner'], gap=0,
                cpu=costs, capped=sum(row['cut'] for row in data['rows']), audit=r.elapsed(start))
