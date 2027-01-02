"""Bounded update competition on the converged 32 x 27 reader."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import tempfile
from . import competition_dual as dual

PLANS = [(60, 0, False)] + [(60, s, a) for s in range(1, 5) for a in (False, True)]
PLANS += [(t, s, bool(s)) for t in (59, 61, 62, 63) for s in (0, 3)]
PLANS += [(60, s, True) for s in range(5, 9)]
PLANS += [(63, s, True) for s in (1, 2, 4, 5, 6, 7, 8)]


def measure(data, plan):
    blob, row = dual.build_plan(data, str(plan), (1, 32, 27), verify=False,
        rate64=1, differ=12, guide=(8, 1), phase=(64, plan[0]/16, 32768),
        competition=plan[1:] if plan[1] else None)
    row.pop('name')
    return blob, dict(plan=list(plan), **row)


def certificate(rows):
    return certify_menu(rows, PLANS, 'menu')


def certify_menu(rows, plans, menu):
    if [r['plan'] for r in rows] != list(map(list, plans)):
        raise ValueError('incomplete competition')
    literals = []
    for (t, s, a), r in zip(plans, rows):
        sizes = [r['builds'][k] for k in ('', '-fno-tree-ter', '-fno-inline')]
        if (any(type(n) is not int or n <= 0 for n in [*sizes, r['stream'], r['reader']])
                or min(sizes) != r['total'] or r['stream'] + r['reader'] != r['total']
                or r['builds'][r['option']] != r['total']):
            raise ValueError('inconsistent cost')
        literals.append(f"⟨({t},{s},{str(a).lower()}),{r['stream']},{r['reader']},{sizes}⟩")
    best = min(range(len(rows)), key=lambda i: rows[i]['total'])
    return best, ('\nopen MinArc.Competition\nset_option maxRecDepth 8192\n'
                  'set_option maxHeartbeats 4000000\ndef ledger : List Row := [\n'
                  + ',\n'.join(literals) + ']\n'
                  + f'def winner : Row := {literals[best]}\n'
                  + f'theorem measured : certifiedFor {menu} ledger winner := by unfold certifiedFor; decide\n')


def finish(data, results, certify=certificate, extra=""):
    import subprocess
    rows = [r for _, r in results]
    best, source = certify(rows)
    blob, row = results[best]
    with tempfile.TemporaryDirectory() as tmp:
        proof = Path(tmp) / 'Check.lean'
        proof.write_text(Path(__file__).with_name('Competition.lean').read_text() + extra + source)
        subprocess.run(['lean', proof], check=True, timeout=180)
        image = Path(tmp) / 'winner'
        if len(blob) != row['total'] or dual.sfx.sha(blob) != row['sha256']:
            raise ValueError('image mismatch')
        dual.standalone.write(image, blob)
        row['decode'] = dual.replay(image, data)
    return blob, dict(input_sha256=dual.sfx.sha(data), winner=best, rows=rows)


def optimize(data, jobs=1):
    if len(data) < 4:
        raise ValueError('quarter loss reporting requires at least four bytes')
    with ThreadPoolExecutor(jobs) as pool:
        return finish(data, list(pool.map(lambda p: measure(data, p), PLANS)))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    image, report = optimize(args.source.read_bytes(), args.jobs)
    dual.standalone.write(args.output, image)
    print(json.dumps(report, indent=2))
