"""Bounded recursive x86 Calgary experiment. Inputs are hash-pinned."""

import json
import subprocess
import tempfile
import zipfile
from pathlib import Path
from historical import cases, clock, digest, elapsed, s, ROOT
from pasqda.joint import once

HERE = Path(__file__).resolve().parent


def unpack(archive, w):
    import pyppmd, io

    raw = archive.read_bytes()
    if digest(raw) != '4f70178755fbb2cc7277e4eb590a5b4bfec5c9c924966d70df7727ab0319dab9':
        raise ValueError('expected cc580.zip')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        a = z.read('prog.pmd')
        data = z.read('c.dat')
    for name, i, j in [('b', 0, 620), ('c', 620, 1527), ('d.c', 1527, len(a))]:
        decoder = pyppmd.Ppmd8Decoder((a[i + 8] & 15) + 1, 32 << 20, 0)
        src = decoder.decode(a[i + 16 + len(name) : j], 100000)
        if not decoder.eof or decoder.unused_data:
            raise ValueError(name)
        (w / name).write_bytes(src)
    (w / 'c.dat').write_bytes(data)
    return src.decode(), data


def capture(w, src, target):
    t = clock()
    src = once(src, 'pru();', 'unsigned short rec=2*pr+y; fwrite(&rec,2,1,stdout);pru();')
    (w / 'trace.cpp').write_text('#include<algorithm>\n' + src)
    subprocess.run(
        [
            'g++',
            '-std=gnu++98',
            '-O3',
            '-fpermissive',
            '-fwrapv',
            '-fno-strict-aliasing',
            '-w',
            'trace.cpp',
            '-o',
            'trace',
        ],
        cwd=w,
        check=True,
    )
    build = elapsed(t)
    t = clock()
    with tempfile.TemporaryDirectory(dir=w) as tmp, (w / 'bits').open('wb') as f:
        subprocess.run(
            [w / 'trace', w / 'c.dat'], cwd=tmp, env={}, stdout=f, check=True, timeout=1800
        )
        output = b''.join(p.read_bytes() for p in sorted(Path(tmp).iterdir()))
        if output != target or f.tell() != 2 * 22947440:
            raise ValueError('2010 replay')
        return dict(build=build, trace=elapsed(t), decisions=f.tell() // 2, output=digest(output))


def source(src, w, mode):
    import re

    pre = (ROOT / 'pre.h').read_text()
    # File cursor and the model's byte position are separate.
    pre = re.sub(r'\bpos\b', 'cursor', pre)
    a = pre + '''
#define MEM 0x800000
int isspace(int x){return x==32 || (unsigned)(x-9)<5;}
int isdigit(int x){return (unsigned)(x-48)<10;}
int ispunct(int x){return (unsigned)(x-33)<94 && !isalpha(x) && !isdigit(x);}
int min(int a,int b){return a<b?a:b;}
int toupper(int x){return (unsigned)(x-'a')<26?x-32:x;}
#include "post.h"
''' + src[src.index('typedef unsigned short') :]
    a = once(a, 'if(!ptr)throw("Buy memory");', '')
    words = re.findall('"([^"]*)"', (w / 'b').read_text())
    if not all(x.isalpha() for x in words):
        raise ValueError('dictionary')
    a = once(
        a,
        'char*dx[]={\n#include"b"\n};',
        'char *dx[' + str(len(words)) + ']; static char words0[]="' + '\\0'.join(words) + '";',
    )
    # Packet starts at 183, skipping 182 header bytes and the SUB marker.
    # The source reads a 40-bit seed into a 32-bit register.
    a = once(a, 'for(int i=0;i<40;i++)', 'for(int i=0;i<32;i++)')
    a = once(a, 'U3 b=pr*2+1,', 'U3 b=post.forecast(pr)*2+1,')
    a = once(a, 'pru();', 'post.learn(y);pru();')
    a = once(a, 'U3 z,x,q,b,p;', 'Post<' + str(mode) + '> post{}; U3 z,x=0,q,b,p;')
    # Equivalent SSE2 pair products and rounded saturating weight update.
    a = once(
        a,
        'for(int i=0;i<n;i+=2)\ns+=(t[i]*w[i]+t[i+1]*w[i+1])>>8;',
        '''
typedef int V __attribute__((vector_size(16),may_alias));
V acc={};
for(int i=0;i<n;i+=8){
 V v=*(V*)(t+i);
 asm("pmaddwd %1,%0":"+x"(v):"m"(*(V*)(w+i)));
 acc+=v>>8;
}
s=acc[0]+acc[1]+acc[2]+acc[3];''',
    )
    i = a.index('for(int j=0;j<nx;++j)')
    j = a.index('\n}\nnx=base=', i)
    a = a[:i] + '''typedef short V __attribute__((vector_size(16),may_alias));
V err=V{}+(short)e;
for(int j=0;j<nx;j+=8){
 V lo=*(V*)&t[j],hi=lo,weight=*(V*)(p+j);
 asm("pmullw %3,%0; pmulhw %3,%1; psraw $15,%0; psubw %0,%1; paddsw %1,%2"
   :"+&x"(lo),"+&x"(hi),"+x"(weight):"x"(err));
 *(V*)(p+j)=weight;
}''' + a[j:]
    sizes = {}
    order = []
    for line in (w / 'c.dat').read_bytes()[:182].splitlines():
        size, name = line.split()
        order.append(name)
        sizes[name] = int(size)
    offsets = {}
    n = 0
    for name in sorted(order):
        offsets[name] = n
        n += sizes[name]
    if len(order) != 14 or n != 3141622:
        raise ValueError('manifest')
    table = ','.join('{%d,%d}' % (sizes[k], offsets[k]) for k in order)
    run = (ROOT / 'joint.h').read_text()
    return (
        a[: a.index('int main(')]
        + 'static const int table[][2]={'
        + table
        + '};\n'
        + run[: run.index('  char *q=')]
        + '''
    char *q=words0;
    for(auto &d:dx){d=q;while(*q++);}
    memcpy(bb,packet_end-5702,5702);
    Der e;
    for(auto &row:table){
      dst=row[1];
      U3 of=row[0],z,i,c,w=0,v=0;
'''
        + a[a.index('U8 t[256];\nlc=et=ff=0;') : a.index('t=p+2;')].rstrip()[:-1]
        + run[run.index('    if (dst !=') :]
    )


def build(w, src, mode, packet, adapter=None, *, flags=()):
    import grammar

    t = clock()
    folder = w / str(mode)
    folder.mkdir(exist_ok=True)
    code = source(src, w, mode)
    (folder / 'decoder.cpp').write_text(adapter(code) if adapter else code)
    (folder / 'packet.S').write_text(
        '.section .stream,"a"\n.global packet,packet_end\npacket:\n.incbin "payload"\npacket_end:\n.section .note.GNU-stack,"",@progbits\n'
    )
    s.backend().tool(
        folder,
        'g++',
        '-I',
        str(w),
        '-I',
        str(HERE),
        '-std=gnu++17',
        '-Oz',
        '-fno-inline-functions-called-once',
        *flags,
        '-fpermissive',
        '-fno-strict-aliasing',
        '-fno-threadsafe-statics',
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
    blob, shape = grammar.emit(folder, True, packet)
    if not blob.endswith(packet):
        raise ValueError('packet position')
    return blob, dict(mode=mode, **shape, build=elapsed(t))


def wrap(w, blob, n, depth, normalize=None, *, mixed=False, extra=0, custom_masks=False, encode_extra=None):
    t = clock()
    tool = s.backend().tool
    front = blob[:-n]
    defs = ['-DLENGTH=' + str(len(front)), '-DDEPTH=' + str(depth)]
    if custom_masks:
        defs.extend(['-DDISCOVERY_MASK', '-I', str(w)])
    if mixed:
        defs.extend(['-DMIX_PREFIX', '-ffp-contract=off'])
    if extra:
        if not 0 < extra < len(front) - 4:
            raise ValueError('invalid prefix extension')
        defs.append(f'-DFILTER_SIZE={len(front)-extra}')
    tool(w, 'gcc', '-O3', '-DHOST', *defs, HERE / 'prefix.c', '-o', 'compress')
    if normalize:
        front = normalize(front[:-extra]) + front[-extra:] if extra else normalize(front)
        defs.append('-DNORMALIZE')
    if encode_extra is not None:
        if not extra or len(encode_extra) != extra:
            raise ValueError("wrong header length")
        front = front[:-extra] + encode_extra
    packed = tool(w, './compress', data=front)
    (w / 'payload').write_bytes(packed + blob[-n:])
    tool(w, 'gcc', '-c', 'packet.S', '-o', 'packet.o')
    (w / 'pack.ld').write_text(
        (ROOT / 'image.ld').read_text().replace('*(.rodata*)', '*(.rodata*) *(.stream)')
    )

    def link(flags):
        tool(
            w,
            'gcc',
            '-Oz',
            '-fno-pie',
            '-nostdlib',
            '-ffreestanding',
            '-fno-stack-protector',
            '-fno-asynchronous-unwind-tables',
            *flags,
            *defs,
            '-DPACKED=' + str(len(packed)),
            '-c',
            HERE / 'prefix.c',
            '-o',
            'stub.o',
        )
        tool(w, 'ld', '--build-id=none', '-T', 'pack.ld', 'stub.o', 'packet.o', '-o', 'wrapped')
        s.backend().strip_sections(w / 'wrapped')
        return (w / 'wrapped').read_bytes()

    link(['-DCHECK'])
    if tool(w, './wrapped') != blob:
        raise ValueError('prefix reconstruction')
    result = link([])
    if not result.endswith(packed + blob[-n:]):
        raise ValueError('unexpected bootstrap layout')
    return result, dict(
        depth=depth,
        compressed=len(packed),
        bootstrap=len(result) - n - len(packed),
        timing=elapsed(t),
    )


DEPTHS = range(2, 6)


def paths():
    yield ()
    for a in DEPTHS:
        yield (a,)
    for a in DEPTHS:
        for b in DEPTHS:
            yield (a, b)


def family(w, mode, blob, packet, base):
    folder = w / str(mode)
    if not blob.endswith(packet):
        raise ValueError('inner payload')
    rows = []
    images = {(): blob}
    best = blob
    n = len(packet)
    for path in paths():
        index = 21 * mode + len(rows)
        if path:
            parent = images[path[:-1]]
            image, price = wrap(folder, parent, n, path[-1])
            if len(path) == 1:
                images[path] = image
        else:
            image = blob
            price = dict(depth=0, compressed=len(image) - n, bootstrap=0)
        if not image.endswith(packet) or len(image) != n + price['compressed'] + price['bootstrap']:
            raise ValueError('cost')
        rows.append(
            dict(index=index, path=list(path), total=len(image), sha256=digest(image), **price)
        )
        if len(image) < len(best):
            best = image
    base.update(payload=n, packet_sha256=digest(packet), rows=rows)
    (folder / 'chosen').write_bytes(best)
    return base


def control(w, archive):
    import grammar
    from joint import extract

    t = clock()
    folder = w / '8'
    folder.mkdir()
    packet = extract(archive.read_bytes(), folder)
    grammar.prepare(folder, 0, 'rh', True)
    obj = folder / 'obj-0-rh-1'
    blob, shape = grammar.emit(obj, True, packet)
    (folder / 'packet.S').write_bytes((obj / 'packet.S').read_bytes())
    prior = json.loads((HERE / 'grammar.json').read_text())['winner']
    if digest(blob) != prior['sha256']:
        raise ValueError('2006 control changed')
    return family(w, 8, blob, packet, dict(mode=8, **shape, build=elapsed(t)))


def compiler(w):
    t = clock()
    s.backend().tool(w, 'g++', '-O3', '-std=c++17', HERE / 'recode_recursive.cpp', '-o', 'rec')
    return elapsed(t)


def stream(w, mode, data, count):
    import shutil

    folder = w / str(mode)
    folder.mkdir(exist_ok=True)
    cmd = [w / 'rec', str(mode)]
    trace = w / 'bits'
    if trace.stat().st_size != 2 * count:
        raise ValueError('trace length')
    t = clock()
    with trace.open('rb') as f:
        subprocess.run(cmd + ['0', str(count)], cwd=folder, stdin=f, check=True)
    main = (folder / 'main.bin').read_bytes()
    # The original entry uses its own termination. Preserve its exact bytes
    # after checking the emitted prefix. Validate every decision below.
    if mode == 0:
        reference = data[183:-5702]
        if abs(len(reference) - len(main)) > 1 or main[:-2] != reference[: len(main) - 2]:
            raise ValueError('different teacher')
        main = reference
        (folder / 'main.bin').write_bytes(main)
    enc = elapsed(t)
    t = clock()
    with trace.open('rb') as f, subprocess.Popen(
        cmd + ['1', str(count)], cwd=folder, stdin=subprocess.PIPE
    ) as proc:
        proc.stdin.write(data[-5702:-5698])
        shutil.copyfileobj(f, proc.stdin)
        proc.stdin.close()
        if proc.wait():
            raise ValueError('interval check')
    return main + data[-5702:], dict(encode=enc, validate=elapsed(t))


def trial(w, mode, src, data, count, base=None):
    packet, cost = stream(w, mode, data, count)
    if mode == 0 and base is not None:
        if digest(packet) != base['packet_sha256']:
            raise ValueError('reference packet mismatch')
        return dict(**base, **cost)
    blob, row = build(w, src, mode, packet)
    return family(w, mode, blob, packet, dict(**row, **cost))


def winner(groups):
    return min((r['total'], r['index']) for g in groups for r in g['rows'])


def proof_input(report):
    import grammar

    def nat(x):
        if type(x) is not int or not 0 <= x < 2**32:
            raise ValueError('invalid natural')
        return str(x)

    groups = report['groups']
    if report['capture']['decisions'] != 22947440:
        raise ValueError('decision count')
    prior = json.loads((HERE / 'grammar.json').read_text())
    if [g['mode'] for g in groups] != list(range(9)):
        raise ValueError('missing family')
    if groups[8]['rows'][0]['sha256'] != prior['winner']['sha256']:
        raise ValueError('control')
    rows = []
    for g in groups:
        if [r['path'] for r in g['rows']] != [list(p) for p in paths()]:
            raise ValueError('stack coverage')
        if g['mode'] < 8 and not all(k in g for k in ('encode', 'validate')):
            raise ValueError('unverified stream')
        main = g['payload'] - 5702
        for r in g['rows']:
            if r['index'] != len(rows) or r['depth'] != (r['path'] or [0])[-1]:
                raise ValueError('wrong key')
            if bool(r['bootstrap']) != bool(r['path']):
                raise ValueError('missing loader')
            if not r['path'] and r['compressed'] != grammar.align(g['prefix']) + g['fixed']:
                raise ValueError('inner layout')
            fields = [r['index'], main, r['compressed'], r['bootstrap'], r['total']]
            rows.append('⟨' + ','.join(map(nat, fields)) + '⟩')
    n, i = winner(groups)
    if (n, i) != (report['bytes'], report['index']):
        raise ValueError('wrong winner')
    w = report['replay']
    if (
        w['sha256'] != groups[i // 21]['rows'][i % 21]['sha256']
        or w['size'] != n
        or w['output_sha256'] != prior['winner']['output_sha256']
        or w['output_bytes'] != 3141622
        or report['capture']['output'] != w['output_sha256']
    ):
        raise ValueError('replay mismatch')
    model = (HERE / 'Recursive.lean').read_text().removeprefix('import Std')
    text = grammar.proof_input(prior) + '\n' + model
    text += '\ndef expanded : List Recursive.Row := [\n' + ',\n'.join(rows) + ']\n'
    text += f"""
theorem checkedExpanded : Recursive.certify expanded {nat(i)} {nat(n)} {nat(prior['bytes'])} = true := by decide

abbrev Choice := Sum Grammar.Program Recursive.Program
def admitted : Choice → Nat → Prop
  | .inl p => Grammar.realizes ledger p
  | .inr p => Recursive.realizes expanded p

theorem jointMinimum :
    (∃ p, admitted p {n}) ∧
    (∀ p, ∃ cost, admitted p cost) ∧
    (∀ p cost, admitted p cost → {n} ≤ cost) := by
  obtain ⟨hprev,⟨w,hw⟩,cover,bound⟩ := Recursive.minimum expanded _ _ _ checkedExpanded
  refine ⟨⟨.inr w,hw⟩,?_,?_⟩
  · rintro (p|p)
    · exact (Grammar.optimal ledger _ _ _ checkedLedger).2.1 p
    · exact cover p
  · rintro (p|p) cost h
    · exact Nat.le_trans hprev (minimum p cost h)
    · exact (bound p cost h).1
"""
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


def costs(report):
    def total(rows, k):
        return sum(r[k]['cpu_s'] for r in rows if k in r)

    cap = report['capture']
    groups = report['groups']
    rows = [r for g in groups for r in g['rows']]
    result = dict(
        prepare=cap['prepare']['cpu_s'],
        capture_build=cap['build']['cpu_s'],
        capture=cap['trace']['cpu_s'],
        recoder_build=report['compiler']['cpu_s'],
        encode=total(groups, 'encode'),
        validate=total(groups, 'validate'),
        readers=total(groups, 'build'),
        wrappers=total(rows, 'timing'),
        select=report['selection']['cpu_s'],
        proof=report['proof']['cpu_s'],
        replay=report['replay']['replay']['cpu_s'],
    )
    return {k: round(v, 6) for k, v in result.items()}


def finish(w, groups, target, cap, compiled, output, verified=None):
    from predictor import replay

    t = clock()
    n, index = winner(groups)
    b = (w / str(index // 21) / 'chosen').read_bytes()
    image = dict(size=len(b), sha256=digest(b))
    if image['size'] != n or image['sha256'] != groups[index // 21]['rows'][index % 21]['sha256']:
        raise ValueError('changed image')
    report = dict(
        capture=cap, compiler=compiled, groups=groups, bytes=n, index=index, selection=elapsed(t)
    )
    if (
        verified
        and verified['sha256'] == image['sha256']
        and verified['output_sha256'] == digest(target)
    ):
        image = verified
    else:
        replay(b, image, target)
    report['replay'] = image
    report['proof'] = prove(report)
    report['cpu_seconds'] = costs(report)
    report['phase_cpu_s'] = round(sum(report['cpu_seconds'].values()), 6)
    s.write(output, b)
    return report


def bench(w, args):
    t = clock()
    target = dict(cases(args.calgary))['calgary-solid']
    src, data = unpack(args.cc580, w)
    prep = elapsed(t)
    cap = capture(w, src, target)
    cap['prepare'] = prep
    compiled = compiler(w)
    groups = [trial(w, i, src, data, cap['decisions']) for i in range(8)]
    groups.append(control(w, args.cc589))
    return finish(w, groups, target, cap, compiled, args.output)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('check')
    check.add_argument('receipt', type=Path)
    run = commands.add_parser('bench')
    for name in ('cc580', 'cc589', 'calgary'):
        run.add_argument(name, type=Path)
    run.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.command == 'check':
        receipt = json.loads(args.receipt.read_text())
        if (
            costs(receipt) != receipt['cpu_seconds']
            or round(sum(costs(receipt).values()), 6) != receipt['phase_cpu_s']
        ):
            raise ValueError('phase sum')
        print(prove(receipt))
    else:
        t = clock()
        with tempfile.TemporaryDirectory() as tmp:
            report = bench(Path(tmp).resolve(), args)
        report['overall'] = elapsed(t)
        print(json.dumps(report, separators=(',', ':')))
