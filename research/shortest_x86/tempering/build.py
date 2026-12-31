import json
from ..champions import bank, project, audit, universe
from ..sharing import run as r

PIN = "a8c956bf8e8621392a88bf82918962b8a0d8e7ce6032d5893e048aaa1cf948b5"


def setup(w, seed, cal):
    manifest = (r.X.parent/'calgary.sha256').read_text().splitlines()
    files = {line.split()[1]:(cal/line.split()[1]).read_bytes() for line in manifest}
    universe.verify_output(files)
    blob = seed.read_bytes()
    r.check(r.sha256(blob).hexdigest() == bank.ANCHOR)
    packet = r.handoff(blob)[-(42581+496323+22826):]
    project.bind(w, audit.read('compact')['trials'][7][1])
    raw = (cal/'geo').read_bytes()
    data = bank.stream(w, (0,0,0), raw)
    r.check(len(data) == 42493)
    (w/'main').write_bytes(packet[42581:-22826])
    (w/'side').write_bytes(packet[-22826:-18253])
    return data+packet[42581:]


def link(w, packet, columns, src, *, old_main=496323, raster=None):
    elf, inner, row = _pack(w, packet, columns, src, old_main, raster)
    r.check(r.handoff(elf)==inner)
    return elf, row


def estimate_packed(w, packet, columns, src, old_main):
    """Only price the reader. A frozen payload cannot run with a new predictor."""
    return _pack(w, packet, columns, src, old_main)[2]['packed']


def compile_inner(w, packet, columns, src, old_main, raster=None):
    (w/'adaptive_expert.h').write_text(src)
    main = (w/'main').read_bytes()
    geo = len(packet) - old_main - 22826
    payload = packet[:geo]+main+packet[-22826:]
    if raster is not None:
        r.check(len(raster)>=4 and raster.endswith(bytes(4)))
        payload = payload[:-18253] + raster
    reader = r.decoder(w,len(main),columns)
    for key, value in [('cursor=42581;', f'cursor={geo};'),
                       ('packet+'+str(42581+len(main)), 'packet+'+str(geo+len(main)))]:
        r.check(reader.count(key)==1)
        reader = reader.replace(key,value)
    return r.image(w,reader,payload), payload


def _pack(w, packet, columns, src, old_main, raster=None):
    inner, payload = compile_inner(w, packet, columns, src, old_main, raster)
    main = (w/'main').read_bytes()
    geo = len(packet) - old_main - 22826
    best = min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda d:d['total'])
    masks = r.parse_masks(bytes.fromhex(best['digits']))
    elf,packed,count = r.outer(w,inner,payload[4800:],masks)
    elf = r.compact(elf,masks,count)
    raster_bytes = 18253 if raster is None else len(raster)
    r.check(len(elf)==len(main)+geo+packed+849+raster_bytes)
    return elf,inner,dict(geo=geo,columns=columns,main=len(main),packed=packed,total=len(elf),
                    sha=r.sha256(elf).hexdigest())


def price_pair(w, packet, data, report, start, filename, **details):
    """Charge the full ELF for each layout and retain the first minimum."""
    for columns in (True, False):
        elf, row = link(w, data + packet[-496323-22826:], columns,
                        bank.synthesize('control'))
        rows = report['rows']
        if not rows or len(elf) < min(x['total'] for x in rows):
            (w/'winner.run').write_bytes(elf)
        rows.append(dict(row, **details))
        print(row, flush=True)
    report['cost'] = r.elapsed(start)
    (w/filename).write_text(json.dumps(report)+'\n')


def validate(spans, order):
    """Verify grid coverage before compiling any data-dependent loop bounds."""
    def shape(plan):
        out = []
        for n, k, m in plan:
            r.check(all(type(x) is int for x in (n,k,m)))
            if n < 0:
                r.check(0 <= k <= 30 and 0 <= m <= 20)
                out.append([n,0])
            else:
                r.check(out and 32 <= n <= 1346 and 2 <= k <= order and 8 <= m <= 248)
                out[-1][1] += n
        return out
    r.check(shape(spans)==shape(audit.read('compact')['trials'][7][1]))
