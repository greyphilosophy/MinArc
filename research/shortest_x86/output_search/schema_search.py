"""Infer decimal length frames and optional line-count fields from flat bytes."""
from collections import Counter
from dataclasses import dataclass
import re

FIELD = re.compile(rb'(?<![ -~])([ -~]{1,47}?[^0-9\x00-\x1f\x7f-\xff])(0|[1-9][0-9]{0,7})\n')


@dataclass
class Rule:
    prefix: bytes
    records: list
    inner: bytes = b''
    bias: int = 0


def infer(data):
    # A decimal length must land exactly on another instance of the same label.
    chains = {}
    longest = []
    for m in FIELD.finditer(data):
        end = m.end()+int(m[2])
        if end > len(data):
            continue
        chain = chains.pop((m.start(), m[1]), [])
        chain.append((m.start(), m.end(), end))
        key = (end, m[1])
        if len(chain) > len(chains.get(key, ())):
            chains[key] = chain
        if len(chain) > len(longest):
            longest, prefix = chain, m[1]
    if len(longest) < 4:
        return None
    # At most one nested field per frame. Learn a common additive correction.
    votes = Counter()
    for _, start, end in longest:
        lines = data.count(b'\n', start, end)
        cursor = start
        seen = set()
        for m in FIELD.finditer(data, start, end):
            lines -= data.count(b'\n', cursor, m.end())
            cursor = m.end()
            seen.add((m[1], int(m[2])-lines))
        votes.update(sorted(seen))
    rule = Rule(prefix, longest)
    if votes:
        (label, bias), support = votes.most_common(1)[0]
        if support*2 >= len(longest):
            rule.inner, rule.bias = label, bias
    return rule


@dataclass
class Spec:
    start: int
    stop: int
    end: int
    outer: bytes
    skip: int
    inner: bytes
    bias: int
    marks: bytes
    hits: int


def encode(data, rule, mode):
    start, end = rule.records[0][0], rule.records[-1][2]
    inner = rule.inner if mode == 'counts' else b''
    skip = len(rule.prefix) if mode == 'digits' else 0
    marks = bytes(sorted(set(range(256))-set(data[start:end]))[:1+bool(inner)])
    if len(marks) != 1+bool(inner):
        return None
    output = bytearray()
    hits = 0
    for _, body, limit in rule.records:
        output.extend(rule.prefix[:skip]+marks[:1])
        if inner:
            lines = data.count(b'\n', body, limit)
            cursor = body
            for m in FIELD.finditer(data, body, limit):
                lines -= data.count(b'\n', cursor, m.end())
                cursor = m.end()
                if m[1] == inner and int(m[2]) == lines+rule.bias:
                    output.extend(data[body:m.start()]+marks[1:])
                    body = m.end()
                    hits += 1
                    break
        output.extend(data[body:limit])
    spec = Spec(start, start+len(output), end, rule.prefix[skip:], skip,
                inner, rule.bias, marks, hits)
    # Pad in place so downstream predictor positions and other transforms survive.
    return data[:start]+bytes(output).ljust(end-start,b'\0')+data[end:], spec


def restore(packet, s):
    result = bytearray(packet)
    pos = boundary = s.end
    lines = 0
    for c in reversed(packet[s.start:s.stop]):
        if c == s.marks[0]:
            value = s.outer+str(boundary-pos).encode()+b'\n'
            boundary = pos-len(value)-s.skip
            lines = 0
        elif c in s.marks[1:]:
            value = s.inner+str(lines+s.bias).encode()+b'\n'
        else:
            value = bytes([c])
            lines += c == 10
        result[pos-len(value):pos] = value
        pos -= len(value)
    if pos != s.start:
        raise ValueError('invalid expansion')
    return bytes(result)


