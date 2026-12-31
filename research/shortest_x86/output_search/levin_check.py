"""Check the receipts, group distinct native descriptions, emit Lean prices."""
import json
from pathlib import Path
import sys
from levin import MODES, select, digest


def classes(rows):
    # Self-delimiting description: gamma(bytes), followed by the exact ELF.
    # Deduplicate identical images before summing in common dyadic units.
    groups, seen = {}, {}
    for r in rows:
        n = r['bytes']
        key = r['sha']
        if n <= 0:
            raise ValueError('empty program')
        if key in seen:
            if seen[key] != (n, r['output']):
                raise ValueError('inconsistent duplicate')
            continue
        seen[key] = (n, r['output'])
        groups.setdefault(r['output'], []).append(8*n + 2*n.bit_length()-1)
    result = {}
    for output, lengths in groups.items():
        scale = max(lengths)
        units = sum(1 << (scale-n) for n in lengths)
        result[output] = dict(lengths=lengths, scale=scale, units=hex(units),
                              whole_bits=min(lengths)+units.bit_length()-1-scale)
    return result


def audit(report, private=None):
    rows = report['rows']
    best = select(rows, MODES)
    if best['sha'] != report['winner']:
        raise ValueError('wrong winner')
    if sorted(MODES, key=lambda m: rows[MODES.index(m)]['screen']['bits']) != report['order']:
        raise ValueError('wrong screen order')
    for r in rows:
        if (r['output'] != report['target'] or
                r['bytes'] != r['packet']+r['overhead'] or
                r['overhead'] != r['headers']+r['code']+r['trailer'] or
                r['max_overhead_to_win'] != rows[0]['bytes']-1-r['packet'] or
                r['screen']['trace'] != r['costs']['trace_sha']):
            raise ValueError('invalid receipt')
        if private:
            image = (private/f"overlap-{r['mode']}.run").read_bytes()
            if len(image) != r['bytes'] or digest(image) != r['sha']:
                raise ValueError('invalid image')
    return classes(rows)


def certificate(report):
    audit(report)
    terms = ', '.join(f"{r['packet']} + {r['overhead']}" for r in report['rows'])
    n = select(report['rows'], MODES)['bytes']
    return f"""namespace LevinPrice
def prices : List Nat := [{terms}]
theorem minimum : {n} ∈ prices ∧ (∀ x ∈ prices, {n} ≤ x) := by
  simp [prices]
end LevinPrice"""


if __name__ == '__main__':
    path = Path(sys.argv[1])
    report = json.loads(path.read_text())
    print(certificate(report))
    print(json.dumps(audit(report, path.parent if '--private' in sys.argv else None)),
          file=sys.stderr)
