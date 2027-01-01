"""Prefix ranking, full teacher replay, and native four-layout pricing."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from ..four_heads import bench as b
from ..four_heads.worker import reference
from ..sharing.run import reader_inputs
from .model import FLAGS, MENU, generate, portable

HERE = Path(__file__).resolve().parent
CONTROL = {'incumbent': 'incumbent', 'h00': 'shared4096'}
REQUIRED = ('incumbent', 'h00', 'h01', 'h02', 'h04', 'h08', 'h16', 'h31')
BITS = 65536


def shortlist(loss):
    if set(loss) != {'incumbent', *MENU} or any(not (0 < x < 16*BITS) for x in loss.values()):
        raise ValueError('need all 33 finite prefix losses')
    ranked = sorted(set(MENU)-set(REQUIRED), key=lambda n:(loss[n], n))
    return REQUIRED + tuple(ranked[:2])


def audited_menu():
    values = json.loads((HERE/'prefix.json').read_text(), parse_float=Decimal)
    menu = shortlist(values)
    scaled = [int(values[name]*10**8) for name in MENU]
    if ('def losses : List Nat :=\n  '+str(scaled)+'\n') not in (HERE/'HeadSearch.lean').read_text():
        raise ValueError('prefix results differ from Lean inputs')
    return menu


def screen(root, signals):
    b.signals(signals)
    root.mkdir(mode=0o700)
    loss = {}
    for name in ('incumbent', *MENU):
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            w = Path(tmp)
            b.compile_model(w, name, portable)
            out = subprocess.check_output([w/'probe', signals, str(BITS)])
            loss[name] = float(out.split()[0])
            print(name, loss[name], flush=True)
    (root/'prefix.json').write_text(json.dumps(loss, indent=2)+'\n')
    return shortlist(loss)


def price_trace(w, forecast):
    reader_inputs(w)
    # Only four lookahead bytes beyond arithmetic termination are read.
    (w/'side').write_bytes(bytes(4))
    subprocess.run(['g++','-O3','-I',w,b.d.r.X/'precision/trace.cpp','-o',w/'trace'], check=True)
    with forecast.open('rb') as f:
        groups = json.loads(subprocess.check_output([w/'trace','0','8'], cwd=w, stdin=f))
    if [g['coded'] for g in groups] != [15875936,2138496]:
        raise ValueError('wrong group lengths')
    return (w/'main').stat().st_size, groups


def check_file(path, name, pins):
    if path.stat().st_size != 4*b.d.r.N:
        raise ValueError('wrong forecast length')
    digest = b.d.digest(path)
    if name in CONTROL and digest != pins[CONTROL[name]]:
        raise ValueError('control forecast mismatch')
    return digest


def emit(root, signals, shard, menu):
    if sys.byteorder != 'little':
        raise ValueError('little endian required')
    b.signals(signals)
    pins = reference()
    root.mkdir(mode=0o700)
    for name in menu[shard::2]:
        start = time.monotonic()
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            w = Path(tmp)
            b.compile_model(w, name, portable)
            forecast = w/'forecast'
            with forecast.open('xb') as f:
                subprocess.run([w/'probe', signals, str(b.d.r.N)], stdout=f, check=True)
            digest = check_file(forecast, name, pins)
            main, groups = price_trace(w, forecast)
            if name in CONTROL and main != {'incumbent':493023, 'h00':493532}[name]:
                raise ValueError('control arithmetic mismatch')
            forecast.rename(root/(name+'.forecast'))
            row = dict(name=name, forecast=digest, main=main, groups=groups,
                       max_packed_to_win=507769-main, target=569139, seconds=time.monotonic()-start,
                       arch=platform.machine())
            (root/(name+'.json')).write_text(json.dumps(row, indent=2)+'\n')
            print(json.dumps(row), flush=True)


def resume(root, seed, corpus, cache, menu):
    if sys.platform != 'linux' or platform.machine() != 'x86_64':
        raise ValueError('native Linux x86-64 required')
    pins = reference()
    root.mkdir(mode=0o700)
    rows = []
    for name in menu:
        w = root/name
        w.mkdir()
        forecast = w/'forecast'
        shutil.copyfile(cache/(name+'.forecast'), forecast)
        digest = check_file(forecast, name, pins)
        receipt = json.loads((cache/(name+'.json')).read_text())
        if receipt['forecast'] != digest or receipt['name'] != name:
            raise ValueError('transfer mismatch')
        row = b.d.pack_forecast(root, seed, corpus, name, forecast, generate, {}, b.d.r.clock())
        if receipt['main'] != row['main']:
            raise ValueError('arithmetic mismatch')
        row['native'] = b.d.verify(root, corpus, row)
        if not row['native']['exact']:
            raise ValueError('standalone mismatch')
        rows.append(row)
        (root/(name+'.json')).write_text(json.dumps(row, indent=2))
    name, best = min(((r['name'], x) for r in rows for x in r['layouts']),
                     key=lambda pair:pair[1]['total'])
    shutil.copy(root/(name+'-keys')/'winner.run', root/'best.run')
    if b.d.digest(root/'best.run') != best['sha']:
        raise ValueError('wrong winner')
    (root/'report.json').write_text(json.dumps(dict(rows=rows,winner=name,best=best,delta_vs_main=best["total"]-569139),indent=2))
    return name, best


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode',required=True)
    sub.add_parser('audit')
    for cmd, paths in [('compact',('directory','seed','corpus','forecast')),
                       ('wide',('directory','cache','signals')),
                       ('tiers',('directory','cache','signals')),
                       ('wide-native',('directory','seed','corpus','forecast'))]:
        cmd_parser = sub.add_parser(cmd)
        for path in paths:
            cmd_parser.add_argument(path,type=lambda x:Path(x).resolve())
        if cmd=='wide-native':
            cmd_parser.add_argument('model')
            cmd_parser.add_argument('--long20',action='store_true')
    sub.add_parser('joint').add_argument('cache',type=Path)
    for cmd in ('screen','emit','resume'):
        p = sub.add_parser(cmd)
        for key in (('directory','seed','corpus','cache') if cmd=='resume' else ('directory','signals')):
            p.add_argument(key,type=lambda x:Path(x).resolve())
        if cmd=='emit':
            p.add_argument('shard',type=int,choices=[0,1])
    a = parser.parse_args(argv)
    menu = audited_menu()
    if a.mode=='audit':
        print(FLAGS,menu)
    elif a.mode=='compact':
        from .compact import run
        print(run(a.directory,a.seed,a.corpus,a.forecast))
    elif a.mode=='tiers':
        from .tiers import run
        run(a.directory,a.cache,a.signals)
    elif a.mode=='wide':
        from .wide import run
        run(a.directory,a.cache,a.signals)
    elif a.mode=='wide-native':
        from .wide import native
        print(native(a.directory,a.seed,a.corpus,a.forecast,a.model,a.long20))
    elif a.mode=='joint':
        from .joint import run
        print(json.dumps(run(a.cache.resolve()),indent=2))
    elif a.mode=='screen':
        print(screen(a.directory,a.signals))
    elif a.mode=='emit':
        emit(a.directory,a.signals,a.shard,menu)
    else:
        print(resume(a.directory,a.seed,a.corpus,a.cache,menu))


if __name__ == '__main__':
    main()
