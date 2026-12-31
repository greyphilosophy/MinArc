"""Repack the fixed, pinned MinArc Calgary ELF with a smaller SSE2 loader."""
import json
import subprocess
from pathlib import Path
import frontier as f
from frontier import r, d, HERE


def choose(old, prices):
    options = [old, *prices]
    return options.index(min(options))


def encode(masks):
    data = bytearray()
    for mask in masks:
        raw = mask.to_bytes(8, 'big').lstrip(b'\0')
        if 66 in raw:
            raise ValueError('ambiguous delimiter')
        data.extend(raw + b'B')
    return bytes(data)


def expand(data):
    return [int.from_bytes(x, 'big') for x in data.split(b'B')[:-1]]


def build(w, inner, packed, tail, normalize=True, masks=None, check_only=False):
    w.mkdir(parents=True, exist_ok=True)
    masks = d.seed_masks() if masks is None else masks
    digits = encode(masks)
    if len(masks) != 32 or expand(digits) != masks:
        raise ValueError('mask roundtrip')
    (w/'digits').write_bytes(digits)
    (w/'payload').write_bytes(packed + inner[-tail:])
    size = len(inner) - tail
    tool = r.s.backend().tool
    (w/"loader.ld").write_text((HERE/"pasqda/image.ld").read_text().replace(". = ALIGN(8);", ""))
    def link(check):
        flags = [f'-DLENGTH={size}', f'-DPACKED={len(packed)}']
        if check:
            flags.append('-DCHECK')
        if normalize:
            flags.append(f'-DFILTER_SIZE={size-4800}')
        tool(w, 'gcc', '-nostdlib', '-static', '-no-pie', '-Wl,--build-id=none',
             '-Wl,-T,'+str(w/'loader.ld'), *flags, HERE/'compact.S', '-o', 'packed')
        r.s.backend().strip_sections(w/'packed')
    link(True)
    out = subprocess.check_output(['./packed'],cwd=w,timeout=120)
    if out != inner:
        raise ValueError('inner mismatch',next(i for i,(a,b) in enumerate(zip(out,inner)) if a!=b))
    if check_only:
        return out
    link(False)
    blob = (w/'packed').read_bytes()
    if not blob.endswith(packed + inner[-tail:]):
        raise ValueError('payload layout')
    return blob


def host(w, size):
    # Supply the same mask values via native uint64_t words. Training
    # always starts from zero-initialised state in a fresh process.
    (w/'masks.inc').write_text('''static Z masks[32];
#define PREFIX_RATE 1e-10f
#define PREFIX_ALPHA 0.05f
#define PREFIX_PRIOR 0.014f
#define PREFIX_WIDTH 32
''')
    (w/'screen.c').write_text('''#define main original_main
#include "prefix.c"
#undef main
int main(void){
    if(fread(masks,8,32,stdin)!=32)return 2;
    return original_main();
}
''')
    r.s.backend().tool(w, 'gcc', '-O3', '-DHOST', '-DMIX_PREFIX', '-DDISCOVERY_MASK',
                       '-I', str(w), '-I', str(HERE), '-ffp-contract=off',
                       f'-DLENGTH={size}', 'screen.c', '-o', 'screen')


def compress(w, front, masks):
    import struct
    return r.s.backend().tool(w, './screen', data=struct.pack('<32Q', *masks)+front)


def screen(w, inner):
    t = r.clock()
    w.mkdir(parents=True, exist_ok=True)
    front = r.normalize(inner[:24744])+inner[24744:29544]
    host(w, len(front))
    masks = d.seed_masks()
    rows = []
    def price(key):
        packed = compress(w, front, key)
        row = dict(masks=key, digits=len(encode(key)), packed=len(packed),
                   sha256=r.digest(packed))
        rows.append(row)
        return row['digits']+row['packed']
    score = price(masks)
    if rows[0]['packed'] != 12968:
        raise ValueError('host drift')
    for alternate in [0, 0xffff, 0xffffff]:
        for k in range(31, 0, -1):
            if masks[k]==alternate:
                continue
            trial = masks.copy()
            trial[k]=alternate
            cost=price(trial)
            if cost < score:
                print(len(rows), k, alternate, score-cost, flush=True)
                masks,score=trial,cost
    return dict(rows=rows, timing=r.elapsed(t))


OLD = 'a4190bb874ee30d3dea15e45913ae72f226a5773058a73b960b9c0aeaa3b4e28'
TAIL = 558950
LOADER = 1117  # ELF headers, code and constants, excluding mask digits


def recover(w, reference):
    t = r.clock()
    data = reference.read_bytes()
    if r.digest(data) != OLD or len(data) != 573498:
        raise ValueError('wrong depth-three reference')
    w.mkdir(parents=True, exist_ok=True)
    (w/'digits').write_bytes(encode(d.seed_masks()))
    (w/'payload').write_bytes(data[1580:])
    (w/'loader.ld').write_text((HERE/'pasqda/image.ld').read_text().replace('. = ALIGN(8);', ''))
    tool = r.s.backend().tool
    tool(w, 'gcc', '-nostdlib', '-static', '-no-pie', '-Wl,--build-id=none',
         '-Wl,-T,'+str(w/'loader.ld'), '-DCHECK', '-DLENGTH=29544', '-DPACKED=12968',
         '-DFILTER_SIZE=24744', HERE/'compact.S', '-o', 'recover')
    inner = tool(w, './recover')
    if r.digest(inner) != f.selected(f.receipt(10))['inner']:
        raise ValueError('wrong inner program')
    return inner, r.elapsed(t)


