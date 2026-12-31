"""Bind the Lean price table to the finite experiment and its receipts."""
import json
from .search import HERE, FIXED, OLD, menu, r
from .bounds import packed_budget
from ..champions.native import verify_pinned


def read(path):
    return json.loads(path.read_text())


def cpu(cost):
    return sum(cost[k] for k in ('parent','child_user','child_system'))


def check_rows(rows, bound):
    r.check([tuple(row['plan']) for row in rows] == list(menu()))
    r.check((bound['entries'],bound['mantissa'],bound['exponent'],bound['floor']) ==
            (18014432,3601420975,3950119,493761))
    leader = OLD
    for row in rows:
        mask, split, adaptive = row['plan']
        r.check(sum(row['events']) == bound['entries'])
        r.check((row['events'][1] > 0) == bool(mask))
        r.check(0 < row['first'] <= row['main'])
        r.check((row['first'] < row['main']) == bool(split))
        r.check(row['total'] == row['main'] + row['packed'] + FIXED)
        r.check(row['fixed'] == FIXED and row['limit'] == leader-FIXED-row['main'])
        r.check(row['pruned'] == (row['packed'] >= row['limit']))
        r.check(cpu(row['full']) >= cpu(row['screen']) >= cpu(row['recode']) > 0)
        if not adaptive:
            r.check(row['main'] >= bound['floor'])
        leader = min(leader, row['total'])
    base = read(HERE.parent/'vocabulary/cross4096.json')['rows'][0]
    for key in ('total','main','packed','sha'):
        r.check(rows[0][key] == base[key])
    r.check(len({row['sha'] for row in rows}) == len(rows))
    return min(rows,key=lambda row:row['total'])


def certificate(rows):
    prices = ',\n  '.join('(%d, %d, %d)' % (4*m+2*s+a,row['main'],row['packed'])
                          for row in rows for m,s,a in [row['plan']])
    return f'''import Floor

namespace NeuralGrouping

-- Plan ID is 4*mask + 2*split + adapt. Each entry includes both stream
-- sizes together and the price of the actual linked and packed reader.
def rows : List (Nat × Nat × Nat) := [
  {prices}]

def ids : List Nat := [0,1] ++ masks.tail.flatMap fun m => [4*m+2,4*m+1,4*m+3]
def prices := rows.map fun row => cost row.2.1 row.2.2

theorem measured :
    rows.map Prod.fst = ids ∧ rows.length = 23 ∧ 569579 ∈ prices ∧
    prices.all (fun n => decide (569579 ≤ n)) = true := by decide

theorem minimum (n : Nat) (h : n ∈ prices) : 569579 ≤ n :=
  of_decide_eq_true (List.all_eq_true.mp measured.2.2.2 n h)

end NeuralGrouping
'''


def native(w, corpus):
    # Only replay images matching checked-in hashes, never an arbitrary
    # digest supplied by an untrusted local benchmark report.
    rows = read(HERE/'results.json')['rows']
    winner = check_rows(rows,read(HERE/'floor.json'))
    for row in (winner, next(x for x in rows if x['plan']==[2,1,1])):
        key = '%d-%d-%d' % tuple(row['plan'])
        verify_pinned(w/(key+'.run'),corpus,w/(key+'.json'),row['total'],row['sha'])
    return winner['total']


def check_replays(rows, replay, receipt):
    r.check(replay['output']==receipt['output'] and replay['size']==receipt['size'])
    r.check(len(rows)==len(replay['rows']))
    for row, checked in zip(rows, replay['rows']):
        r.check(row['sha']==checked['sha'] and row['plan']==checked['plan'])
        r.check(checked['exact'] is True and cpu(checked['full']) >= cpu(checked['decode']) > 0)


def measured_cpu(report, replay, ledger):
    # Never sum nested charges (e.g. floor, screen and recode are in bench).
    stages = [report['cost'], replay['cost'], *ledger['stages'].values()]
    r.check(ledger['repeated_hashes'] == [x['sha'] for x in report['rows']])
    for attempt in ledger['interrupted']:
        r.check(attempt['sha'] in ledger['repeated_hashes'])
        r.check(not attempt['exact'] and attempt['status'] != 0)
        stages.append(attempt['cost'])
    r.check(all(cpu(x) > 0 for x in stages))
    return round(sum(map(cpu,stages)),6)


def verify():
    report = read(HERE/'results.json')
    bound = read(HERE/'floor.json')
    rows = report['rows']
    winner = check_rows(rows,bound)
    r.check((HERE/'Prices.lean').read_text() == certificate(rows))
    receipt = read(HERE.parent/'vocabulary/native.json')
    r.check(receipt['native'] and receipt['exact'] and receipt['status'] == 0)
    r.check(receipt['size']==3141622 and receipt['sha']==winner['sha'])
    replay = read(HERE/'replay.json')
    check_replays(rows,replay,receipt)
    measured = measured_cpu(report,replay,read(HERE/'ledger.json'))
    r.check(report['max_static_packed'] == packed_budget(OLD,FIXED,bound['floor']))
    return dict(best=winner['total'], sha=winner['sha'], plans=len(rows),
                max_static_packed=report['max_static_packed'], measured_cpu=measured)
