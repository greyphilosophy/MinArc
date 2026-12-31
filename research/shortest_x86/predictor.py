"""Search for a shorter fixed-stream PAsQDa decoder and check its decision trace."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from historical import HA, build, cases, certified, clock, digest, elapsed, s
from pasqda.schedule import scheduled

# For the pinned pc.ha only. Detect missing trace flushes in both builds.
EXPECTED_DECISIONS = 23_215_864

OPTIONS = (
    '', '-fno-inline-small-functions', '-fno-inline-functions-called-once',
    '-fno-tree-ter', '-fno-tree-pre', '-fno-inline-functions',
    '-fno-guess-branch-probability', '-fno-reorder-blocks', '-fno-tree-fre',
    '-fno-inline-small-functions -fno-tree-ter', '-fno-tree-dominator-opts',
    '-fno-schedule-insns2', '-fno-tree-loop-optimize', '-fno-tree-scev-cprop',
    '-fno-tree-loop-im', '-fno-tree-switch-conversion',
)


def compile_image(raw, index, trace=False):
    flags = [] if index is None else OPTIONS[index].split()
    with tempfile.TemporaryDirectory() as work:
        start = clock()
        blob, row = build(raw, True, Path(work), flags=flags, trace=trace,
                          transform=None if index is None else scheduled)
        row.update(build=elapsed(start), flags=flags, i=index)
        return blob, row


def replay(blob, row, target, trace=None):
    with tempfile.TemporaryDirectory() as work, open(trace or os.devnull,'wb') as log:
        start = clock()
        s.write(Path(work)/'recover', blob)
        out = subprocess.check_output(['./recover'], cwd=work, env={}, stderr=log, timeout=1200)
        if out != target:
            raise ValueError('Calgary replay mismatch')
        row.update(output_sha256=digest(out), output_bytes=len(out), replay=elapsed(start))


def compare(ref, test):
    size = ref.stat().st_size
    reference = ref.read_bytes()
    if not size or size % 2 or reference != test.read_bytes():
        raise ValueError('arithmetic decisions differ or incomplete trace')
    return dict(decisions=size//2, sha256=digest(reference))


def prove(base, menu, winner):
    source = (s.ROOT/'Predictor.lean').read_text()
    for r in [base, *menu]:
        source += (f"\nexample : {r['code']} + {r['other']} + {base['payload']} = "
                   f"{r['total']} ∧ {r['payload']} = {base['payload']} := by decide\n")
    prices = [r['total'] for r in menu]
    source += (f"example : Predictor.cheapest {base['total']} {prices} = "
               f"{winner['total']} := by decide\n")
    subprocess.run(['lean','-DwarningAsError=true','--stdin'],input=source,text=True,check=True)


def optimize(raw, target, library=None):
    start = clock()
    best, base = compile_image(raw, None)
    replay(best, base, target)
    winner = base
    menu = []
    for i in range(len(OPTIONS)):
        candidate, row = compile_image(raw, i)
        menu.append(row)
        if len(candidate) < len(best):
            best, winner = candidate, row
    if winner is not base:
        replay(best, winner, target)
    if library:
        t = clock()
        winner['resolved'] = certified.audit(best, winner, os.environ.get('RATTLE_LEAN','lean'), library)
        winner['audit'] = elapsed(t)
    checks = []
    with tempfile.TemporaryDirectory() as tmp:
        ref, test = Path(tmp)/'original', Path(tmp)/'selected'
        for index, path in [(None,ref), (winner['i'],test)]:
            blob, row = compile_image(raw, index, trace=True)
            replay(blob, row, target, path)
            checks.append(row)
        t = clock()
        trace = compare(ref, test)
        if trace['decisions'] != EXPECTED_DECISIONS:
            raise ValueError('incomplete pc.ha decision stream')
        trace['compare'] = elapsed(t)
    t = clock()
    prove(base, menu, winner)
    return best, dict(archive_sha256=HA, baseline=base, candidates=menu, selected=winner['i'],
                      diagnostics=checks, trace=trace, lean=elapsed(t), run=elapsed(start))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('calgary', type=Path)
    parser.add_argument('--rattle', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    image, receipt = optimize(args.archive.read_bytes(),
                              dict(cases(args.calgary))['calgary-solid'], args.rattle)
    if args.output:
        s.write(args.output, image)
    print(json.dumps(receipt, indent=2))
