"""Audit the full choice set against the unchanged #50 alternatives."""
import json
from pathlib import Path
import sys
from research.check_joint import check

ROOT = Path(__file__).resolve().parents[1]


def collect(srcdir, controls, work):
    previous = json.loads((ROOT/'evidence/adaptive-general.json').read_text())
    prior = previous['new_install']
    files = {p:(ROOT/p).stat().st_size for p in prior['components']}
    reader = sum(files[p] for p in ['core/joint_read','minarc.py','bank_codec.py'])
    current = dict(components=files,online_reader=reader,default_reader=reader+files['core/restore'],
                   default_install=sum(files.values()))
    results = {}
    for name in ('Calgary','Canterbury'):
        row = check(srcdir/name,controls/(name+'-old'),work/(name+'-final'))
        prev = previous['corpora'][name]
        assert row['control']['encode']['output_sha256'] == prev['control']['encode']['output_sha256']
        assert row['challenger']['raw_sha256'] == prev['challenger']['raw_sha256']
        assert row['overhead'] == prev['overhead']
        assert row['streams'][:-1] == prev['streams'][:-1]
        prices = {}
        for line in row['challenger']['ledger']:
            if line.startswith('group '):
                prices.clear()
            if line.startswith('price 0 '):
                _,_,mode,size = line.split()
                prices[int(mode)] = min(prices.get(int(mode), int(size)), int(size))
        assert all(mode in prices for mode in range(5,15))
        assert prices[0] == prev['streams'][-1]
        assert row['streams'][-1] == min(prices.values())
        fixed = row['overhead'] + sum(row['streams'][:-1])
        assert fixed + prices[0] == prev['challenger']['bytes']
        assert fixed + min(prices.values()) == row['challenger']['bytes']
        assert row['selected_sha256'] == row['challenger']['archive_sha256']
        row['ordinary_prices'] = prices
        row['fixed_bytes_including_mode'] = fixed
        row['previous'] = dict(bytes=prev['challenger']['bytes'],sha256=prev['selected_sha256'],
                               staged_encode_cpu=prev['staged_encode_cpu'],
                               regional_cpu=prev['challenger']['encode']['cpu'],
                               decode_cpu=prev['challenger']['decode']['cpu'])
        results[name] = row
    return dict(base='8f19206b02b2ae5513b7248727118c459648fae0',prior_install=prior,
                new_install=current,corpora=results)


if __name__ == '__main__':
    print(json.dumps(collect(*map(Path,sys.argv[1:])),indent=2))
