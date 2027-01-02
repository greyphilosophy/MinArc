"""Lean-generated bounded reader search. Use only locally built images."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import tempfile

from . import dual

MODEL = Path(__file__).with_name('Discovery.lean')
OPTIONS = ('', '-fno-tree-ter', '-fno-inline')


def measure(data, plan):
    mode, count, width, rate = plan
    blob, row = dual.build_plan(data, str(plan), (mode, count, width),
                                rate64=rate, verify=False)
    return dict(plan=plan, stream=row['stream'], sizes=[row['builds'][k] for k in OPTIONS],
                ram=row['ram'], sha256=dual.sfx.sha(blob))


def lean(text, *, evaluate=False):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)/'Check.lean'
        source.write_text(MODEL.read_text() + '\nopen MinArc.Discovery\n' + text)
        result = subprocess.check_output(['lean', source], text=True, timeout=180)
        if evaluate:
            return json.loads(result)


def literal(rows):
    if any(len(r['sizes']) != 3 or
           any(type(x) is not int or x < 0 for x in [r['stream'], *r['sizes']])
           for r in rows):
        raise ValueError('invalid byte count')
    return '[' + ',\n'.join('⟨%d,%d,%d,%d⟩' % (r['stream'], *r['sizes']) for r in rows) + ']'


def extend(rows):
    return lean('def seed : List Row := ' + literal(rows) +
                '\n#eval expand seed\n', evaluate=True)


def refine(rows):
    return lean("def seed : List Row := " + literal(rows) + "\n#eval refineGrid seed\n", evaluate=True)


def certificate(rows, idx, *, adaptive=False):
    # Only integers are interpolated. The generated proof checks the actual
    # ordering of the measured plans against the Lean expansion rule.
    if type(idx) is not int or not 0 <= idx < len(rows):
        raise ValueError('bad selection')
    for r in rows:
        if len(r['plan']) != 4 or any(type(x) is not int or x < 0 for x in r['plan']):
            raise ValueError('bad plan')
    price = min(rows[idx]['sizes'])
    coverage = ('theorem distinct : plans.Nodup := by decide' if adaptive else
                'theorem covered : plans = firstTwo rows ++ refineGrid rows := by decide')
    return f"""
namespace Measured
set_option maxRecDepth 8192
set_option maxHeartbeats 8000000
def rows : List Row := {literal(rows)}
def plans : List (List Nat) := {[r['plan'] for r in rows]}
{coverage}
theorem bound : complete plans rows {idx} {price} = true := by decide
theorem minimum : rows[{idx}]?.map Row.price = some {price} ∧
    ∀ r ∈ rows, {price} ≤ r.plain ∧ {price} ≤ r.ter ∧ {price} ≤ r.noInline :=
  certified plans rows {idx} {price} bound
end Measured
"""


def finish(data, rows):
    idx = lean('def rows : List Row := ' + literal(rows) + '\n#eval pick rows\n',
               evaluate=True)
    lean(certificate(rows, idx))
    r = rows[idx]
    m, k, w, rate = r['plan']
    blob, actual = dual.build_plan(data, str(r['plan']), (m,k,w), rate64=rate, verify=True)
    if (actual['sha256'] != r['sha256'] or actual['total'] != min(r['sizes']) or
            actual['stream'] != r['stream']):
        raise ValueError('nonreproducible minimum')
    return blob, dict(input_bytes=len(data), sha256=dual.sfx.sha(data), rows=rows,
                      selected=idx, total=len(blob), option=actual['option'],
                      reader=actual['reader'], verified=actual['sha256'])


def search(data, jobs=1):
    if not 0 < len(data) <= 1 << 26:
        raise ValueError('expected 1 byte through 64 MiB')
    with ThreadPoolExecutor(jobs) as pool:
        plans = lean('#eval menu\n', evaluate=True)
        rows = list(pool.map(lambda p: measure(data,p), plans))
        rows.extend(pool.map(lambda p: measure(data,p), extend(rows)))
        rows.extend(pool.map(lambda p: measure(data,p), refine(rows)))
    return finish(data, rows)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    blob, report = search(args.source.read_bytes(), args.jobs)
    if args.output:
        dual.standalone.write(args.output, blob)
    print(json.dumps(report, indent=2))
