"""Exact search over the bounded grammar in Grammar.lean (pinned Calgary inputs)."""

import argparse
import json
import struct
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from historical import ROOT, cases, clock, digest, elapsed, s
from joint import DECISIONS, MIXES, collect, encoder, extract, validate, validator
from pasqda.joint import adapt, once, probe


def paired_source(src, mask):
    # The two programs differ only inside PicModel, unused until the final
    # file. Snapshot the live predictor rather than recomputing thirteen files.
    if not 0 <= mask < 8:
        raise ValueError('prefix mask')
    code = probe(src, mask)
    code = once(code, 'class PicModel{', 'static bool alt;\nclass PicModel{')
    code = once(code, 'ch(1),ch(2),ch(217),i++', 'ch(1),ch(2),ch(alt?216:217),i++')
    code = once(code, 'ch(216),ch(432),ch(215),i++', 'ch(216),ch(alt?217:432),ch(215),i++')
    code = once(
        code,
        'ss=fsiz[i];',
        '''ss=fsiz[i];
if(i==13){
    long offset=ftell(stdin);
    if(offset<0 || fflush(stdout))return 10;
    pid_t pid=fork();
    if(pid<0)return 11;
    if(!pid){
        alt=true;
        fnam[i]="alt.pic";
        if(!freopen(argv[2],"rb",stdin)||fseek(stdin,offset,SEEK_SET)
            ||!freopen("suffix","wb",stdout))return 12;
    } else {
        int status;
        if(waitpid(pid,&status,0)!=pid || status)return 13;
        if(fseek(stdin,offset,SEEK_SET))return 14;
    }
}''',
    )
    return '#include<unistd.h>\n#include<sys/wait.h>\n' + code


def capture(folder, mask, teacher, target):
    t = clock()
    w = folder / ('prefix' + str(mask))
    w.mkdir()
    src = paired_source((folder / 'd.c').read_text(), mask)
    (w / 'probe.cpp').write_text(src)
    subprocess.run(
        [
            'g++',
            '-O3',
            '-fpermissive',
            '-fwrapv',
            '-fno-strict-aliasing',
            '-w',
            '-I',
            folder,
            'probe.cpp',
            '-o',
            'probe',
        ],
        cwd=w,
        check=True,
    )
    build = elapsed(t)
    t = clock()
    with tempfile.TemporaryDirectory(dir=w) as tmp, (w / 'pairs').open('wb') as out, teacher.open(
        'rb'
    ) as inp:
        subprocess.run(
            [w / 'probe', folder / '1', teacher],
            stdin=inp,
            stdout=out,
            cwd=tmp,
            env={},
            check=True,
            timeout=1200,
        )
        names = [
            line.split()[1] for line in (s.ROOT.parent / 'calgary.sha256').read_text().splitlines()
        ]
        root = Path(tmp)
        if (
            b''.join((root / n).read_bytes() for n in names) != target
            or (root / 'pic').read_bytes() != (root / 'alt.pic').read_bytes()
        ):
            raise ValueError('probe output')
        if out.tell() != DECISIONS * 6 or (root / 'suffix').stat().st_size != 513217 * 8 * 6:
            raise ValueError('trace length')
        (root / 'suffix').rename(w / 'suffix')
    return dict(build=build, run=elapsed(t), output_sha256=digest(target))


# The explicit section prevents the packet being interleaved with compiler
# constants. Alignment after the input bytes is the only variable gap.
def script(tail):
    ld = (ROOT / 'image.ld').read_text()
    ld = once(ld, '*(.rodata*)', '*(.rodata*) prefixEnd = .;' + ('' if tail else ' *(.stream)'))
    ld = once(
        ld, '*(.data .data.*)', '*(.data .data.*) fixedEnd = .;' + (' *(.stream)' if tail else '')
    )
    return ld


