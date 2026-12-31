"""Per-member V portfolio. Forecasts schedule extra work, never prove a cut."""
from functools import partial
from . import bitpack as bp, transforms as tr, x86_general as beam

PATHS = (b'',) + tuple(bytes([op]) for op in tr.OPS)
OPS = {op: partial(tr.step, op=op) for op in tr.OPS}
BUDGET = 8


def floor(page):
    # Every V opcode is causal. Prefix exceptions are unavoidable at STOP.
    prefix = page[:1024]
    return min(1+len(p)+bp.quote(tr.run(prefix,p),len(page))[0] for p in PATHS)


def classes(page, paths):
    """Learn representatives for this page only. Never merge by sampled price."""
    reps = {}
    for path in paths:
        output = tr.run(page,path)
        if output not in reps or (len(path),path)<(len(reps[output]),reps[output]):
            reps[output] = path
    return reps


def shallow(page, extra=(), audit=None):
    reps = classes(page, (*PATHS,*extra))
    if audit is not None:
        audit['page_aliases'] += len(PATHS)+len(extra)-len(reps)
    _, path, data = min((1+len(p)+bp.quote(x,len(page))[0],p,x)
                        for x,p in reps.items())
    return tr.record(data,path)


def signature(page):
    # Compare actual serialized widths on a prefix, including control bytes.
    prefix = page[:512]
    record = shallow(prefix)
    return len(prefix), len(record), record[1:1+((record[0] >> 4) & 3)]


def predict(raw):
    pages = (len(raw)+bp.LIMIT-1)//bp.LIMIT
    ids = sorted({i*(pages-1)//(BUDGET-1) for i in range(BUDGET)})
    probes = []
    for i in ids:
        pos = i*bp.LIMIT
        page = raw[pos:pos+bp.LIMIT]
        n, cost, path = signature(page)
        probes.append((cost*bp.LIMIT//n, i, path))
    estimate = 1+sum(x[0] for x in probes)*len(raw)//(bp.LIMIT*len(ids))
    return estimate, sorted(probes)


def choose(raw, prior):
    n = len(raw)
    estimate, probes = predict(raw)
    # Charge an extra byte per page as a margin for escalating. The
    # shallow lower bound below cannot rule out multi-op continuations.
    heavy = estimate+(n+bp.LIMIT-1)//bp.LIMIT < len(prior)
    report = dict(estimate=estimate, predicted_gain=len(prior)-estimate,
                  signatures=[(i,w,p.hex()) for w,i,p in probes],
                  heavy_pages=0, reused=0, aliases=0, page_aliases=0, evaluated=0,
                  deeper_skipped=not heavy, lower=1, priced_pages=0)
    if not heavy:
        for pos in range(0,n,bp.LIMIT):
            report['lower'] += floor(raw[pos:pos+bp.LIMIT])
            if report['lower'] >= len(prior):
                report['cut'] = 'shallow_floor'
                return prior, report

    # Exact page equality permits reuse. Only programs (never prices)
    # transfer to nonidentical pages, even with identical signatures.
    cache, learned = {}, set()
    audit = beam.ledger(0)
    if heavy:
        for _, i, _ in probes:
            page = raw[i*bp.LIMIT:(i+1)*bp.LIMIT]
            if page in cache:
                continue
            record = beam.search_page(page, OPS, audit)
            cache[page] = record
            path = record[1:1+((record[0] >> 4) & 3)]
            if len(path)>1:
                learned.add(path)
        report.update(heavy_pages=len(cache), aliases=audit['aliases'],
                      evaluated=audit['evaluated'])
    report['programs'] = [p.hex() for p in sorted(learned)]
    # Cross-price even the training pages. A path learned later can win
    # on an earlier page, including paths that its beam missed.
    cache.clear()
    packet = bytearray(b'V')
    for pos in range(0,n,bp.LIMIT):
        page = raw[pos:pos+bp.LIMIT]
        if page in cache:
            record = cache[page]
            report['reused'] += 1
        else:
            record = shallow(page, learned, report)
            if len(cache)<64:
                cache[page] = record
        packet.extend(record)
        report['priced_pages'] += 1
        if len(packet)>=len(prior):
            report['cut'] = 'exact_prefix'
            return prior, report
    if tr.decode(packet,n)!=raw:
        raise ValueError('controller replay mismatch')
    report['cut'] = 'verified'
    return bytes(packet), report
