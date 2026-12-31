"""Bounded expression sharing on the pinned PR 99 reader."""
import json
import subprocess
import sys
from pathlib import Path
from .run import X, HERE, check, clock, elapsed, generate, handoff, link, reader_inputs, sha256
from .verify import audit


def variants():
    report = json.loads((HERE/'report.json').read_text())
    best, case = audit(report)
    check(best['total'] == 571239 and not best['transpose'])
    base = generate(*report['rows'][case['index']]['plan'][1:])
    sys.path.insert(0, str(X/'architecture'))
    from sharing import rewrite
    for mask in range(8):
        src = rewrite(base, 'gain') if mask & 1 else base
        if mask & 4:
            clamp = 'z=z>8?8:z< -8?-8:z;'
            check(src.count(clamp) == 2)
            if mask & 1:
                # The correction stage consumes the first clipped z.
                src = src.replace(clamp, '').replace('sigmoid(float z,U p){',
                    'sigmoid(float &z,U p){'+clamp)
            else:
                src = src.replace(clamp, 'z=clip(z);').replace('U forecast(',
                    'static __attribute__((noinline)) float clip(float z){'+clamp+'return z;} U forecast(')
        if mask & 2:
            check(src.count('*active,') == 1 and src.count('*rows[LAYERS]') == 1)
            src = src.replace('*active,', '').replace('*rows[LAYERS]', '*rows[LAYERS+1]')
            src = src.replace('active=', 'rows[LAYERS]=').replace('active[i]', 'rows[LAYERS][i]')
            check('active' not in src)
        yield mask, src


def search(control, out, prune):
    start = clock()
    out.mkdir()
    raw = control.read_bytes()
    expected, _ = audit(json.loads((HERE/'report.json').read_text()))
    check(sha256(raw).hexdigest() == expected['sha'])
    inner = handoff(raw)
    check(sha256(inner).hexdigest() == expected['inner'])
    packet = inner[-(42581+496323+4573+18253):]
    rows, cuts = [], []
    for mask, model in variants():
        w = out/str(mask)
        w.mkdir()
        reader_inputs(w)
        (w/'main').write_bytes(packet[42581:-22826])
        (w/'adaptive_expert.h').write_text(model)
        limit = min(r['packed'] for r in rows) if prune and rows else None
        try:
            blob, row = link(w, packet, False, limit=limit)
        except subprocess.CalledProcessError as err:
            if limit is None or err.returncode != 73 or len(err.output) != limit:
                raise
            cuts.append([mask, limit])
            continue
        check(len(blob) == 558006 + row['packed'])
        if not mask:
            check(blob == raw)
        (w/'winner').write_bytes(blob)
        rows.append(dict(mask=mask, **row))
        print(mask, row['total'], flush=True)
    data = dict(rows=rows, cuts=cuts, cost=elapsed(start))
    (out/'results.json').write_text(json.dumps(data, indent=2))
    return min(rows, key=lambda r:r['total'])


def native(path, corpus):
    import resource
    sys.path.insert(0, str(X/'classes'))
    from verify_native import corpus as reference
    start = clock()
    target = reference(corpus)
    blob = path.read_bytes()
    path.chmod(0o700)
    p = subprocess.run([path.resolve()], env={}, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE)
    return dict(image=sha256(blob).hexdigest(), status=p.returncode,
                size=len(p.stdout), output=sha256(p.stdout).hexdigest(),
                exact=p.returncode == 0 and p.stdout == target,
                peak_kib=resource.getrusage(-1).ru_maxrss, cost=elapsed(start))


def certify(full, cold):
    rows = full['rows']
    check(len(rows) == 8 and not full['cuts'])
    kept, cuts = [], []
    for i, row in enumerate(rows):
        check(row['mask'] == i and row['main'] == 496323 and not row['transpose'])
        check(row['total'] == 558006 + row['packed'] and row['packed'] > 0)
        check(all(len(bytes.fromhex(row[k])) == 32 for k in ('sha','inner')))
        if kept and row['packed'] >= kept[-1]['packed']:
            cuts.append([i, kept[-1]['packed']])
        else:
            kept.append(row)
    check(rows[0]['sha'] == audit(json.loads((HERE/'report.json').read_text()))[0]['sha'])
    check(kept == cold['rows'] and cuts == cold['cuts'])
    return kept[-1]


def published():
    data = json.loads((HERE/'factor.json').read_text())
    best = certify(data['full'], data['cold'])
    prices = [r['packed'] for r in data['full']['rows']]
    proof = (HERE/'Factor.lean').read_text()
    check(':= '+str(prices) in proof)
    check('price '+str(best['packed'])+' = '+str(best['total']) in proof)
    cached = json.loads((HERE/'replay-result.json').read_text())
    check(cached['image'] == best['sha'] and cached['inner'] == best['inner'])
    check(cached['exact'] and cached['length'] == 3141622 and cached['output'] ==
          '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
    for attempt in data['interrupted']:
        check(attempt['image'] == best['sha'] and attempt['status'] == -9
              and not attempt['exact'] and attempt['size'] == 0)
    return best


def benchmark(control, corpus, out):
    out = out.resolve()
    out.mkdir()
    best = search(control, out/'cold', True)
    search(control, out/'full', False)
    full, cold = (json.loads((out/n/'results.json').read_text()) for n in ('full','cold'))
    check(best == certify(full, cold) == published())
    path = out/'cold'/str(best['mask'])/'winner'
    receipt = native(path, corpus)
    (out/'native.json').write_text(json.dumps(receipt, indent=2))
    check(receipt['exact'])
    return best
