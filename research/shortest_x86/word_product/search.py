"""Proof-directed closure of the word model and class composition grammar."""
import json
from pathlib import Path
from ..followers.obligations import lean
from ..sil import audit as sil
from ..suffix import bench
from ..suffix.models import r
from ..suffix.runner import cpu
from ..vocabulary import audit as vocab
from ..vocabulary.models import generate as vocabulary

HERE = Path(__file__).resolve().parent


def generate(name):
    base, sep, suffix = name.partition('+')
    if base not in ('large', 'count4096', 'cross4096') or (sep and suffix != 'classes'):
        raise ValueError(name)
    src, trie = vocabulary(base)
    if sep:
        from ..sil.models import apply_classes
        src = apply_classes(src)
    return src, trie


def controls():
    rows = [x for x in vocab.candidates() if x['name'] in ('large','count4096','cross4096')]
    rows.extend(dict(x, name='large+classes') for x in sil.candidates() if x['name']=='classes')
    return rows


def label(row):
    return row['name'] + (':columns' if row['columns'] else ':plain')


def theory():
    # Reuse the pinned Lean invocation from followers. Both files import Std.
    return (HERE/'Composition.lean').read_text().removeprefix('import Std')


def literal(rows):
    if not rows or len({label(x) for x in rows}) != len(rows):
        raise ValueError('empty or duplicate evidence')
    entries = []
    for x in rows:
        sil.prior.price(x)
        generate(x['name'])  # whitelist before passing labels to Lean
        r.check(type(x['columns']) is bool and type(x['total']) is int)
        entries.append(f'({json.dumps(label(x))}, Composition.fixed + {x["main"]} + {x["packed"]})')
    return '[' + ','.join(entries) + ']'


def plan(rows):
    limit = min(x['total'] for x in rows)
    tasks = lean(theory() + f'\n#eval Composition.jobs {literal(rows)} {limit}\n')
    return list(dict.fromkeys(json.loads(tasks)))


def certify(rows, best):
    # Resolve the witness by label inside Lean. The full domain is independent
    # of the evidence. A missing cheaper layout cannot pass closed.
    source = theory() + f'''
namespace Composition
def evidence : List (String × Nat) := {literal(rows)}
def selected : Key := (domain.find? (fun k => label k == {json.dumps(label(best))})).getD (0,false,false)
theorem identifies : label selected = {json.dumps(label(best))} := by decide
theorem total : bound evidence selected = {best["total"]} := by decide
theorem measured (valid : Key → Prop) (ok : valid selected) :
    valid selected ∧ ∀ k, bound evidence selected ≤ bound evidence k :=
  minimum evidence selected (bound evidence) valid ok (fun _ => Nat.le_refl _) rfl (by decide)
end Composition
'''
    lean(source)


def sources(names):
    return {n: [r.sha256(s.encode()).hexdigest() for s in generate(n)] for n in names}


def reconcile(rows, names, data):
    fresh = data['rows']
    r.check(len(fresh) == 2*len(names))
    for i, name in enumerate(names):
        sil.check_pair(name, *fresh[2*i:2*i+2])
    combined = rows + fresh
    r.check(len({x['sha'] for x in combined}) == len(combined))
    return combined


def audit():
    start = r.clock()
    rows = controls()
    names = plan(rows)
    data = json.loads((HERE/'results.json').read_text())
    r.check(sources(names) == json.loads((HERE/'sources.json').read_text()))
    combined = reconcile(rows, names, data)
    best = min(combined, key=lambda x: x['total'])
    native = vocab.read('native')
    sil.prior.verify_native(best, native)
    costs = dict(build=cpu(data['cost']), prior_replay=cpu(native['cost']))
    for key in ('interrupted', 'retry', 'direct'):
        failed = json.loads((HERE/(key+'.json')).read_text())
        r.check(failed['sha'] == best['sha'] and failed['status'] == -9 and failed['exact'] is False)
        costs[key] = cpu(failed['cost'])
    r.check(min(costs.values()) > 0)
    historical = sum(cpu(d['cost']) for d in (
        sil.control.read('f'), sil.read('classes'), vocab.read('count4096'), vocab.read('cross4096')))
    certify(combined, best)
    return dict(winner=label(best), size=best['total'], jobs=names, layouts=len(combined),
                cpu=costs, prior_batch_cpu=historical, audit=r.elapsed(start))


def build(w, seed, cal, signals):
    start = r.clock()
    rows = controls()
    names = plan(rows)
    bench.run(w, seed, cal, signals, names, generate)
    combined = reconcile(rows, names, json.loads((w/'results.json').read_text()))
    best = min(combined, key=lambda x: x['total'])
    if best in rows:
        # A cached winner needs its own executable. Rebuild before replay.
        bench.run(w/'control', seed, cal, signals, [best['name']], generate)
        path = w/'control/winner.run'
    else:
        path = w/'winner.run'
    from ..champions.native import verify_pinned
    verify_pinned(path, cal, w/'native.json', best['total'], best['sha'])
    certify(combined, best)
    return dict(winner=label(best), size=best['total'], path=str(path), cost=r.elapsed(start))
