"""Manual solid Calgary optimizer for the shared 4 x 512 expert."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from ..suffix.screen import compile_model, signals
from ..tier_sharing import direct as d
from .model import generate, MENU

HERE = Path(__file__).resolve().parent
check = d.r.check


def price(rows):
    check([r['name'] for r in rows] == list(MENU))
    return min(((r['name'], x) for r in rows for x in r['layouts']),
               key=lambda pair: pair[1]['total'])


def fingerprints(name):
    return [hashlib.sha256(text.encode()).hexdigest() for text in generate(name)]


def finish(root, seed, corpus, name, start):
    w = root/name
    forecast = w/'forecast'
    if name == 'incumbent':
        check(d.digest(forecast) == d.PIN)
    src, trie = generate(name)
    check((w/'adaptive_expert.h').read_text() == src and (w/'backoff.h').read_text() == trie)
    row = d.pack_forecast(root, seed, corpus, name, forecast, generate, {}, start)
    row['sources'] = fingerprints(name)
    row['native'] = d.verify(root, corpus, row)
    (root/(name+'.json')).write_text(json.dumps(row, indent=2))
    return row


def select(root, rows):
    name, best = price(rows)
    path = root/'best.run'
    check(all(row['native']['exact'] for row in rows))
    shutil.copyfile(root/(name+'-keys')/'winner.run', path)
    path.chmod(0o700)
    check(d.digest(path) == best['sha'])
    report = dict(rows=rows, winner=name, total=best['total'])
    (root/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


def run(root, seed, corpus, trace):
    root, seed, corpus, trace = (x.resolve() for x in (root, seed, corpus, trace))
    signals(trace)
    root.mkdir(mode=0o700)
    rows = []
    for name in MENU:
        forecast_start = d.r.clock()
        w = root/name
        w.mkdir()
        compile_model(w, name, generate)
        with (w/'forecast').open('wb') as f:
            subprocess.run([w/'probe', trace, str(d.r.N)], stdout=f, check=True)
        replay = d.r.elapsed(forecast_start)
        row = finish(root, seed, corpus, name, d.r.clock())
        row['replay'] = replay
        rows.append(row)
    return select(root, rows)


def certificate(rows):
    return d.certificate(rows).replace('MinArc.DirectPrices', 'MinArc.FourHeadPrices')


def audit(data=None):
    if data is None:
        data = json.loads((HERE/'prices.json').read_text())
    rows = data['rows']
    name, best = price(rows)
    check(data['winner'] == name and data['total'] == best['total'])
    check(rows[0]['forecast'] == d.PIN and rows[0]['main'] == 493023)
    check(rows[0]['layouts'][0]['sha'] == d.CONTROL)
    for row in rows:
        check(row['sources'] == fingerprints(row['name']))
        check(row['fixed'] == 61369)
        check(isinstance(row['forecast'], str) and len(bytes.fromhex(row['forecast'])) == 32)
        check([g['coded'] for g in row['groups']] == [15875936, 2138496])
        check(all(g['grid_counts'] == [0]*8 for g in row['groups']))
        check(abs(sum(g['ideal_bytes'] for g in row['groups']) - row['main']) < 8)
        layouts = row['layouts']
        check([(x['columns'], x['key']) for x in layouts] ==
              [(True,0), (True,87), (False,0), (False,87)])
        for x in layouts:
            check(x['total'] == row['main'] + row['fixed'] + x['packed'])
            check(len(bytes.fromhex(x['sha'])) == 32)
        native = row['native']
        check(native['exact'] is True and native['size'] == 3141622)
        check(native['output'] == '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
        check(native['sha'] == min(layouts, key=lambda x:x['total'])['sha'])
        check(all(native[k] > 0 for k in ('user','wall','peak_KiB')))
    check(len({row['forecast'] for row in rows}) == len(MENU))
    check((HERE/'Prices.lean').read_text() == certificate(rows))
    return dict(name=name, **best)