def emit(work, tail, packet):
    tools = s.backend()
    (work / 'image.ld').write_text(script(tail))
    (work / 'payload').write_bytes(packet)
    tools.tool(work, 'gcc', '-c', 'packet.S', '-o', 'packet.o')
    tools.tool(
        work, 'ld', '--build-id=none', '-T', 'image.ld', 'decoder.o', 'packet.o', '-o', 'image'
    )
    syms = {
        v[2]: int(v[0], 16) - s.BASE
        for line in tools.tool(work, 'nm', 'image').splitlines()
        if len(v := line.split()) == 3
    }
    tools.strip_sections(work / 'image')
    blob = (work / 'image').read_bytes()
    start = syms[b'prefixEnd']
    data_start = struct.unpack_from('<Q', blob, 64 + 56 + 8)[0]
    fixed = syms[b'fixedEnd'] - data_start - 4096
    offset = data_start + fixed if tail else start
    if not (
        syms[b'packet'] == offset + (4096 if tail else 0)
        and syms[b'packet_end'] == syms[b'packet'] + len(packet)
        and blob[offset : offset + len(packet)] == packet
        and fixed > 0
        and data_start == align(start + (0 if tail else len(packet)))
        and len(blob) == data_start + fixed + (len(packet) if tail else 0)
    ):
        raise ValueError('unexpected two-segment layout')
    return blob, dict(
        prefix=start,
        fixed=fixed,
        code=syms[b'codeEnd'] - syms[b'codeStart'],
        offset=syms[b'codeStart'],
    )


def align(n):
    return (n + 31) // 32 * 32


def prepare(folder, mask, mix, compact):
    t = clock()
    mask = int(mask)
    w = folder / f'obj-{mask}-{mix}-{int(compact)}'
    w.mkdir()
    tools = s.backend()
    shutil.copyfile(ROOT / 'pre.h', w / 'pre.h')
    header = (ROOT / 'joint.h').read_text()
    if mask & 2:
        header = once(header, '++fnu==2', '++fnu==1')
    (w / 'run.h').write_text(header)
    (w / 'decoder.cpp').write_text(adapt(folder, mask, mix, compact))
    (w / 'packet.S').write_text(
        '.section .stream,"a"\n.global packet,packet_end\npacket:\n.incbin "payload"\npacket_end:\n.section .note.GNU-stack,"",@progbits\n'
    )
    tools.tool(
        w,
        'g++',
        '-std=gnu++17',
        '-Oz',
        '-fno-inline-functions-called-once',
        '-fpermissive',
        '-fno-strict-aliasing',
        '-fwrapv',
        '-nostdlib',
        '-ffreestanding',
        '-static',
        '-fno-stack-protector',
        '-fno-asynchronous-unwind-tables',
        '-fno-exceptions',
        '-fno-rtti',
        '-fno-pie',
        '-no-pie',
        '-c',
        'decoder.cpp',
        '-o',
        'decoder.o',
    )
    _, shape = emit(w, False, b'')
    return dict(mask=mask, mix=mix, compact=compact, **shape, template=elapsed(t))


def streams(folder, mask, trace, original):
    w = folder / f'stream{mask}'
    w.mkdir()
    t = clock()
    with trace.open('rb') as f:
        subprocess.run([folder / 'recode'], cwd=w, stdin=f, check=True)
    encoding = elapsed(t)
    validation = validate(folder, w.name, trace, original)
    if mask == 0 and (w / 'rh.bin').read_bytes() != original[:-5702]:
        raise ValueError('round trip changed the reference packet')
    return dict(mask=mask, encode=encoding, validate=validation)


def consume(folder, mask, original):
    w = folder / f'prefix{mask}'
    trace = w / 'pairs'
    first = streams(folder, mask, trace, original)
    t = clock()
    with trace.open('r+b') as pairs, (w / 'suffix').open('rb') as suffix:
        pairs.seek(-513217 * 8 * 6, os.SEEK_END)
        shutil.copyfileobj(suffix, pairs)
        if pairs.tell() != 6 * DECISIONS:
            raise ValueError('picture boundary')
    (w / 'suffix').unlink()
    first['splice'] = elapsed(t)
    second = streams(folder, mask + 8, trace, original)
    trace.unlink()
    return [first, second]


def normalize(edits):
    """Toggle source options before compiling. The edit word is not shipped."""
    if len(edits) > 8 or any(type(e) is not int or not 0 <= e < 4 for e in edits):
        raise ValueError('outside bounded grammar')
    mask = 0
    for e in edits:
        mask ^= 1 << e
    return mask


