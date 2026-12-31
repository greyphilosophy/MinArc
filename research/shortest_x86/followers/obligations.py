"""Ask Lean for pending work, then discharge it with pinned Calgary evidence."""
import json
import subprocess
import tempfile
from pathlib import Path

from . import audit
from .models import HERE, PLANS
from ..suffix import audit as prior
from ..suffix.models import r


def lean(fragment):
    source = (HERE / 'Obligations.lean').read_text()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'Run.lean'
        path.write_text(source + '\nopen Obligations\n' + fragment)
        result = subprocess.run(['lean', '-DwarningAsError=true', str(path)],
                                capture_output=True, text=True)
        if result.returncode:
            raise ValueError(result.stdout + result.stderr)
        return result.stdout.strip()


def label(row):
    return row['name'] + (':columns' if row['columns'] else ':plain')


def index(rows):
    table = {label(row): row for row in rows}
    keys = {name + suffix for name in PLANS for suffix in (':columns', ':plain')}
    if len(table) != len(rows) or set(table) != keys:
        raise ValueError('unresolved or duplicate model/layout')
    return table


def discover(queue, table, verified, start):
    if start not in verified:
        raise ValueError('unverified incumbent')
    winner = start
    witnesses = []
    for key in queue:
        if key in verified and table[key]['total'] < table[winner]['total']:
            witnesses.append([winner, key])
            winner = key
    unresolved = [key for key in queue if table[key]['total'] < table[winner]['total']]
    return dict(winner=winner, bytes=table[winner]['total'], witnesses=witnesses,
                unresolved=unresolved, status='unresolved' if unresolved else 'optimal')


def require_closed(result):
    if result['status'] != 'optimal' or result['unresolved']:
        raise ValueError(f"unresolved obligations: {result['unresolved']}")
    return result


def run():
    start = r.clock()
    table = index(audit.candidates())
    verified = set()
    def replay(name):
        receipt = audit.read(name + '-native')
        row, = [x for x in table.values() if x['sha'] == receipt['sha'] and x['name'] == name]
        prior.verify_native(row, receipt)
        verified.add(label(row))

    replay('two-strong')
    control = 'two-strong:columns'
    limit = table[control]['total']
    main = [table[n + ':columns']['main'] for n in PLANS]
    header = f'''def streams : Vector Nat 10 := #v{main}

'''
    # Lean owns the key order. Never zip a reordered generator to a price list.
    output = lean(header + f'#eval [names.toArray.toList, (schedule (lower streams) {limit}).map label]\n')
    order, queue = json.loads(output)
    if order != list(PLANS):
        raise ValueError('Lean domain differs from generator')
    if set(queue) != set(table) or len(queue) != len(table):
        raise ValueError("unexpected initial bounds or missing key")
    # Discharge only improving replay obligations. A missing receipt never
    # justifies discarding a smaller candidate.
    bound = limit
    checked = {'two-strong'}
    for candidate in queue:
        row = table[candidate]
        name = row['name']
        if row['total'] >= bound:
            continue
        if name in audit.REPLAYS and name not in checked:
            replay(name)
            checked.add(name)
        if candidate in verified:
            bound = row['total']
    result = discover(queue, table, verified, control)
    pairs = [(table[n + ':columns']['packed'], table[n + ':plain']['packed']) for n in order]
    def key(s):
        return f"({order.index(table[s]['name'])}, {str(table[s]['columns']).lower()})"
    win = key(result['winner'])
    cert = f'''def streams : Vector Nat 10 := #v{main}
def readers : Vector (Nat × Nat) 10 := #v{pairs}
def price := charge streams readers
def best : Program := ({win}, 0)
theorem total : cost price best = {result['bytes']} := by decide
'''
    for i, (old, new) in enumerate(result['witnesses']):
        cert += f'''theorem better{i} (valid : Program → Prop) (ok : valid ({key(new)},0)) :
    NonOptimal price valid ({key(old)},0) :=
  witness _ _ _ _ ok (by decide)
'''
    if not result['unresolved']:
        cert += '''theorem minimum (valid : Program → Prop) (ok : valid best) :
    valid best ∧ ¬ NonOptimal price valid best :=
  complete price price valid (fun _ => Nat.le_refl _) best ok (by decide)
'''
    lean(cert)
    return dict(result, verified=sorted(verified), scope="followers-v1/charged-extensions", queue=queue, sha=table[result['winner']]['sha'],
                historical_cpu=audit.ledger(), search_cost=r.elapsed(start))