def total(row):
    return row['digits']+row['packed']+LOADER+TAIL


def make(w, inner, report):
    t = r.clock()
    rows = report['rows']
    selected = choose(573498, list(map(total, rows)))
    if selected == 0:
        return None
    row = rows[selected-1]
    masks = row['masks']
    packed = compress(w/'screen', r.normalize(inner[:24744])+inner[24744:29544], masks)
    if r.digest(packed) != row['sha256']:
        raise ValueError('unstable recoding')
    image = build(w/'winner', inner, packed, TAIL, masks=masks)
    if len(image) != total(row):
        raise ValueError('unexpected loader layout')
    report.update(selected=selected, total=len(image), image=r.digest(image), build=r.elapsed(t))
    return image


def replay(w, image, corpus, report):
    t = r.clock()
    target = dict(r.cases(corpus))['calgary-solid']
    exe = w/'candidate.run'
    r.s.write(exe, image)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        out = subprocess.check_output([exe], cwd=tmp, env={}, timeout=7200)
    if out != target:
        raise ValueError('Calgary mismatch')
    report.update(output=r.digest(out), size=len(out), replay=r.elapsed(t))


def verify_path(report):
    rows = iter(report['rows'])

    def take(key):
        row = next(rows, None)
        if (not row or row['masks'] != key or row['digits'] != len(encode(key))
                or type(row['packed']) is not int or row['packed'] < 4):
            raise ValueError('invalid screen path or price')
        return total(row)

    masks = d.seed_masks()
    score = take(masks)
    if score != 573174:
        raise ValueError('control price')
    for alt in (0, 65535, 16777215):
        for i in range(31, 0, -1):
            if masks[i] == alt:
                continue
            trial = masks.copy()
            trial[i] = alt
            q = take(trial)
            if q < score:
                masks, score = trial, q
    if next(rows, None) is not None:
        raise ValueError('extra row')
    prices = list(map(total, report['rows']))
    if (report['selected'] != choose(573498, prices) or
            report['total'] != min(573498, score)):
        raise ValueError('winner mismatch')


def prove(report):
    start = r.clock()
    verify_path(report)
    old = f.receipt(10)['winner']
    if report['size'] != old['output_bytes'] or report['output'] != old['output_sha256']:
        raise ValueError('replay receipt')
    return prove_menu(report, start)


def prove_menu(report, start):
    terms = ','.join(f"cost {row['digits']} {row['packed']}" for row in report['rows'])
    n = report['total']
    text = (HERE/'Boot.lean').read_text()+f"""
open Boot
set_option maxRecDepth 4096
set_option maxHeartbeats 800000
def measured := [{terms}]
theorem winner : best 573498 measured = {n} := by decide
example : {n} ∈ 573498 :: measured := by rw [← winner]; exact attained _ _
example (x : Nat) (h : x ∈ measured) : {n} ≤ x := by
  rw [← winner]
  exact smallest _ _ _ h
example : {n} ≤ 573498 := by rw [← winner]; exact retained _ _
"""
    subprocess.run(['lean', '-DwarningAsError=true', '--stdin'], input=text,
                   text=True, check=True)
    return r.elapsed(start)


def finalize(w, report):
    report['proof'] = prove(report)
    report['cpu_s'] = round(sum(report[key]['cpu_s']
                               for key in ('prepare','timing','build','replay','proof')), 6)
    (w/'boot.json').write_text(json.dumps(report, separators=(',', ':'))+'\n')
    print(report['total'], report['cpu_s'])


def benchmark(w, reference, corpus, cache=None, pin=None):
    w.mkdir()
    inner, prep = recover(w/'ref', reference)
    report = screen(w/'screen', inner)
    report['prepare'] = prep
    image = make(w, inner, report)
    if image is None:
        # The pinned control always improves the old price on this toolchain.
        # On a tie or loss preserve the original, without running supplied code.
        r.s.write(w/'candidate.run', reference.read_bytes())
        print('retained previous image')
        return
    if cache is not None:
        import carry
        start = r.clock()
        target = dict(r.cases(corpus))['calgary-solid']
        row = report['rows'][report['selected']-1]
        evidence = carry.native(cache, image, inner, row, pin)
        cert = evidence['certificate']
        if (cert['binding']['target'] == r.digest(target) and
                carry.choose(573498, [(len(image), cert['action'])]) == 1):
            verify_path(report)
            report['proof'] = prove_menu(report, r.clock())
            report['carried'] = evidence
            report['verification'] = r.elapsed(start)
            report['cpu_s'] = round(sum(report[k]['cpu_s'] for k in
                ('prepare', 'timing', 'build', 'verification')), 6)
            r.s.write(w/'candidate.run', image)
            (w/'carried.json').write_text(json.dumps(report, separators=(',', ':'))+'\n')
            print('carried round 10 evidence, no new replay', report['total'], report['cpu_s'])
            return
    replay(w, image, corpus, report)
    finalize(w, report)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', nargs=3, type=Path, metavar=('NEW_DIR','REFERENCE','CALGARY'))
    parser.add_argument('--carry', type=Path, help='use the receipt cache for an unchanged inner ELF')
    parser.add_argument('--pin', help='trusted digest of a previous transformation receipt')
    args = parser.parse_args()
    if (args.pin and not args.carry) or (args.carry and not args.run):
        parser.error('--pin requires --carry and --carry requires --run')
    if args.run:
        benchmark(*(p.resolve() for p in args.run), cache=args.carry, pin=args.pin)
    else:
        print(prove(json.loads((HERE/'boot.json').read_text())))
