"""Standalone x86-64 candidates for the pinned Calgary trace."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

from ..champions import bank, universe
from ..sharing import run as r
from ..suffix.screen import signals

HERE = Path(__file__).resolve().parent
CONTROL = 'd51ceefb3b4ea1df645868a3973680e8ab2d62db7570dddde4b2aabaa9fb75fb'
MODES = ('independent', 'warm_cold')


def split(trace, root):
    import numpy as np
    from .ranks import ranks
    from .bench import REFERENCE
    tape = np.memmap(trace, dtype='<u2', mode='r').reshape(-1, 8, 16)
    data = np.packbits((tape[:, :, 0] & 1).astype('u1'), axis=1).ravel().tobytes()
    text = int((tape[:, 0, 6] >> 8 < 10).sum())
    r.check(bool((tape[:text, 0, 6] >> 8 < 10).all()))
    seen, words, events = set(), [], bytearray()
    start = 0
    for match in re.finditer(rb'[a-zA-Z\x80-\xff]+', data[:text]):
        word = match[0]
        if match.end() == text or len(word) > 24:
            continue
        events.extend(data[start:match.start()].replace(b'\xff', b'\xff\0'))
        start = match.end()
        words.append(word)
        if word in seen:
            events.extend(b'\xff\xff')
        else:
            events.extend((255, len(word)))
            events.extend(word)
            seen.add(word)
    events.extend(data[start:].replace(b'\xff', b'\xff\0'))
    raw = np.fromiter(ranks(words), dtype='<u2').tobytes()
    r.check(hashlib.sha256(raw).hexdigest() == REFERENCE)
    (root/'ranks').write_bytes(raw)
    return events


def prepare(root, seed, corpus, trace):
    signals(trace)
    files = {line.split()[1]: (corpus/line.split()[1]).read_bytes()
             for line in (r.X.parent/'calgary.sha256').read_text().splitlines()}
    universe.verify_output(files)
    blob = seed.read_bytes()
    r.check(hashlib.sha256(blob).hexdigest() == bank.ANCHOR)
    packet = r.handoff(blob)[-(42581+496323+22826):]
    for src, exe in [('tier.cpp','encode'), ('residual.cpp','residual')]:
        subprocess.run(['g++','-std=c++17','-O3',HERE/src,'-o',root/exe],check=True)
    events = split(trace, root)
    residual = subprocess.check_output([root/'residual'],input=events)
    (root/'residual.bin').write_bytes(residual)
    r.reader_inputs(root)
    geo = bank.stream(root, (0,0,0), files["geo"])
    r.check(geo == packet[:42581])
    (root/"geo").write_bytes(geo)
    (root/'side').write_bytes(packet[-22826:])


def build(root, mode):
    w = root/mode
    w.mkdir()
    r.reader_inputs(w)
    policy = {'independent':0, 'warm_cold':3}[mode]
    subprocess.run([root/'encode',root/'ranks',w/'rank',str(policy)],check=True)
    ranks = (w/'rank').read_bytes()
    residual = (root/'residual.bin').read_bytes()
    main = ranks + residual
    payload = (root/'geo').read_bytes() + main + (root/'side').read_bytes()
    src = r.decoder(w,len(main),False)
    begin = src.index('#include "adaptive_expert.h"')
    end = src.index('void rd(',begin)
    src = src[:begin] + (HERE/'full.h').read_text() + src[end:]
    src = src.replace('if(!tf)zf=1,m.init();','')
    inner = r.image(w,src,payload,extra_flags=('-ffunction-sections','-fdata-sections'),gc=True)
    r.check(inner.endswith(payload))
    best = min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda d:d['total'])
    masks = r.parse_masks(bytes.fromhex(best['digits']))
    elf, packed, count = r.outer(w,inner,payload[4800:],masks)
    elf = r.compact(elf,masks,count)
    r.check(r.handoff(elf)==inner)
    (w/'winner.run').write_bytes(elf)
    row = dict(name=mode,rank=len(ranks),residual=len(residual),geo_tail=42581-4800,
               side=22826,packed=packed,loader_net=len(elf)-packed-len(payload[4800:]),
               total=len(elf),sha=hashlib.sha256(elf).hexdigest())
    return row


def recover(exe, target, expected):
    import os
    import tempfile
    import time
    data = exe.read_bytes()
    r.check(hashlib.sha256(data).hexdigest() == expected)
    with tempfile.TemporaryDirectory() as td:
        path = Path(td)/'winner'
        path.write_bytes(data)
        path.chmod(0o700)
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            start = time.monotonic()
            proc = subprocess.Popen([path], cwd=td, env={}, stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=err)
            _, status, usage = os.wait4(proc.pid, 0)
            proc.returncode = os.waitstatus_to_exitcode(status)
            wall = time.monotonic()-start
            if proc.returncode or err.tell():
                raise ValueError(f'recovery exit={proc.returncode} stdout={out.tell()} '
                                 f'stderr={err.tell()} peak_KiB={usage.ru_maxrss} wall={wall:.3f}')
            out.seek(0)
            raw = out.read()
            r.check(raw == target)
    return dict(exact=True, output=hashlib.sha256(raw).hexdigest(), size=len(raw),
                wall=wall, user=usage.ru_utime, system=usage.ru_stime, peak_KiB=usage.ru_maxrss)


def select(rows):
    r.check([x['name'] for x in rows] == ['incumbent', *MODES])
    return min(rows, key=lambda row: row['total'])


def run(work, seed, corpus, trace, incumbent):
    import resource
    work, seed, corpus, trace, incumbent = [p.resolve() for p in
                                          (work, seed, corpus, trace, incumbent)]
    work.mkdir(mode=0o700)
    start = r.clock()
    prepare(work, seed, corpus, trace)
    target = b''.join((corpus/line.split()[1]).read_bytes() for line in
                      (r.X.parent/'calgary.sha256').read_text().splitlines())
    r.check(hashlib.sha256(incumbent.read_bytes()).hexdigest() == CONTROL)
    report = dict(files=14, setup=r.elapsed(start), rows=[])
    paths = [incumbent]
    rows = report['rows']
    rows.append(dict(name='incumbent', total=incumbent.stat().st_size, sha=CONTROL))
    for mode in MODES:
        start = r.clock()
        row = build(work, mode)
        row['build'] = r.elapsed(start)
        rows.append(row)
        paths.append(work/mode/'winner.run')
    report['parent_KiB'] = resource.getrusage(0).ru_maxrss
    report['build_child_KiB'] = resource.getrusage(-1).ru_maxrss
    for row, path in reversed(list(zip(rows, paths))):
        row['native'] = recover(path, target, row['sha'])
        (work/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    winner = select(rows)
    report['winner'] = winner['name']
    path = work/'best.run'
    path.write_bytes(paths[rows.index(winner)].read_bytes())
    path.chmod(0o700)
    r.check(hashlib.sha256(path.read_bytes()).hexdigest() == winner['sha'])
    (work/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def audit_prices(report=None):
    """Lightweight receipt checks. No rebuilding or executing private data."""
    if report is None:
        report = json.loads((HERE/'calgary.json').read_text())
    rows = report['rows']
    best = select(rows)
    r.check(best['name'] == report['winner'] == 'incumbent')
    r.check(best['total'] == 569173 and best['sha'] == CONTROL)
    r.check(report['files'] == 14)
    lean = (HERE/'FullTiers.lean').read_text()
    r.check('| .incumbent => 569173' in lean)
    r.check('residual + (42581-4800) + 4573 + 18253 + packed + 1076' in lean)
    ranks = (HERE/'prices.csv').read_text().splitlines()
    for row in rows:
        native = row['native']
        r.check(native['exact'] is True and native['size'] == 3141622)
        r.check(native['output'] == '3a1586fb28c0d9b767e561b604092ce73336cd3eedc5df0f29c9db1a63f0f124')
        r.check(all(native[k] >= 0 for k in ('user','system','wall','peak_KiB')))
    for row, policy, label in zip(rows[1:], (0,3), ('independent','warmCold'), strict=True):
        r.check(row['rank'] == int(ranks[policy+1].split(',')[4]))
        r.check((row['geo_tail'],row['side'],row['loader_net']) == (37781,22826,1076))
        keys = ('rank','residual','packed')
        values = ' '.join(str(row[k]) for k in keys)
        r.check(f'| .{label} => total {values}\n' in lean)
        r.check(row['total'] == sum(row[k] for k in (*keys,'geo_tail','side','loader_net')))
        r.check(row['total'] > best['total'])
        r.check(len(bytes.fromhex(row['sha'])) == 32)
    return dict(winner=best['name'], total=best['total'],
                offers=[row['total'] for row in rows[1:]], exact=True)
