"""Full Calgary region search with exact prices for the bounded grammar."""

import json, subprocess, tempfile
from pathlib import Path
import recursive as rec
from historical import cases, clock, digest, elapsed, s
from predictor import replay
from pasqda.joint import once

HERE = Path(__file__).resolve().parent


def normalize(front):
    buf = bytearray(front)
    i = 0
    while i + 4 < len(buf):
        if buf[i] in (232, 233):
            target = i + 5 + int.from_bytes(buf[i + 1 : i + 5], 'little', signed=True)
            if 256 <= target < len(buf) and target < 65536:
                buf[i + 1 : i + 5] = target.to_bytes(4, 'big')
                i += 4
        i += 1
    return bytes(buf)


def settings():
    yield None
    for physical in (0, 1):
        for order in (4, 16):
            for ans in (0, 1):
                yield (physical, order, ans)


def prepare(w, archive, calgary, trace):
    t = clock()
    target = dict(cases(calgary))['calgary-solid']
    src, data = rec.unpack(archive, w)
    bits = trace.read_bytes()
    geo = (calgary / 'geo').read_bytes()
    pic = (calgary / 'pic').read_bytes()
    if digest(bits) != TRACE:
        raise ValueError('unverified 2010 trace')
    (w / 'ref.bin').write_bytes(data[183:-5702])
    tool = s.backend().tool
    tool(w, 'g++', '-O3', HERE / 'region_split.cpp', '-o', 'split')
    tool(w, './split', data=data[-5702:-5698] + geo + pic + bits)
    return target, src, data[-5702:], dict(trace=digest(bits), timing=elapsed(t))


def flags(setting):
    if setting == 'multi':
        return flags('wide') + ['-DMINARC_MULTISCALE']
    if len(setting) == 4 and setting[0] == 'compose':
        _, segment, direct, embed = setting
        return flags((1, 28, 1)) + [f'-DSEGMENT={segment}', f'-DDIRECT={direct}', f'-DEMBED={embed}']
    if setting == 'wide':
        return ['-DPICTURE', '-DMINARC_WIDE_RASTER']
    if setting == 'pic':
        return ['-DPICTURE']
    p, k, a = setting
    return [f'-DPHYSICAL={p}', f'-DORDER={k}', f'-DANS={a}']


def encode(w, setting, raw):
    t = clock()
    tool = s.backend().tool
    cmd = [
        'g++',
        '-std=gnu++17',
        '-ffp-contract=off',
        *flags(setting),
        HERE / 'region_codec.cpp',
        '-o',
        'codec',
    ]
    tool(w, *cmd, '-O3', '-DENCODE_REGION')
    stream = tool(w, './codec', data=raw)
    tool(w, *cmd, '-Oz')
    if tool(w, './codec', data=stream) != raw:
        raise ValueError('region mismatch')
    return stream, dict(size=len(stream), sha256=digest(stream), timing=elapsed(t))


def adapter(setting, pic, nmain, ngeo):
    def adapt(code):
        includes = ''
        extra = ''
        if setting:
            includes = (
                ''.join('#define ' + f[2:].replace('=', ' ') + '\n' for f in flags(setting))
                + '#include "numeric.h"\n'
            )
            extra += '''
            if(fnu==12){
                geo::run(output+dst,bbStart+5702);
            '''
            if not pic:
                # The picture predictor depends on the earlier byte and bit histories.
                extra += '''
                for(int i=-1;i<102400;i++){
                    int byte=i<0?0:output[dst+i];
                    for(int bit=7;bit>=0;bit--){ y=byte>>bit&1; pru(); }
                    if(i<0){zf=1;m.init();}
                }
                '''
            extra += '++fnu; continue;}\n'
        if pic:
            if pic == 2:
                includes += '#define MINARC_WIDE_RASTER\n'
            includes += '#include <initializer_list>\n#include "../../core/sfx/raster.h"\n'
            extra += (
                'if(fnu==13){raster::run(output+dst,513216,216,bbStart+5702+'
                + str(ngeo)
                + ');++fnu;continue;}\n'
            )
            code = once(code, 'if(fnu<13){', '{')
            code = once(code, 'else\npicm(m);', '')
        if not extra:
            return code
        code = once(
            code,
            'memcpy(bb,packet_end-5702,5702);',
            f'auto bbStart=packet+{nmain};memcpy(bb,bbStart,5702);',
        )
        return includes + once(code, 'dst=row[1];', 'dst=row[1];' + extra)

    return adapt