def reader(s):
    def emit(label, expr):
        literal = ','.join(map(str, label))
        copy = '' if not label else f"""
            static const B label[] = {{{literal}}};
            for (U k=sizeof label; k--; ) data[--p]=label[k];"""
        return f"""
            U n={expr};
            data[--p]=10;
            do {{ data[--p]=48+n%10; n/=10; }} while (n);{copy}"""
    nested = ''
    if s.inner:
        nested = f"""else if (c=={s.marks[1]}) {{
            {emit(s.inner, f'lines+({s.bias})')}
        }}"""
    return f"""
    U p={s.end}, edge=p, lines=0;
    for (U i={s.stop}; i>{s.start}; ) {{
        B c=data[--i];
        if (c=={s.marks[0]}) {{
            {emit(s.outer, 'edge-p')}
            edge=p-{s.skip};
            lines=0;
        }} {nested} else {{
            lines+=c==10;
            data[--p]=c;
        }}
    }}
"""


def price(job):
    import resource
    import tempfile
    from pathlib import Path
    from predict import build, elapsed, clock
    name, data, source, header, flags, out = job
    start = clock()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder/'residual.h').write_text(header)
        image, row = build(folder, data, source, 9, False,
                           definitions=flags+['-DRESIDUAL', '-I.'])
    (out/(name+'.run')).write_bytes(image)
    row.update(plan=name, worker=elapsed(start),
               peak_kib=[resource.getrusage(w).ru_maxrss for w in (0,-1)])
    print(name, row['bytes'], flush=True)
    return row


def main():
    import argparse
    import json
    import resource
    from dataclasses import asdict
    from multiprocessing import get_context
    from pathlib import Path
    import distant
    from optimality import incumbent
    from predict import HERE, calgary, clock, digest, elapsed
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--inherited', action='store_true')
    parser.add_argument('--jobs', type=int, choices=range(1,5), default=1)
    args = parser.parse_args()
    start = clock()
    data = calgary(args.target) if args.target.is_dir() else args.target.read_bytes()
    if not 0 < len(data) < 1 << 24:
        parser.error('expected 1..16777215 bytes')
    rule = infer(data)
    report = dict(target=digest(data), discovery=elapsed(start), jobs=args.jobs,
                  records=len(rule.records) if rule else 0, specs={})
    header = ('#define enrich(h,i,a) ((void)0)\n#ifndef ENCODE\n'
              'static void restore(void) {\n}\n#endif\n')
    flags, plan, undo = [], [], ''
    if args.inherited:
        from invent import definitions, region
        prior = json.loads((HERE/'distant.json').read_text())
        if report['target'] != prior['target']:
            parser.error('inherited mode requires the Calgary manifest')
        header = distant.inherited(data)
        flags = definitions((1, 3), *region(data))
        group, = distant.progressions(distant.discover(data))
        width = min(n for _, n, _ in group[2])
        plan = [(i, width, lag) for i, _, lag in group[2]]
        undo = distant.reader(group)
    args.out.mkdir()
    jobs = []
    for name in ('control','digits','headers','counts'):
        packet, extra = data, ''
        if name != 'control':
            if not rule or (name == 'counts' and not rule.inner):
                continue
            proposal = encode(data, rule, name)
            if not proposal:
                continue
            packet, spec = proposal
            if restore(packet, spec) != data:
                raise ValueError('schema inverse')
            report['specs'][name] = asdict(spec)
            extra = reader(spec)
        source = distant.transform(packet, plan)
        code = header.replace('restore(void) {', 'restore(void) {'+undo+extra)
        jobs.append((name, data, source, code, flags, args.out))
    report['setup'] = elapsed(start)
    with get_context('spawn').Pool(args.jobs, maxtasksperchild=1) as pool:
        results = pool.map(price, jobs, chunksize=1)
        pool.close()
        pool.join()
    if args.inherited and results[0]['sha'] != distant.choose(prior['rows'])['sha']:
        raise ValueError('changed control')
    winner = distant.choose(results)
    report.update(rows=results, best=winner['plan'], winner=winner['sha'],
                  bytes=winner['bytes'], total=elapsed(start),
                  parent_peak_kib=resource.getrusage(0).ru_maxrss)
    report['optimality'] = incumbent(report)
    (args.out/'report.json').write_text(json.dumps(report, indent=2, default=list)+'\n')


if __name__ == '__main__':
    main()
