"""Compare late update rates using the existing steering residual."""
from . import competition_dual as dual

PLANS = [(252, s) for s in (0, -16, 16, -32, 32, -64, 64)]
PLANS += [(t, s) for t in (253, 254, 255) for s in (0, -1)] + [(252, -1)]


FUSED = (248, 3, 'fused')
PLANS.append(FUSED)


def measure(data, plan):
    t, spread = plan[:2]
    fused = plan == FUSED
    blob, row = dual.build_plan(data, str(plan), (1, 32, 27), verify=False,
        rate64=1, differ=12, guide=(8, 1), phase=(64, t/64, 32768),
        reuse=0 if fused else spread, fused=fused,
        competition=(spread, True) if fused else None)
    row.pop('name')
    return blob, dict(plan=list(plan), **row)


def certificate(rows):
    from .competition import certify_menu
    if [r['plan'] for r in rows] != list(map(list, PLANS)):
        raise ValueError('incomplete residual menu')
    # Same triple format as the previous certificate: magnitude and sign.
    # Steering 248 is reserved for the original four cohorts with fused votes.
    plans = [(t, abs(s), s < 0) for t, s in (p[:2] for p in PLANS)]
    encoded = [dict(r, plan=list(p)) for p, r in zip(plans, rows)]
    return certify_menu(encoded, plans, 'residualMenu')


def finish(data, results):
    from pathlib import Path
    from . import competition
    extra = Path(__file__).with_name('Reuse.lean').read_text().removeprefix('import Std')
    return competition.finish(data, results, certificate, extra)


def optimize(data, jobs=1):
    from concurrent.futures import ThreadPoolExecutor
    if len(data) < 4:
        raise ValueError('quarter loss reporting requires at least four bytes')
    with ThreadPoolExecutor(jobs) as pool:
        return finish(data, list(pool.map(lambda p: measure(data, p), PLANS)))


def verify_ledgers():
    """Check both book1 minima from measured sizes without running images."""
    from pathlib import Path
    import json
    import subprocess
    import tempfile
    from . import competition

    root = Path(__file__).parent
    old = json.loads((root / 'competition-book1.json').read_text())
    new = json.loads((root / 'reuse-book1.json').read_text())
    if old['input_sha256'] != new['input_sha256']:
        raise ValueError('different inputs')
    i, prior = competition.certificate(old['rows'])
    j, current = certificate(new['rows'])
    if (i, j) != (old['winner'], new['winner']):
        raise ValueError('incorrect winner')
    model = (root / 'Competition.lean').read_text()
    model += (root / 'Reuse.lean').read_text().removeprefix('import Std')
    model += '\nnamespace Previous\n' + prior + '\nend Previous\n' + current
    model += """
theorem sameMinimum : winner.packet + winner.reader =
    Previous.winner.packet + Previous.winner.reader := by decide
#print axioms sameMinimum
#print axioms Previous.measured
#print axioms measured
"""
    with tempfile.TemporaryDirectory() as tmp:
        proof = Path(tmp) / 'Verify.lean'
        proof.write_text(model)
        subprocess.run(['lean', proof], check=True, timeout=180)


if __name__ == '__main__':
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    image, report = optimize(args.source.read_bytes(), args.jobs)
    dual.standalone.write(args.output, image)
    print(json.dumps(report, indent=2))