def enumerate_masks():
    # Dynamic programming on the quotient, counting repeated spellings
    # without allocating one entry per equivalent program.
    layer = {0: 1}
    counts = [0] * 16
    for length in range(9):
        nxt = {}
        for mask, n in layer.items():
            counts[mask] += n
            if length < 8:
                for edit in range(4):
                    new = mask ^ normalize([edit])
                    nxt[new] = nxt.get(new, 0) + n
        layer = nxt
    if not all(counts):
        raise ValueError('incomplete quotient')
    return counts


def shapes():
    for mask in range(16):
        for mix in MIXES:
            for compact in (True, False):
                yield mask, mix, compact


def price(row, tail):
    front, data, packet = row['prefix'], row['fixed'], row['main'] + 5702
    if tail:
        return align(front) + data + packet
    return align(front + packet) + data


def search(folder, templates, original):
    t = clock()
    if [(r['mask'], r['mix'], r['compact']) for r in templates] != list(shapes()):
        raise ValueError('template coverage')
    best = None
    ties = []
    for i, r in enumerate(templates):
        mask, mix, compact = r['mask'], r['mix'], r['compact']
        path = folder / f'stream{mask}' / (mix + '.bin')
        main = path.read_bytes()
        packet = main + original[-5702:]
        lower = r['prefix'] + r['fixed'] + len(packet)
        r.update(
            id=i,
            main=len(main),
            packet_sha256=digest(packet),
            lower=lower,
            cut=best is not None and lower > best,
        )
        if r['cut']:
            continue
        w = folder / f'obj-{mask}-{mix}-{int(compact)}'
        r['images'] = []
        for tail in (False, True):
            blob, shape = emit(w, tail, packet)
            if any(r[k] != v for k, v in shape.items()) or len(blob) != price(r, tail):
                raise ValueError('ELF sizing mismatch')
            image = dict(tail=tail, total=len(blob), sha256=digest(blob))
            r['images'].append(image)
            if best is None or len(blob) < best:
                best = len(blob)
                ties = []
            if len(blob) == best:
                ties.append((i, tail))
                (w / f'best{int(tail)}').write_bytes(blob)
    return dict(rows=templates, bytes=best, ties=ties, search=elapsed(t))


def proof_input(report):
    def nat(n):
        if type(n) is not int or not 0 <= n < 2**32:
            raise ValueError('expected unsigned integer')
        return str(n)

    def boolean(b):
        if type(b) is not bool:
            raise ValueError('expected boolean')
        return str(b).lower()

    rows = report['rows']
    if [(r['mask'], r['mix'], r['compact']) for r in rows] != list(shapes()):
        raise ValueError('wrong template order')
    records = []
    for i, r in enumerate(rows):
        if r['id'] != i or r['lower'] != r['prefix'] + r['fixed'] + r['main'] + 5702:
            raise ValueError('wrong row')
        if not r['cut'] and [(x['tail'], x['total']) for x in r['images']] != [
            (t, price(r, t)) for t in (False, True)
        ]:
            raise ValueError('missing or mispriced leaf')
        fields = [nat(r[k]) for k in ('id', 'prefix', 'fixed', 'main')] + [boolean(r['cut'])]
        records.append('⟨' + ','.join(fields) + '⟩')
    i, t = report['ties'][0]
    text = (s.ROOT / 'Grammar.lean').read_text()
    text += '\nopen Grammar\nset_option maxRecDepth 8192\nset_option maxHeartbeats 8000000\n'
    text += 'def ledger : List Row := [\n' + ',\n'.join(records) + ']\n'
    text += f'theorem checkedLedger : certified ledger {nat(i)} {boolean(t)} {nat(report["bytes"])} = true := by decide\n'
    text += f"""theorem minimum : ∀ p : Program, ∀ cost, realizes ledger p cost →
    {nat(report['bytes'])} ≤ cost := (optimal ledger _ _ _ checkedLedger).2.2
"""
    if len(report['ties']) == 1:
        text += f"""theorem uniqueLayout : isolated ledger {nat(i)} {boolean(t)} {nat(report['bytes'])} = true := by decide
"""
    # Include the older controls as a separate comparison. They are
    # observations from joint.json, outside the new generative grammar.
    from joint import entries

    previous = json.loads((s.ROOT / 'joint.json').read_text())
    old = [nat(r['total']) for r in entries(previous) + previous['controls']]
    if len(old) != 32:
        raise ValueError('incomplete prior benchmark')
    text += f"example : ([{','.join(old)}] : List Nat).all (fun k => decide ({nat(report['bytes'])} ≤ k)) = true := by decide\n"
    return text


