"""Private full Calgary forecasting and standalone pricing."""
import json
from pathlib import Path
import subprocess
from ..suffix.screen import compile_model, signals
from ..compact_routes.proof import CONTROL
from ..champions.native import verify_pinned
from ..capacity.bench import GEO, SIDE, configure, audit, digest, r
from ..tempering.build import link
from ..width_tiers import repack
from .model import canonical, render


def tag(key):
    return 'w%d-g%d' % key[:2] + ('-fold' if key[2] else '')


def forecast(w, key, path):
    w.mkdir()
    start = r.clock()
    compile_model(w, key, render)
    with (w/'forecast').open('wb') as out:
        subprocess.run([w/'probe', path, str(r.N)], stdout=out, check=True)
    r.check((w/'forecast').stat().st_size == 4*r.N)
    (w/'time.json').write_text(json.dumps(r.elapsed(start)))
    print('forecast', key, flush=True)


def price(folder, key, control):
    w = folder/tag(key)
    start = r.clock()
    raw = control.read_bytes()
    r.check(len(raw) == 569173 and digest(raw) == CONTROL)
    packet = r.handoff(raw)[-(GEO + 493023 + SIDE):]
    src, trie = render(key)
    r.check((w/'adaptive_expert.h').read_text() == src)
    r.check((w/'backoff.h').read_text() == trie)
    header = configure(w, audit.read('descent')['winner'], audit.read('pool')['params'], 64)
    (w/'composition.h').write_text(header)
    (w/'side').write_bytes(packet[-SIDE:-18253])
    subprocess.run(['g++', '-O3', '-I', w, r.X/'precision/trace.cpp',
                    '-o', w/'trace'], check=True)
    with (w/'forecast').open('rb') as f:
        groups = json.loads(subprocess.check_output([w/'trace', '0', '8'], cwd=w, stdin=f))
    main = (w/'main').read_bytes()
    if key == (64, 1, False):
        r.check(main == packet[GEO:-SIDE])
    rows = [link(w, packet, c, src, old_main=493023)[1] for c in (True, False)]
    (w/'results.json').write_text(json.dumps(dict(rows=rows)))
    result = repack.run(folder/(tag(key)+'-keys'), w, tag(key), lambda _: (src, trie))
    data = dict(model=key, main=len(main), groups=groups, sources=result['sources'],
                rows=result['rows'], forecast=digest((w/'forecast').read_bytes()),
                training=json.loads((w/'time.json').read_text()), pricing=r.elapsed(start))
    (w/'ledger.json').write_text(json.dumps(data))
    return data


def run_one(folder, key, path, control):
    forecast(folder/tag(key), key, path)
    return price(folder, key, control)


def finish(folder, models, corpus, control):
    from .proof import certificate, run_lean, validate
    i,j = validate(models)
    best = models[i]['rows'][j]
    src = certificate(models)
    (folder/'ArchitecturePrices.lean').write_text(src)
    run_lean(src)
    # Replay the best new architecture even when the incumbent wins.
    from .proof import challenger
    k,l = challenger(models)
    trial = models[k]['rows'][l]
    exe = folder/(tag(canonical()[k])+'-keys')/'winner.run'
    verify_pinned(exe, corpus, folder/'challenger.json', trial['total'], trial['sha'])
    verify_pinned(control, corpus, folder/'control.json', 569173, CONTROL)
    data = dict(models=models, challenger=json.loads((folder/'challenger.json').read_text()),
                control=json.loads((folder/'control.json').read_text()))
    (folder/'results.json').write_text(json.dumps(data, indent=1)+'\n')
    return best


def bench(folder, corpus, control, path, jobs):
    from concurrent.futures import ProcessPoolExecutor
    from .proof import preflight
    plans = preflight()
    signals(path)
    r.check(digest(control.read_bytes()) == CONTROL)
    folder.mkdir(mode=0o700)
    with ProcessPoolExecutor(jobs) as pool:
        futures = [pool.submit(run_one, folder, key, path, control) for key in plans]
        models = [f.result() for f in futures]
    return finish(folder, models, corpus, control)


def main():
    import argparse
    from .proof import audit as replay, preflight, read
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest='action', required=True)
    cmd.add_parser('audit')
    cmd.add_parser('plan')
    run = cmd.add_parser('bench')
    for name in ('folder','corpus','control','signals'):
        run.add_argument(name, type=lambda p: Path(p).resolve())
    run.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    if args.action == 'bench':
        print(bench(args.folder, args.corpus, args.control, args.signals, args.jobs))
    elif args.action == 'plan':
        print(preflight())
    else:
        print(json.dumps(replay(read()), indent=2))