def pair(w, src, side, setting, picture, geo, pic):
    index = int(bool(setting)) + 2 * int(bool(picture))
    main = (w / ('ref.bin', 'no_geo.bin', 'no_pic.bin', 'neither.bin')[index]).read_bytes()
    packet = main + side + geo + pic
    blob, shape = rec.build(w, src, 0, packet, adapter(setting, picture, len(main), len(geo)))
    folder = w / '0'
    rows = []
    for norm in (False, True):
        image, r = rec.wrap(folder, blob, len(packet), 3, normalize if norm else None)
        r.update(normalized=norm, total=len(image), sha256=digest(image))
        rows.append(r)
        (w / f'out{int(norm)}').write_bytes(image)
    return dict(
        setting=setting,
        picture=picture,
        main=len(main),
        geo=len(geo),
        pic=len(pic),
        payload=len(packet),
        packet_sha256=digest(packet),
        inner=digest(blob),
        **shape,
        rows=rows,
    )


TRACE = 'eef9f88a95f69ea72d8045373481d36466e0489e31a3e9257f2a40bb45533c62'


def prior():
    return json.loads((HERE / 'recursive.json').read_text())


def prices(pairs):
    return [
        (r['total'], 2 * i + j, r['sha256'])
        for i, p in enumerate(pairs)
        for j, r in enumerate(p['rows'])
    ]