def prove(report):
    t = clock()
    subprocess.run(
        ['lean', '-j1', '-DwarningAsError=true', '--stdin'],
        input=proof_input(report),
        text=True,
        check=True,
    )
    return elapsed(t)


def cross_check(folder, report, original):
    """Link even pruned leaves. This is independent of the search decision."""
    t = clock()
    hashes = []
    prices = []
    for r in report['rows']:
        mask, mix, compact = r['mask'], r['mix'], r['compact']
        w = folder / f'obj-{mask}-{mix}-{int(compact)}'
        packet = (folder / f'stream{mask}' / (mix + '.bin')).read_bytes() + original[-5702:]
        if digest(packet) != r['packet_sha256']:
            raise ValueError('packet changed')
        for tail in (False, True):
            blob, shape = emit(w, tail, packet)
            if any(r[k] != v for k, v in shape.items()) or len(blob) != price(r, tail):
                raise ValueError('layout check failed')
            hashes.append(digest(blob))
            if not r['cut'] and hashes[-1] != r['images'][int(tail)]['sha256']:
                raise ValueError('image changed')
            prices.append((len(blob), r['id'], tail))
    best = min(prices)[0]
    if best != report['bytes'] or [(i, t) for n, i, t in prices if n == best] != report['ties']:
        raise ValueError('exhaustive comparison disagrees')
    return dict(
        images=len(prices),
        unique=len(set(hashes)),
        sha256=digest(''.join(hashes).encode()),
        timing=elapsed(t),
    )


def check_report(report):
    if report['counts'] != enumerate_masks():
        raise ValueError('edit counts')
    best = report['bytes']
    ties = [[r['id'], t] for r in report['rows'] for t in (False, True) if price(r, t) == best]
    if not ties or ties != [list(x) for x in report['ties']]:
        raise ValueError('wrong ties')
    i, tail = ties[0]
    win = report['winner']
    if win['sha256'] != report['rows'][i]['images'][int(tail)]['sha256'] or win['total'] != best:
        raise ValueError('wrong winner')
    r = report['rows'][i]
    if (
        win['code'] != r['code']
        or win['offset'] != r['offset']
        or win['code'] + win['other'] + r['main'] + 5702 != best
        or win['output_bytes'] != 3141622
        or win['output_sha256']
        != '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124'
    ):
        raise ValueError('winner metadata')
    phases = report['phases']
    if [s['mask'] for s in phases['streams']] != list(range(16)) or report['cross_check'][
        'images'
    ] != 320:
        raise ValueError('benchmark coverage')
    probes = [phases['teacher'], phases['picture'], *phases['captures']]
    if len(probes) != 9 or any(p['output_sha256'] != win['output_sha256'] for p in probes):
        raise ValueError('probe output')
    if 'cpu_seconds' in report and (
        costs(report) != report['cpu_seconds']
        or round(sum(costs(report).values()), 6) != report['phase_cpu_s']
    ):
        raise ValueError('phase timing mismatch')
    return prove(report)


def costs(report):
    p = report['phases']
    probes = [p['teacher'], p['picture'], *p['captures']]
    win = report['winner']
    cpu = dict(
        prepare=p['prepare']['cpu_s'],
        build_tools=sum(p[k]['cpu_s'] for k in ('encoder', 'validator'))
        + sum(r['build']['cpu_s'] for r in probes),
        capture=sum(r['run']['cpu_s'] for r in probes),
        templates=sum(r['template']['cpu_s'] for r in report['rows']),
        search=report['search']['cpu_s'],
        cross_check=report['cross_check']['timing']['cpu_s'],
        lean=report['proof']['cpu_s'],
        audit=sum(win[k]['cpu_s'] for k in ('lift', 'dispatch') if k in win),
        replay=win['replay']['cpu_s'],
    )
    for k in ('splice', 'encode', 'validate'):
        cpu[k] = sum(r[k]['cpu_s'] for r in p['streams'] if k in r)
    return {k: round(v, 6) for k, v in cpu.items()}


