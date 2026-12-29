"""Search within matched experiments and emit checked numeric witnesses.

Input records are data only. Pass natural-number fields to Lean, never labels.
The optional JSON groups must each share a target, unit and cost convention.
"""
import argparse
import csv
import itertools
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def natural(x):
    if type(x) is not int or x < 0:
        raise ValueError(f"expected a natural number, got {x!r}")
    return x


def historical():
    data = ROOT / 'evidence'
    src = json.loads((data/'historical-feedback.json').read_text())
    with (data/'historical-regions.csv').open() as f:
        regions = list(csv.DictReader(f))
    rows = {}
    for name, r in src['rows'].items():
        if sum(int(t[name]) for t in regions) != r['payload']:
            raise ValueError('regional payload mismatch')
        rows[name] = [r['tree'], 0, r['payload'], r['framing'], r['total']]
    losses = sum(int(t['selected']) > int(t['original']) for t in regions)
    print(f"MinArc feedback: {losses}/{len(regions)} regional payloads grew")
    return rows


def analyze(name, rows, proofs):
    # Fields are stored, generator, residual, framing, recorded total.
    for label, bill in rows.items():
        if len(bill) != 5 or sum(map(natural, bill[:4])) != natural(bill[4]):
            raise ValueError(f"bad total for {label}")
        s, g, r, f, total = bill
        proofs.append(f"example : Bill.total ⟨{s},{g},{r},{f}⟩ = {total} := by decide")
    floor = sum(min(row[i] for row in rows.values()) for i in range(4))
    best = min(row[4] for row in rows.values())
    print(f"{name}: {len(rows)} records, independent floor {floor}, best {best}, gap {best-floor}")
    counts = [0]*4
    for (a, left), (b, right) in itertools.permutations(rows.items(), 2):
        for i, label in enumerate(('stored', 'generator', 'residual', 'framing')):
            if left[i] < right[i] and left[4] > right[4]:
                counts[i] += 1
                print(f"  {a} vs {b}: {label} {left[i]-right[i]:+}, total {left[4]-right[4]:+}")
                lo, hi = (','.join(map(str, row[:4])) for row in (left, right))
                proofs.append(f"example : Bill.{label} ⟨{lo}⟩ < Bill.{label} ⟨{hi}⟩ ∧ "
                              f"Bill.total ⟨{hi}⟩ < Bill.total ⟨{lo}⟩ := by decide")
    return counts, best-floor


def check_sharing(records, proofs):
    flips = 0
    for gross, alone, marginal in records:
        for n in (gross, alone, marginal):
            natural(n)
        if marginal > alone:
            raise ValueError('negative shared cost')
        if marginal < gross < alone:
            flips += 1
            proofs.append(f"example : {gross} < {marginal} + {alone-marginal} ∧ "
                          f"{marginal} < {gross} := (sharing_flip _ _ _).mpr (by decide)")
    print(f"Fixed-site losses reversed by sharing: {flips}/{len(records)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--extra', type=Path, help='optional additional groups and sharing records')
    args = parser.parse_args()
    proofs = ['import proofs.Knowledge', 'open MinArc.Knowledge']
    result = analyze('MinArc feedback', historical(), proofs)
    if result != ([1,0,2,0], 132955):
        raise ValueError('unexpected historical comparison')
    if args.extra:
        extra = json.loads(args.extra.read_text())
        for name, rows in extra.get('groups', {}).items():
            analyze(name, rows, proofs)
        check_sharing(extra.get('sharing', []), proofs)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'Witnesses.lean'
        path.write_text('\n'.join(proofs)+'\n')
        subprocess.run(['lean', '-DwarningAsError=true', path], cwd=ROOT, check=True)
    print(f"Lean verified {len(proofs)-2} arithmetic claims")


if __name__ == '__main__':
    main()