def proof_input(report):
    old = prior()
    pairs = report['pairs']

    def nat(x):
        if type(x) is not int or not 0 <= x < 2**32:
            raise ValueError('invalid natural')
        return str(x)

    if report['prepare']['trace'] != TRACE:
        raise ValueError('wrong trace')
    if len(pairs) != 27 or len(report['streams']) != 10:
        raise ValueError('missing rows')
    if pairs[0]['rows'][0]['sha256'] != old['replay']['sha256']:
        raise ValueError('changed control')
    rows = []
    for i, p in enumerate(pairs):
        setting = list(settings())[i % 9]
        if (None if p['setting'] is None else tuple(p['setting'])) != setting or p[
            'picture'
        ] != i // 9:
            raise ValueError('wrong key')
        if [r['normalized'] for r in p['rows']] != [False, True]:
            raise ValueError('filter coverage')
        geo = report['streams'][i % 9 - 1]['size'] if i % 9 else 0
        pic = report['streams'][7 + i // 9]['size'] if i >= 9 else 0
        if (p['geo'], p['pic']) != (geo, pic) or p['payload'] != p['main'] + 5702 + geo + pic:
            raise ValueError('packet cost')
        for r in p['rows']:
            if r['depth'] != 3:
                raise ValueError('wrong wrapper depth')
            parts = [len(rows), p['main'], geo, pic, r['compressed'], r['bootstrap'], r['total']]
            rows.append('⟨' + ','.join(map(nat, parts)) + '⟩')
    n, i, sha = min(prices(pairs))
    verify = report['winner']
    if (report['index'], verify['total'], verify['sha256']) != (i, n, sha):
        raise ValueError('wrong selection')
    if (
        verify['output_bytes'] != 3141622
        or verify['output_sha256'] != old['replay']['output_sha256']
    ):
        raise ValueError('wrong reconstruction')
    text = (
        rec.proof_input(old) + '\n' + (HERE / 'Regions.lean').read_text().removeprefix('import Std')
    )
    text += '\ndef regionRows : List Regions.Row := [\n' + ',\n'.join(rows) + ']\n'
    text += f"""
theorem regionCheck : Regions.check regionRows {nat(i)} {nat(n)} {nat(old['bytes'])} = true := by decide

abbrev UnionChoice := Sum Choice Regions.Program
def costOf : UnionChoice → Nat → Prop
  | .inl p => admitted p
  | .inr p => Regions.realizes regionRows p

theorem regionalMinimum :
    (∃ p, costOf p {n}) ∧ (∀ p, ∃ c, costOf p c) ∧
    (∀ p c, costOf p c → {n} ≤ c) := by
  obtain ⟨prior,⟨w,hw⟩,covered,bound⟩ := Regions.minimum regionRows _ _ _ regionCheck
  refine ⟨⟨.inr w,hw⟩,?_,?_⟩
  · rintro (p|p)
    · exact jointMinimum.2.1 p
    · exact covered p
  · rintro (p|p) c h
    · exact Nat.le_trans prior (jointMinimum.2.2 p c h)
    · exact bound p c h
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
    pairs = report['pairs']
    cpu = dict(
        split=report['prepare']['timing']['cpu_s'],
        streams=sum(g['timing']['cpu_s'] for g in report['streams']),
        readers=sum(p['build']['cpu_s'] for p in pairs),
        wrappers=sum(r['timing']['cpu_s'] for p in pairs for r in p['rows']),
        selection=report['selection']['cpu_s'],
        proof=report['proof']['cpu_s'],
        replay=report['winner']['replay']['cpu_s'],
    )
    if 'capture' in report:
        cpu['capture'] = report['capture']['cpu_s']
    return {k: round(v, 6) for k, v in cpu.items()}


def finish(report, images, target, output, verified=None):
    t = clock()
    n, index, sha = min(prices(report['pairs']))
    blob = images[index // 18].read_bytes()
    if len(blob) != n or digest(blob) != sha:
        raise ValueError('image changed')
    report.update(index=index, selection=elapsed(t))
    if verified and verified['sha256'] == sha and verified['output_sha256'] == digest(target):
        result = verified
    else:
        result = dict(total=n, sha256=sha)
        replay(blob, result, target)
    report['winner'] = result
    report['proof'] = prove(report)
    report['cpu_seconds'] = costs(report)
    report['phase_cpu_s'] = round(sum(report['cpu_seconds'].values()), 6)
    s.write(output, blob)
    return report


def search(w, args):
    report = dict(streams=[], pairs=[])
    trace = args.trace
    if not trace:
        t = clock()
        raw = w / 'capture'
        raw.mkdir()
        src, _ = rec.unpack(args.archive, raw)
        rec.capture(raw, src, dict(cases(args.calgary))['calgary-solid'])
        trace = raw / 'bits'
        report['capture'] = elapsed(t)
    target, src, side, report['prepare'] = prepare(w, args.archive, args.calgary, trace)
    geos = [b'']
    for setting in list(settings())[1:]:
        data, cost = encode(w, setting, (args.calgary / 'geo').read_bytes())
        geos.append(data)
        report['streams'].append(cost)
    images = []
    for picture, name in enumerate((None, 'pic', 'wide')):
        pic = b''
        if name:
            pic, cost = encode(w, name, (args.calgary / 'pic').read_bytes())
            report['streams'].append(cost)
        dest = w / f'best{picture}'
        images.append(dest)
        best = None
        for setting, geo in zip(settings(), geos):
            pairrow = pair(w, src, side, setting, picture, geo, pic)
            report['pairs'].append(pairrow)
            for j, r in enumerate(pairrow['rows']):
                if best is None or r['total'] < best:
                    best = r['total']
                    dest.write_bytes((w / f'out{j}').read_bytes())
    return report, images, target


def bench(w, args):
    report, images, target = search(w, args)
    return finish(report, images, target, args.output)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='action', required=True)
    check = cmds.add_parser('check')
    check.add_argument('receipt', type=Path)
    run = cmds.add_parser('bench')
    run.add_argument('archive', type=Path)
    run.add_argument('calgary', type=Path)
    run.add_argument('--trace', type=Path)
    run.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'check':
        report = json.loads(args.receipt.read_text())
        if (
            costs(report) != report['cpu_seconds']
            or round(sum(costs(report).values()), 6) != report['phase_cpu_s']
        ):
            raise ValueError('timing mismatch')
        print(prove(report))
    else:
        t = clock()
        with tempfile.TemporaryDirectory() as tmp:
            report = bench(Path(tmp).resolve(), args)
        report['overall'] = elapsed(t)
        print(json.dumps(report, separators=(',', ':')))