def finalize(folder, templates, original, target, phases, output, rattle=None, prior=None):
    from predictor import replay
    from encoding import lift
    from certified import audit

    counts = enumerate_masks()
    report = search(folder, templates, original)
    report.update(counts=counts, phases=phases)
    i, tail = report['ties'][0]
    row = templates[i]
    w = folder / f"obj-{row['mask']}-{row['mix']}-{int(row['compact'])}"
    blob = (w / f'best{int(tail)}').read_bytes()
    win = dict(
        row['images'][int(tail)],
        offset=row['offset'],
        code=row['code'],
        other=len(blob) - row['code'] - row['main'] - 5702,
    )
    if digest(blob) != win['sha256']:
        raise ValueError('changed winner')
    if (
        prior
        and prior['sha256'] == win['sha256']
        and prior['output_sha256'] == digest(target)
        and prior['output_bytes'] == len(target)
    ):
        for k in ('replay', 'output_bytes', 'output_sha256'):
            win[k] = prior[k]
    else:
        replay(blob, win, target)
    report['winner'] = win
    t = clock()
    code = blob[win['offset'] : win['offset'] + win['code']]
    records = lift(code, s.BASE + win['offset'])
    if any(x['text'] is None for x in records):
        raise ValueError('invalid instruction')
    win.update(instructions=len(records), lift=elapsed(t))
    if rattle:
        t = clock()
        audit(
            blob,
            win,
            os.environ.get('RATTLE_LEAN', 'lean'),
            rattle,
        )
        win['dispatch'] = elapsed(t)
    report['cross_check'] = cross_check(folder, report, original)
    report['proof'] = check_report(report)
    report['cpu_seconds'] = costs(report)
    report['phase_cpu_s'] = round(sum(report['cpu_seconds'].values()), 6)
    s.write(output, blob)
    return report


def inputs(calgary, archive, folder):
    target = dict(cases(calgary))['calgary-solid']
    original = extract(archive.read_bytes(), folder)
    return target, original, (folder / 'd.c').read_text()


def run(folder, args):
    t = clock()
    target, original, src = inputs(args.calgary, args.archive, folder)
    phases = dict(prepare=elapsed(t), encoder=encoder(folder), validator=validator(folder))
    phases['teacher'] = collect(src, 'rh', folder / 'rh', None, target)
    teacher = folder / 'rh/pairs'
    rows = [streams(folder, 0, teacher, original)]
    phases['picture'] = collect(src, 'picture', folder / 'picture', teacher, target)
    trace = folder / 'picture/pairs'
    rows.append(streams(folder, 8, trace, original))
    trace.unlink()
    captures = []
    for mask in range(1, 8):
        captures.append(capture(folder, mask, teacher, target))
        rows.extend(consume(folder, mask, original))
    phases.update(captures=captures, streams=sorted(rows, key=lambda r: r['mask']))
    teacher.unlink()
    templates = [prepare(folder, *k) for k in shapes()]
    return finalize(folder, templates, original, target, phases, args.output, args.rattle)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('check')
    check.add_argument('receipt', type=Path)
    bench = commands.add_parser('bench')
    bench.add_argument('archive', type=Path)
    bench.add_argument('calgary', type=Path)
    bench.add_argument('--output', required=True, type=Path)
    bench.add_argument('--rattle', type=Path)
    args = parser.parse_args()
    if args.command == 'check':
        print(check_report(json.loads(args.receipt.read_text())))
    else:
        t = clock()
        with tempfile.TemporaryDirectory() as tmp:
            report = run(Path(tmp).resolve(), args)
        report['overall'] = elapsed(t)
        print(json.dumps(report, separators=(',', ':')))
