"""Saturate independent sharing rewrites, then price the linked readers."""
from graph import compile_graph, once
from runner import P, ROOT, clock, elapsed, sha, need, run
import json
import pack
import sys
import os
import hashlib
import subprocess
sys.path.insert(0, str(P(__file__).resolve().parent.parent/'classes'))
from branch_search import positional, handoff, inputs, CACHE


def rewrite(src, rule):
    if rule == 'gain':
        # Check both ordered blocks before extracting a shared function.
        # Only the declaration and destination name may differ.
        left = src.index('gain.i=')
        right = src.index('gain.i=', left + 1)
        first = src[left:src.index(';', src.index('prob=x/', left))+1]
        second = src[right:src.index(';', src.index('finalP=x/', right))+1]
        need(first.replace('float x=', 'x=').replace('prob=', 'finalP=') == second,
             'different gain expressions')
        start = src.index('Bits gain;')
        end = src.index('\n', src.index('prob=x/')) + 9  # newline and indentation
        body = src[start:end].replace('prob=x/', 'return x/')
        src = src[:start] + 'prob=sigmoid(z,p);\n        ' + src[end:]
        start = src.index('gain.i=')
        src = src[:start] + 'finalP=sigmoid(z,p);\n        ' + src[src.index('U v=U(finalP'):]
        return once(src, 'U forecast(', 'static __attribute__((noinline)) float sigmoid(float z,U p){'+body+'}\n    U forecast(')
    if rule == 'slots':
        return src.replace('*banks[7],','').replace('*rows[LAYERS]', '*rows[LAYERS+7]').replace('banks[j]', 'rows[LAYERS+j]')
    if rule == 'byte':
        return once(src, 'U routes[]={0,file,prefix,hist&255,fails&63,order&255,lg*8+(31-__builtin_clz(prefix))};',
                    'unsigned char routes[]={0,(unsigned char)file,(unsigned char)prefix,(unsigned char)hist,(unsigned char)(fails&63),(unsigned char)order,(unsigned char)(lg*8+(31-__builtin_clz(prefix)))};')
    if rule == 'flat':
        return src.replace('correction[7][256]', 'correction[1792]').replace('correction[j][routes[j]]','correction[256*j+routes[j]]')
    raise ValueError(rule)


def closure(src):
    queue = [(src, ())]
    seen = {src}
    for code, path in queue:
        yield code, path
        for rule in ('gain','slots','byte','flat'):
            if rule not in path:
                new = rewrite(code, rule)
                if new not in seen:
                    seen.add(new)
                    queue.append((new, path+(rule,)))


def solve(seed, base, out, prune=True):
    t = clock()
    src = compile_graph((seed/'adaptive_expert.h').read_text(), (4,0,1))
    plan = inputs()[-1]
    need(sha(src.encode()) == plan['model'], 'plan')
    raw = base.read_bytes()
    need(sha(raw) == plan['pictures'][0][1], 'control')
    start = 1086 + plan['pictures'][0][0] + 37781
    main = raw[start:start+plan['main']]
    pic = raw[-18249:] + bytes(4)
    results = []
    cuts = []
    fixed = 1080 + 37781 + len(main) + 4573 + len(pic) - 4
    for i,(model,path) in enumerate(closure(src)):
        work = out/str(i)
        work.mkdir()
        (work/'adaptive_expert.h').write_text(model)
        limit = min(r[2] for r in results) if prune and results else None
        row = pack.build(seed, work, main, pic, 2, trace_digest=None, limit=limit)
        if row is None:
            cuts.append([i, fixed + limit])
            continue
        image = positional((work/'2/winner').read_bytes())
        need(sha(handoff(image)) == row['inner'], 'handoff')
        (work/'image').write_bytes(image)
        results.append([i,path,row['packed'],len(image),sha(image)])
    (out/'results.json').write_text(json.dumps(dict(rows=results,cuts=cuts,cost=elapsed(t)),indent=2))
    return min(results,key=lambda r:r[3])


