"""Recode the cross4096 checkpoint without reordering neural updates."""
import json
from pathlib import Path
import resource
import subprocess
import sys
from ..sharing import run as r
from ..vocabulary.models import generate
from .bounds import scan, packed_budget
from ..precision.search import image

HERE = Path(__file__).resolve().parent
FIXED = (42267-4800) + 4573 + (18253-4) + 1080
OLD = 569579


def menu():
    yield 0, 0, 0
    yield 0, 0, 1
    for mask in range(2, 16, 2):
        for split, adapt in ((1, 0), (0, 1), (1, 1)):
            yield mask, split, adapt


def once(src, old, new):
    r.check(src.count(old) == 1)
    return src.replace(old, new)


def reader(w, n, boundary, mask, split, adapt):
    src = r.decoder(w, n, True)
    src = once(src, 'cursor=42581;', 'cursor=42267;')
    src = once(src, f'packet+{42581+n}', f'packet+{42267+n}')
    if not (split or adapt):
        return src
    support = (HERE/'routing.h').read_text()
    if split:
        support += (HERE/'lane.h').read_text()
    src = once(src, 'class Der{', support + '\nclass Der{')
    begin = src.index(' U3 z,x=0,q,b,p;', src.index('class Der{'))
    if split:
        end = src.index('int dec(){', begin)
        src = src[:begin]+f'''
Routing routing{{}};
Lane lanes[2]{{}};
Der(){{
    lanes[0].init(packet+42267);
    lanes[1].init(packet+{42267+boundary});
    for(int i=0;i<5;i++)k=k*256+bb[sp++];
}}
'''+src[end:]
    else:
        src = once(src, 'ExpertView post{};', 'ExpertView post{}; Routing routing{};')
    route = f'''unsigned raw=post.forecast(pr);
unsigned g=Routing::group(raw,{mask});
unsigned adjusted={"routing.forecast(raw,g)" if adapt else "raw"};
'''
    update = 'if(predicted<0)routing.observe(raw,g,y);' if adapt else ''
    if split:
        a = src.index('U3 b=post.forecast(pr)*2+1')
        b = src.index('c=c*2+y;', a)
        src = src[:a]+route+'''y=predicted>=0 ? (predicted>>(7-i))&1 : lanes[g].read(adjusted);
'''+update+'post.learn(y);pru();\n'+src[b:]
    else:
        src = once(src, 'U3 b=post.forecast(pr)*2+1', route+'U3 b=adjusted*2+1')
        src = once(src, 'post.learn(y);pru();', update+'post.learn(y);pru();')
    return src


def prepare(w, source):
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        digest, name = line.split()
        data = (source/name).read_bytes()
        r.check(r.sha256(data).hexdigest() == digest)
        (w/name).write_bytes(data)
    expert, trie = generate('cross4096')
    (w/'adaptive_expert.h').write_text(expert)
    (w/'backoff.h').write_text(trie)
    base = (w/'winner.run').read_bytes()
    inner = r.handoff(base)
    packet = inner[-(42267+493761+22826):]
    r.check(len(base) == OLD and packet.endswith(bytes(4)))
    (w/'side').write_bytes(packet[-22826:-18253])
    subprocess.run(['g++', '-O3', '-I', w, HERE/'recode.cpp', '-o', w/'recode'], check=True)
    best = min(json.loads((r.X/'shared.json').read_text())['rows'], key=lambda d:d['total'])
    return packet, r.parse_masks(bytes.fromhex(best['digits']))


def build(w, packet, masks, plan, incumbent, floor, audit):
    start = r.clock()
    mask, split, adapt = plan
    with (w/'forecast').open('rb') as f:
        groups = list(map(int, subprocess.check_output(
            [w/'recode', *map(str, plan)], cwd=w, stdin=f).split()))
    r.check(sum(groups) == r.N-8064)
    first = (w/'first').read_bytes()
    main = first + ((w/'second').read_bytes() if split else b'')
    if not adapt:
        r.check(len(main) >= floor)
    if not any(plan):
        r.check(main == packet[42267:-22826])
    recode = r.elapsed(start)
    src = reader(w, len(main), len(first), *plan)
    payload = packet[:42267]+main+packet[-22826:]
    inner = image(w, src, payload)
    tail = payload[4800:]
    # Let the actual packer prove insufficiency as soon as it has committed
    # enough bytes. Complete that same build separately to audit the bound.
    limit = incumbent - FIXED - len(main)
    pruned = limit <= 0
    if not pruned:
        try:
            result = r.outer(w, inner, tail, masks, limit)
        except subprocess.CalledProcessError as e:
            if e.returncode != 73 or Path(e.cmd[0]) != w/'host' or len(e.output) != limit:
                raise
            pruned = True
    screen = r.elapsed(start)
    if pruned and not audit:
        return dict(plan=plan, main=len(main), limit=limit, pruned=True,
                    lower=FIXED+len(main)+max(0, limit), screen=screen)
    if pruned:
        result = r.outer(w, inner, tail, masks)
    elf, packed, digits = result
    final = r.compact(elf, masks, digits)
    r.check(len(final) == FIXED+len(main)+packed)
    r.check(pruned == (len(final) >= incumbent))
    r.check(r.handoff(final) == inner)
    if not any(plan):
        r.check(final == (w/'winner.run').read_bytes())
    key = f'{mask}-{split}-{adapt}'
    (w/(key+'.run')).write_bytes(final)
    record = dict(plan=plan, events=groups, first=len(first), main=len(main),
                  packed=packed, fixed=FIXED, total=len(final), limit=limit,
                  pruned=pruned, sha=r.sha256(final).hexdigest(),
                  recode=recode, screen=screen, full=r.elapsed(start))
    print(key, len(main), packed, len(final), flush=True)
    return record


def run(w, source, audit=True):
    start = r.clock()
    w.mkdir()
    packet, masks = prepare(w, source)
    report = dict(setup=r.elapsed(start), rows=[], compiler=subprocess.check_output(
        ['g++','--version'],text=True).splitlines()[0])
    floor = scan(w)['floor']
    incumbent = OLD
    best = (w/'winner.run').read_bytes()
    # Reject any fixed-forecast alternative whose *mandatory* reader
    # bytes are already too expensive. No reader lower bound is assumed
    # for a new layout beyond the proven common fixed component.
    report['max_static_packed'] = packed_budget(OLD, FIXED, floor)
    for plan in menu():
        if not audit and not plan[2] and packed_budget(incumbent, FIXED, floor) < 0:
            report['rows'].append(dict(plan=plan, pruned=True, lower=FIXED+floor))
            continue
        row = build(w, packet, masks, plan, incumbent, floor, audit)
        report['rows'].append(row)
        if row.get('total', incumbent) < incumbent:
            incumbent = row['total']
            best = (w/('%d-%d-%d.run' % plan)).read_bytes()
            (w/'winner.run').write_bytes(best)
        report.update(cost=r.elapsed(start), peak_kib=resource.getrusage(-1).ru_maxrss,
                      parent_peak_kib=resource.getrusage(0).ru_maxrss)
    (w/'results.json').write_text(json.dumps(report, indent=2)+'\n')
    return dict(minimum=incumbent, sha=r.sha256(best).hexdigest(), cost=report['cost'])


if __name__ == '__main__':
    run(*(Path(x).resolve() for x in sys.argv[1:]))
