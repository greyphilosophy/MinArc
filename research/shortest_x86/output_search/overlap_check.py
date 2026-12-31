"""Audit Calgary prices and generate a finite Lean certificate."""
import json
from pathlib import Path
import sys
from audit import require
from compact_check import HERE, layout, meter
from optimality import check_claim
from overlap import digest, select, MODES, LEARNED


def check(report, images=None, *, modes=MODES):
    check_claim(report)
    control = json.loads((HERE/'compact.json').read_text())
    rows = report['rows']
    require(modes in (MODES, LEARNED), 'unknown search')
    best = select(rows, modes)
    learned = modes == LEARNED
    namespace = 'LearnedPrice' if learned else 'OverlapPrice'
    labels = 'Control, gate, member, joint, position' if learned else 'Control, match, repeat, both'
    require(report['target'] == control['target'] and rows[0]['sha'] == control['winner'],
            'wrong target or changed compact control')
    meter(report['elapsed'], [r['costs']['total'] for r in rows], parallel=True)
    for r in rows:
        c = r['costs']
        require(r['name'] == f"overlap-{r['mode']}" and c['compact'] and c['augment']
                and c['predictions'] == 3141622*8, 'incomplete run')
        require(r['headers'] == 232 and r['code'] > 0 and r['trailer'] == 0 and
                r['headers'] + r['code'] == r['overhead'] and r['bss'] > 0, 'layout')
        meter(r['native'])
        meter(r['total'], [r['native']])
        meter(c['setup'])
        meter(c['total'], [c['setup'], r['total']])
        if images is not None:
            blob = (images/(r['name']+'.run')).read_bytes()
            require(len(blob) == r['bytes'] and digest(blob) == r['sha'], 'image')
            packet = blob[-r['packet']:]
            require(digest(packet) == c['packet_sha'] and
                    all(r[k] == v for k,v in layout(blob, packet).items()), 'packet')
    terms = ', '.join(f"{r['packet']} + {r['overhead']}" for r in rows)
    n = best['bytes']
    return f"""namespace {namespace}

-- {labels}. Each term includes the full reader.
def prices : List Nat := [{terms}]

theorem bestMeasured : {n} ∈ prices ∧ (∀ x ∈ prices, {n} ≤ x) := by
  simp [prices]

end {namespace}
"""


if __name__ == '__main__':
    root = Path(sys.argv[1])
    if sys.argv[2:] == ['--learned']:
        print(check(json.loads((root/'learned.json').read_text()), root, modes=LEARNED), end='')
    else:
        print(check(json.loads((root/'overlap.json').read_text()), root), end='')
