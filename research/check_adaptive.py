"""Reconcile production selection, unchanged controls and adaptive screen costs."""
import json
from pathlib import Path
import sys

from research.check_joint import check

ROOT = Path(__file__).resolve().parents[1]


def collect(srcdir, work):
    previous = json.loads((ROOT/'evidence/joint-general.json').read_text())
    prior = previous['new_install']
    files = {p:(ROOT/p).stat().st_size for p in prior['components']}
    reader = sum(files[p] for p in ['core/joint_read','minarc.py','bank_codec.py'])
    current = dict(components=files,online_reader=reader,default_reader=reader+files['core/restore'],
                   default_install=sum(files.values()))
    results = {}
    for name in ('Calgary','Canterbury'):
        row = check(srcdir/name,work/(name+'-old'),work/(name+'-final'))
        prev = previous['corpora'][name]
        assert row['control']['encode']['output_sha256'] == prev['control']['encode']['output_sha256']
        assert row['challenger']['raw_sha256'] == prev['challenger']['raw_sha256']
        for line in row['challenger']['ledger']:
            if line.startswith('probe '):
                base,ppm,hybrid,advance = map(int,line.split()[1:])
                assert advance == (100*min(ppm,hybrid)<99*base)
        row['previous'] = dict(bytes=prev['challenger']['bytes'],sha256=prev['selected_sha256'],
                               staged_encode_cpu=prev['staged_encode_cpu'],
                               decode_cpu=prev['challenger']['decode']['cpu'])
        results[name] = row
    return dict(base='ee5915928cba6d7989fe518829aea817c59c8f85',prior_install=prior,
                new_install=current,corpora=results)


if __name__ == '__main__':
    print(json.dumps(collect(*map(Path,sys.argv[1:])),indent=2))
