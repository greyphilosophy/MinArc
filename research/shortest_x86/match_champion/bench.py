"""Build standalone readers using the pinned single-bank champion cache."""
import json
import shutil
import subprocess
from pathlib import Path
from struct import unpack_from
from .model import HERE, PLANS, render, header, once, hidden
from ..classes.transform_classes import safe
from ..tempering.build import r, compile_inner
from ..champions.native import verify_pinned

PIN = 'e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379'
BASE = '8a0197cedbb2e383a780fb9ac00951c540b1c8b54795ff2325d996e25b472264'
HIDDEN = (3, 0, 19, 2)


def price(w, packet, src):
    inner, payload = compile_inner(w, packet, True, src, 493002)
    masks = min(json.loads((r.X/'shared.json').read_text())['rows'], key=lambda x:x['total'])
    words = r.parse_masks(bytes.fromhex(masks['digits']))
    for i,j in ((1,4),(20,21)):
        words[i],words[j] = words[j],words[i]
    elf, packed, count = r.outer(w, inner, payload[4800:], words, speed_pm=107)
    if safe(unpack_from('<I',elf,0x349)[0]+5, unpack_from('<I',elf,0x31c)[0]):
        elf = r.compact(elf,words,count)
    else:
        packed += 18
    main = (w/'main').stat().st_size
    r.check(len(elf)==61369+packed+main and r.handoff(elf)==inner)
    return elf, dict(main=main, packed=packed, total=len(elf),
                     sha=r.sha256(elf).hexdigest())


def measure(w, cache, index, recurrent=None):
    start = r.clock()
    w.mkdir(exist_ok=True)
    src,trie = render('single_keep')
    r.check((cache/'adaptive_expert.h').read_text()==src)
    for f in ('reader','composition.h','fork.h','image.ld','learned.inc','side'):
        shutil.copyfile(cache/f,w/f)
    (w/'backoff.h').write_text(trie)
    forecast = cache/'forecast'
    plan = None
    if index in (16, 17):
        plan = recurrent
        src, trie = hidden(plan)
        r.check((w/'adaptive_expert.h').read_text() == src)
        forecast = w/'forecast'
    elif index >= 0:
        plan = PLANS[index]
        cfg = header(plan)+(HERE/'head.h').read_text()
        (w/'config.h').write_text(cfg)
        original = (w/'reader').read_text()
        reader = once(original,'class Der{',cfg+'\nclass Der{')
        reader = once(reader,'post.forecast(pr)*2','correctionHead.predict(post.forecast(pr))*2')
        reader = once(reader,'post.learn(y);pru();','correctionHead.learn(y);post.learn(y);pru();')
        (w/'reader').write_text(reader)
        subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,HERE/'replay.cpp','-o',w/'replay'],check=True)
        forecast = w/'forecast'
        with (cache/'forecast').open('rb') as f, forecast.open('wb') as out:
            subprocess.run([w/'replay'],stdin=f,stdout=out,check=True)
    r.check(forecast.stat().st_size == r.N * 4)
    with forecast.open('rb') as f:
        groups = json.loads(subprocess.check_output([w.parent/'trace','0','8'],cwd=w,stdin=f))
    image = (cache/'image').read_bytes()
    at = image.index((cache/'main').read_bytes())
    packet = image[at-42267:at+493002+22826]
    r.check(len(packet)==42267+493002+22826)
    elf,row = price(w,packet,src)
    if index == -1:
        r.check(row['sha']==BASE)
    (w/'winner.run').write_bytes(elf)
    row.update(index=index,plan=plan,groups=groups,cost=r.elapsed(start))
    (w/'result.json').write_text(json.dumps(row,indent=2)+'\n')
    print(index,row['total'],row['packed'],flush=True)
    if index in range(16):
        forecast.unlink()
    return row


def train(w, cache, index, plan, path):
    from ..suffix.screen import compile_model
    start = r.clock()
    w.mkdir()
    compile_model(w, plan, hidden)
    with (w/'forecast').open('wb') as out:
        subprocess.run([w/'probe', path, str(r.N)], stdout=out, check=True)
    row = measure(w, cache, index, plan)
    row['cost'] = r.elapsed(start)
    (w/'result.json').write_text(json.dumps(row, indent=2)+'\n')
    return row


def ledger(out):
    rows = []
    for index in range(-1, 18):
        work = out/str(index)
        row = json.loads((work/'result.json').read_text())
        data = (work/'winner.run').read_bytes()
        r.check(r.sha256(data).hexdigest() == row['sha'] and len(data) == row['total'])
        image = (work/'image').read_bytes()
        file_size, memory = unpack_from('<QQ', image, 64+56+32)
        rows.append(dict(index=index, plan=row['plan'], main=row['main'],
                         packed=row['packed'], total=len(data), sha=row['sha'],
                         bss=memory-file_size,
                         coded=[g['coded'] for g in row['groups']]))
    return rows


def run(out, cache, cal, path):
    from ..suffix.screen import signals
    from .audit import check, certificate
    signals(path)
    # These files participate in compilation or control arithmetic readback.
    for name, digest in json.loads((HERE/'inputs.json').read_text()).items():
        r.check(r.sha256((cache/name).read_bytes()).hexdigest() == digest)
    r.check(r.sha256((cache/'forecast').read_bytes()).hexdigest() == PIN)
    out.mkdir()
    subprocess.run(['g++', '-O3', '-I', cache, r.X/'precision/trace.cpp',
                    '-o', out/'trace'], check=True)
    measure(out/'-1', cache, -1)
    rows = [measure(out/str(i), cache, i) for i in range(len(PLANS))]
    guided = min(rows, key=lambda row: row['total'])['plan']
    train(out/'16', cache, 16, HIDDEN, path)
    train(out/'17', cache, 17, guided, path)
    grid = ledger(out)
    best = check(grid)
    (out/'grid.json').write_text(json.dumps(grid, indent=2)+'\n')
    (out/'Prices.lean').write_text(certificate(grid))
    path = out/str(best['index'])/'winner.run'
    verify_pinned(path, cal, out/'native.json', best['total'], best['sha'])
    challenger = min(grid[1:], key=lambda row: row['total'])
    if challenger == best:
        shutil.copyfile(out/'native.json', out/'challenger.json')
    else:
        path = out/str(challenger['index'])/'winner.run'
        verify_pinned(path, cal, out/'challenger.json', challenger['total'], challenger['sha'])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('out', 'single_keep', 'calgary', 'signals'):
        parser.add_argument(key, type=Path)
    run(*(p.resolve() for p in vars(parser.parse_args()).values()))