def verify(work, cache):
    t = clock()
    for name, expected in CACHE.items():
        with (cache/name).open('rb') as f:
            need(hashlib.file_digest(f, 'sha256').hexdigest() == expected, name)
    run(work, 'g++', '-O3', '-ffp-contract=off', '-I.', ROOT/'forecast.cpp', '-o', 'predict')
    with (work/'trace').open('wb') as out:
        subprocess.run(['./predict', cache/'signals', cache/'levels', '18022496'],
                       cwd=work, stdout=out, check=True)
    with (work/'trace').open('rb') as f:
        trace = hashlib.file_digest(f, 'sha256').hexdigest()
    need(trace == inputs()[-1]['trace'], 'forecast drift')
    return dict(trace=trace, cost=elapsed(t))


def benchmark(control, corpus, cache, out):
    import prepare
    control, corpus, cache, out = (p.resolve() for p in (control, corpus, cache, out))
    out.mkdir()
    cwd = P.cwd()
    try:
        os.chdir(out)
        setup = prepare.bootstrap(control, corpus, cache)
        best = solve(out/'seed', cache/'26-2.run', out)
        replay = verify(out/str(best[0]), cache)
        need(best == audit(), 'different toolchain or winner')
        cached = cached_check(out/str(best[0]), cache, corpus)
        return dict(winner=best, setup=setup, replay=replay, cached=cached)
    finally:
        os.chdir(cwd)


def audit():
    data = json.loads((ROOT/'sharing.json').read_text())
    rows = data['rows']
    need(len(rows) == 16, 'coverage')
    seen = set()
    for i, (index, path, packed, total, h) in enumerate(rows):
        need(i == index and set(path) <= {'gain','slots','byte','flat'}
             and len(path) == len(set(path)), 'invalid rewrite')
        seen.add(frozenset(path))
        need(total == 1080+packed+37781+496255+4573+18253-4
             and len(bytes.fromhex(h)) == 32, 'price')
    need(len(seen) == 16, 'missing combination')
    best = min(rows, key=lambda r: r[3])
    proof = (ROOT/'Sharing.lean').read_text()
    need(':= '+str([r[2] for r in rows]) in proof, 'Lean prices')
    cold = data['cold']
    kept = []
    cuts = []
    for row in rows:
        if kept and row[3] >= kept[-1][3]:
            cuts.append([row[0], kept[-1][3]])
        else:
            kept.append(row)
    need(cold['rows'] == kept and cold['cuts'] == cuts, 'cut coverage')
    cached = data['cached']
    need(cached['image'] == best[4] and cached['exact']
         and cached['size'] == 3141622
         and cached['output'] == '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124',
         'cached replay')
    need(data['replay']['trace'] == inputs()[-1]['trace'], 'forecasts')
    return best


def cached_check(work, cache, corpus):
    """Verify the compiled decoder and its forecast-assisted counterpart."""
    from research.shortest_x86.precision.search import image
    from research.shortest_x86.sharing.run import reader_inputs
    from verify_native import corpus as reference
    import shutil
    import tempfile
    t = clock()
    target = reference(corpus)
    blob = (work/'image').read_bytes()
    need(sha(blob) == 'eb92c0375ca7cac14e3e6be0ef95ff39d9126047f35a0cf3b715735300614d11', 'winner')
    inner = handoff(blob)
    packet = inner[-(42581+496255+4573+18253):]
    with tempfile.TemporaryDirectory() as tmp:
        root = P(tmp)
        reader_inputs(root)
        shutil.copy(work/'adaptive_expert.h', root/'adaptive_expert.h')
        src = (work/'2/decoder.cpp').read_text()
        need(image(root, src, packet) == inner, 'inner mismatch')
        if not (work/'trace').exists():
            verify(work, cache)
        with (work/'trace').open('rb') as f:
            need(hashlib.file_digest(f, 'sha256').hexdigest() == inputs()[-1]['trace'], 'trace')
        (root/'forecast').symlink_to((work/'trace').resolve())
        image(root, src, packet, True)
        output = subprocess.check_output([root/'image'], cwd=root)
    need(output == target, 'Calgary')
    return dict(image=sha(blob), inner=sha(inner), exact=True, size=len(output),
                output=sha(output), cost=elapsed(t))
