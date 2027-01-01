"""Resume subset pricing from complete, source-bound two-layout receipts."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from ..subset_search import frontier
from ..suffix import bench
from ..suffix.audit import price, verify_native
from ..champions.native import verify_pinned
from .models import FEATURES, PLANS, UNIVERSE, generate, label
from .run import select

ROOT = Path(__file__).resolve().parent
WIDTH = len(FEATURES)


def cpu(cost):
    return sum(cost[k] for k in ('parent', 'child_user', 'child_system'))


def read(p):
    return json.loads(p.read_text())


def fingerprint(mask):
    return sha256('\0'.join(generate(label(mask))).encode()).hexdigest()


def accept(rows, mask):
    best = select(rows, [label(mask)])
    for row in rows:
        price(row)
    if any(rows[0][k] != rows[1][k] for k in ('forecast', 'main', 'groups')):
        raise ValueError('layout changed decisions')
    return best


def checked(record, mask):
    if record['source'] != fingerprint(mask):
        raise ValueError('changed model')
    if mask not in PLANS.values() and not cpu(record['cost']) > 0:
        raise ValueError('missing CPU charge')
    return accept(record['rows'], mask)


def summary(records):
    best = {m: checked(rec, m) for m, rec in records.items()}
    prices = {m: row['total'] for m, row in best.items()}
    report = frontier(prices, WIDTH)
    winner = min(best, key=lambda m: (prices[m], m.bit_count(), m))
    report['incremental_pricing_cpu'] = sum(
        cpu(rec['cost']) for m, rec in records.items() if m not in PLANS.values()
    )
    report.update(
        measured=len(best),
        layouts=2 * len(best),
        best=label(winner),
        total=prices[winner],
        sha=best[winner]['sha'],
        next=[label(m) for m in report['pending']],
    )
    return report


def historical():
    from .audit import audit

    audit()
    rows = read(ROOT / 'results.json')['rows']
    pins = read(ROOT / 'sources.json')
    return {
        mask: dict(rows=[r for r in rows if r['name'] == name], source=pins[name])
        for name, mask in PLANS.items()
    }


def load(w=None):
    records = historical()
    for path in (ROOT / 'subsets', w):
        if path is None:
            continue
        for p in sorted(path.glob('mask-*.json')):
            m = int(p.stem[5:])
            if m in records or p.name != f'mask-{m}.json':
                raise ValueError('duplicate or malformed mask')
            rec = read(p)
            best = checked(rec, m)
            if path == w:
                image = path / f'mask-{m}.run'
                if sha256(image.read_bytes()).hexdigest() != best['sha']:
                    raise ValueError('local winner changed')
            records[m] = rec
    return records


def measure(w, seed, corpus, signals, mask):
    # An interrupted temporary build is never a receipt. Publish JSON last.
    with TemporaryDirectory(dir=w) as tmp:
        job = Path(tmp) / 'build'
        bench.run(job, seed, corpus, signals, [label(mask)], generate)
        record = read(job / 'results.json')
        record['source'] = fingerprint(mask)
        best = checked(record, mask)
        image = job / 'winner.run'
        if sha256(image.read_bytes()).hexdigest() != best['sha']:
            raise ValueError('winner digest mismatch')
        image.replace(w / f'mask-{mask}.run')
        receipt = job / 'receipt.json'
        receipt.write_text(json.dumps(record, indent=2) + '\n')
        receipt.replace(w / f'mask-{mask}.json')
        return record


def run(w, seed, corpus, signals, limit=1):
    import fcntl

    if limit < 1:
        raise ValueError('expected positive job count')
    w.mkdir(parents=True, exist_ok=True)
    with (w / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        records = load(w)
        for _ in range(limit):
            todo = summary(records)['pending']
            if not todo:
                break
            m = todo[0]
            records[m] = measure(w, seed, corpus, signals, m)
        report = summary(records)
        cert = w / 'Coverage.lean'
        cert.write_text(proof(records))
        import subprocess

        with TemporaryDirectory(dir=w) as tmp:
            subprocess.run(
                [
                    'lean',
                    '-DwarningAsError=true',
                    '-o',
                    Path(tmp) / 'Frontier.olean',
                    'Frontier.lean',
                ],
                cwd=ROOT,
                check=True,
            )
            import os

            subprocess.run(
                ['lean', '-DwarningAsError=true', cert],
                env=dict(os.environ, LEAN_PATH=str(tmp)),
                check=True,
            )
        mask = UNIVERSE[report['best']]
        best = checked(records[mask], mask)
        local = w / f'mask-{mask}.run'
        if mask in PLANS.values():
            receipt = read(ROOT / 'native.json')
        elif (ROOT / 'subsets' / f'mask-{mask}.json').exists():
            receipt = read(ROOT / 'subsets' / f'native-{mask}.json')
        else:
            receipt_path = w / f'native-{mask}.json'
            if not receipt_path.exists() or not read(receipt_path)['exact']:
                verify_pinned(local, corpus, receipt_path, best['total'], best['sha'])
            receipt = read(receipt_path)
        verify_native(best, receipt)
        report['native_sha'] = receipt['sha']
        return report


def proof(records):
    report = summary(records)
    pairs = [
        (m, *(r['total'] for r in sorted(rec['rows'], key=lambda x: not x['columns'])))
        for m, rec in sorted(records.items())
    ]
    claims = []
    for row in report['interactions']:
        base, a, b = row['base'], row['a'], row['b']
        claims.append(
            f"theorem interaction_{base}_{a}_{b} :\n"
            f"    measuredInteraction {base} {base | a} {base | b} {base | a | b} = "
            f"some ({row['interaction']}) := by decide"
        )
    interaction_claims = '\n'.join(claims)
    return f"""import Frontier
namespace Association.Frontier
-- Each triple is (mask, columns bytes, ordinary bytes).
def pairs : List (Nat × Nat × Nat) := {pairs}
def scheduled : List Nat := {report['pending']}
def measuredCosts := pairs.flatMap fun p => [p.2.1,p.2.2]
theorem coverage :
    pairs.length + scheduled.length = 32 ∧
    (List.range 32).all (fun m => (pairs.map Prod.fst ++ scheduled).contains m) = true ∧
    (List.range 32).all (fun m => scheduled.contains m ==
      !(pairs.map Prod.fst).contains m) = true := by decide
theorem bestMeasured :
    {report['total']} ∈ measuredCosts ∧
    measuredCosts.all (fun c => decide ({report['total']} ≤ c)) = true := by decide
def measuredPrice (m : Nat) : Option Int := do
  let p ← pairs.find? (fun p => p.1 == m)
  return Int.ofNat (min p.2.1 p.2.2)
def measuredInteraction (base left right both : Nat) : Option Int := do
  return interaction (← measuredPrice base) (← measuredPrice left)
    (← measuredPrice right) (← measuredPrice both)
{interaction_claims}
end Association.Frontier
"""


def status():
    records = load()
    if proof(records) != (ROOT / 'Coverage.lean').read_text():
        raise ValueError('stale subset certificate')
    report = summary(records)
    m = UNIVERSE[report['best']]
    receipt = read(
        ROOT / 'native.json' if m in PLANS.values() else ROOT / 'subsets' / f'native-{m}.json'
    )
    verify_native(checked(records[m], m), receipt)
    report['native_sha'] = receipt['sha']
    return report
