"""Require a checked plan before benchmarking, then certify the measured grid."""
from pathlib import Path
import json
import math
import os
import subprocess
import tempfile
from ..compact_routes.proof import CONTROL
from ..suffix.audit import verify_native
from ..width_tiers.depth import grid
from ..capacity.bench import digest
from .model import RATES, canonical, layouts, profile, render

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIXED = (42267-4800) + 4573 + (18253-4) + 1080


def check(condition):
    if not condition:
        raise ValueError('invalid architecture discovery evidence')


def plan_text():
    rows = str(list(layouts())).lower()
    keys = str(canonical()).lower()
    checks = '\n'.join(f'example : rates {g} = {list(rates)} := by decide'
                       for g, rates in RATES.items())
    return f'''import proofs.ArchitectureDiscovery
open MinArc.ArchDiscovery
example : shapes = {rows} := by decide
example : search = {keys} := by decide
{checks}
'''


def run_lean(src):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp/'proofs').mkdir()
        for name in ('Network', 'ArchitectureDiscovery', 'DiscoveryCheck'):
            f = Path('proofs', name+'.lean')
            (tmp/f).write_text(src if name == 'DiscoveryCheck' else (ROOT/f).read_text())
            subprocess.run(['lean', '-j2', '-DwarningAsError=true', '-o',
                            f.with_suffix('.olean'), f], cwd=tmp,
                           env=dict(os.environ, LEAN_PATH=td), check=True)


def preflight():
    for w,h,g,_ in layouts():
        check(profile(w,h,g) == profile(w,g,g))
    run_lean(plan_text())
    return canonical()


def cpu(t):
    fields = ['parent','child_system','child_user']
    for field in [*fields, 'wall']:
        check(type(t[field]) in (int,float) and math.isfinite(t[field]) and t[field] >= 0)
    return sum(t[k] for k in fields)


def validate(rows):
    check(len(rows) == len(canonical()))
    for key, model in zip(canonical(), rows, strict=True):
        check(tuple(model['model']) == key and type(model['model'][2]) is bool)
        check(model['sources'] == [digest(s.encode()) for s in render(key)])
        check(len(bytes.fromhex(model['forecast'])) == 32)
        check([g['coded'] for g in model['groups']] == [15875936, 2138496])
        main = model['main']
        check(type(main) is int and main > 0)
        check(cpu(model['training']) > 0 and cpu(model['pricing']) > 0)
        check(len(model['rows']) == 4)
        for j, row in enumerate(model['rows']):
            check(row['columns'] is (j < 2) and row['key'] == (j%2)*87)
            check(type(row['packed']) is int and row['packed'] > 0)
            check(type(row['total']) is int and row['total'] == main + FIXED + row['packed'])
            check(len(bytes.fromhex(row['sha'])) == 32)
    base = grid()['d32_fixed']
    check(rows[0]['forecast'] == base['forecast']['rows'][0]['forecast'])
    check(rows[0]['rows'] == base['repack']['rows'])
    return min(((i,j) for i in range(len(rows)) for j in range(4)),
               key=lambda ij: rows[ij[0]]['rows'][ij[1]]['total'])


def certificate(rows):
    i,j = validate(rows)
    winner = rows[i]['rows'][j]['total']
    clauses = []
    for model in rows:
        key = str(tuple(model['model'])).lower()
        charges = [(model['main'], row['packed']) for row in model['rows']]
        clauses.append(f'  | {key} => {charges}')
    cases = '\n'.join(clauses)
    return plan_text()+f'''
namespace MinArc.ArchDiscovery.Measured
def cost : Key → List Charge
{cases}
  | _ => []

theorem complete : search.all (fun k => decide ((cost k).length = 4)) = true ∧
    (ledger cost).length = 60 := by decide

theorem attained : (ledger cost)[{4*i+j}]? = some {winner} := by decide

theorem certified : {winner} ∈ ledger cost ∧
    ∀ s ∈ shapes, ∀ c ∈ cost (lower s), {winner} ≤ total c :=
  minimum cost {winner} (by decide) (by decide)
end MinArc.ArchDiscovery.Measured
'''


def challenger(rows):
    return min(((i,j) for i in range(1,len(rows)) for j in range(4)),
               key=lambda ij: rows[ij[0]]['rows'][ij[1]]['total'])


def audit(data):
    rows = data['models']
    i,j = validate(rows)
    win = rows[i]['rows'][j]
    verify_native(dict(sha=CONTROL), data['control'])
    k,l = challenger(rows)
    trial = rows[k]['rows'][l]
    verify_native(trial, data['challenger'])
    verify_native(win, data['challenger'] if i else data['control'])
    text = certificate(rows)
    check(text == (ROOT/'proofs/ArchitecturePrices.lean').read_text())
    run_lean(text)
    return dict(model=rows[i]['model'], layout=j, minimum=win['total'],
                saved=569173-win['total'], main=rows[i]['main'], packed=win['packed'],
                fixed=FIXED, forecasts=len(rows), layouts=4*len(rows),
                search_cpu=sum(cpu(m['training'])+cpu(m['pricing']) for m in rows),
                challenger=rows[k]['model'], challenger_bytes=trial['total'],
                native_cpu=cpu(data['control']['cost'])+cpu(data['challenger']['cost']))


def read():
    return json.loads((HERE/'results.json').read_text())
