"""Equivalent adaptive states and compact mask readers for the Calgary branch."""
import hashlib
import json
import resource
import subprocess
import tempfile
import time
from pathlib import Path
from struct import pack_into, unpack_from

import branch_search as branch
from transform_classes import digest, handoff, require


def stride(image):
    """DF is clear. SCASQ reads the mask just written and advances RDI by 8."""
    require(image[232] == 0xfc and image[263:268] == bytes.fromhex('83c708e2ea'))
    out = bytearray(image)
    for offset in (96, 104, 234, 811, 906):
        pack_into('<I', out, offset, unpack_from('<I', out, offset)[0] - 1)
    out[263:268] = bytes.fromhex('48afe2eb')
    return bytes(out)


def states(src, drop, shift, turns):
    """Represent history by its suffix in fixed point, rotate each eight-row block."""
    canonical(drop, shift, turns, 0, 0, 0)

    def change(old, new):
        nonlocal src
        require(src.count(old) == 1)
        src = src.replace(old, new)

    change('U fails=0,hist=0,guess;', 'U ef=0,eh=0,guess;')
    change('U p=f[0]>>1;', f'U hist=eh>>{shift},fails=ef>>{shift}; U p=f[0]>>1;')
    for var, slot, bit, mask in [('hist','eh','y',65535), ('fails','ef','(y^guess)',1023)]:
        limit = mask if drop else 0xffffffff
        change(f'{var}=2*{var}+{bit};',
               f'{slot}=((2*({slot}>>{shift})+{bit})&{limit}u)<<{shift};')
    change('weights[idx[j]]', f'weights[(idx[j]&~7u)|((idx[j]+{turns})&7u)]')
    return src


def usage():
    u, v = resource.getrusage(0), resource.getrusage(-1)
    return [time.monotonic(), u.ru_utime+v.ru_utime, u.ru_stime+v.ru_stime]


def elapsed(start):
    return dict(zip(('wall','user','system'), [b-a for a,b in zip(start,usage())]))


def screen(folder, tmp):
    start = usage()
    row = branch.inputs()[10]
    src = (folder/'10.h').read_bytes()
    require(digest(src) == row['model'])
    for name, expected in branch.CACHE.items():
        with (folder/name).open('rb') as f:
            require(hashlib.file_digest(f,'sha256').hexdigest() == expected)
    subprocess.run(['g++','-std=c++17','-O3',branch.HERE/'intermediate.cpp',
                    '-o',tmp/'events'],check=True)
    report = {'setup':elapsed(start),'states':[]}
    groups = set()
    for drop, shift, turns in PLANS:
        tick = usage()
        model = states(src.decode(), drop, shift, turns).encode()
        (tmp/'10.h').write_bytes(model)
        for name in branch.CACHE:
            if not (tmp/name).exists():
                (tmp/name).symlink_to(folder/name)
        branch.replay(tmp,tmp,dict(row,model=digest(model)))
        groups.add((signature((drop,shift,turns)),row['trace']))
        report['states'].append(dict(drop=drop,shift=shift,turns=turns,
                                     trace=row['trace'],model=digest(model),
                                     diagnostic=(tmp/'predict').stat().st_size,
                                     **elapsed(tick)))
    # Reuse one arithmetic replay only after every forecast was checked.
    require(len(groups) == 1)
    tick = usage()
    image, _ = branch.restore(folder,tmp,row,0,1)
    require(digest(image)==branch.WINNER)
    report['arithmetic'] = elapsed(tick)
    return report


def canonical(drop, shift, turns, history, failures, row):
    # Only the pinned model observes these suffixes. All row blocks are aligned.
    require((drop, shift) in ((0,0),(1,0),(1,1)) and 0 <= turns <= 8)
    require(0 <= row < 24064)
    for value, bits in ((history,16),(failures,10)):
        require(0 <= value < 1 << (bits+shift if drop else 32))
        require(value % (1 << shift) == 0)
    return ((history >> shift) & 65535, (failures >> shift) & 1023,
            (row & ~7) | ((row - turns) & 7))


def signature(plan):
    """Canonical observations of each contributing bit and row residue."""
    drop, shift, turns = plan
    return tuple(canonical(*plan, (bit & (65535 if drop else 0xffffffff)) << shift,
                           (bit & (1023 if drop else 0xffffffff)) << shift,
                           (i+turns) % 8)
                 for i in range(32) for bit in [1 << i])


def images(folder, destination):
    start = usage()
    leaves = []
    best = None
    for row in branch.inputs():
        for pic, (packed, sha, inner) in enumerate(row['pictures']):
            raw = (folder/f"{row['id']}-{pic+2}.run").read_bytes()
            require(digest(raw) == sha)
            basis = branch.positional(raw)
            for method, image in enumerate((raw,basis,stride(basis))):
                require(digest(handoff(image)) == inner)
                size = 1086 - (0,6,7)[method] + packed + row['main'] + 37781 + 4573 + branch.PIC[pic] - 4
                require(size == len(image))
                leaves.append([row['id'],pic,method,size,digest(image)])
                if best is None or len(image) < len(best):
                    best = image
    destination.write_bytes(best)
    return dict(leaves=leaves,**elapsed(start))


PLANS = [(0,0,0),(0,0,1),(1,0,0),(1,1,0),(1,1,3),(1,1,8)]
SIZES = [111261,768771,610856,102400,377109,21504,246814,53161,82199,
         513216,39611,71646,49379,93695]
WIN = 'cd4ddd2d77164c2dff3a7833a69d81e9c335d4f34d7813131e9409447dfdaf43'


def verify(data):
    require(digest(data) == branch.ir.TARGET and len(data) == sum(SIZES))
    start = 0
    files = {}
    manifest = (branch.HERE/'../../calgary.sha256').read_text().splitlines()
    for n, line in zip(SIZES, manifest, strict=True):
        sha, name = line.split()
        require(digest(data[start:start+n]) == sha)
        files[name] = sha
        start += n
    return files


def audit(report):
    rows = branch.inputs()
    states_seen = {}
    for plan, item in zip(PLANS,report['screen']['states'],strict=True):
        require(tuple(item[k] for k in ('drop','shift','turns')) == plan)
        key = signature(plan)
        require(item['trace'] == rows[10]['trace'] == states_seen.setdefault(key,item['trace']))
    leaves = report['images']['leaves']
    require(len(leaves) == 126)
    require(len({r[4] for r in leaves}) == 126)
    bases = []
    for i, (ident,pic,method,n,sha) in enumerate(leaves):
        row = rows[i//6]
        require((ident,pic,method)==(row['id'],i//3%2,i%3))
        packed, raw, _ = row['pictures'][pic]
        price = 1086+packed+row['main']+37781+4573+branch.PIC[pic]-4
        require(n == price-(0,6,7)[method])
        if (ident,pic,method) == (10,0,1):
            require(sha == branch.WINNER)
        if method == 0:
            bases.append(n)
            require(sha == raw)
    proof = (branch.HERE.parent/'recursive_contexts/State.lean').read_text()
    require('def bases : List Nat := '+str(bases)+'\n' in proof)
    best = min(leaves,key=lambda r:r[3])
    require(best == [10,0,2,571258,WIN])
    if 'handoff' in report:
        cross = report['handoff']
        require(cross['inner'] == rows[10]['pictures'][0][2] and cross['size']==587126)
        prior = json.loads((branch.HERE/'branch_results.json').read_text())['native']
        require(prior['image']==branch.WINNER and prior['exact'] and prior['exit']==0)
        require(prior['output']==branch.ir.TARGET and prior['size']==sum(SIZES))
        require(cross['control']==branch.WINNER and cross['image']==WIN)
        files = cross['files']
    else:
        native = report['native']
        require(native['image']==WIN and native['output']==branch.ir.TARGET and
            native['size']==sum(SIZES) and native['exit']==0)
        files = native['files']
    require(files=={line.split()[1]:line.split()[0] for line in
            (branch.HERE/'../../calgary.sha256').read_text().splitlines()})
    return best


def run(args):
    if getattr(args,'relabel',False):
        from research.shortest_x86.generator.relabel import run as optimize
        require(len({signature(plan) for plan in PLANS}) == 1)
        return optimize(args.inputs,args.directory)
    if getattr(args,'generator',False) or getattr(args,'shared_rules',False):
        from research.shortest_x86.generator.search import generate
        require(len({signature(plan) for plan in PLANS}) == 1)
        return generate(args.inputs,args.directory,getattr(args,'shared_rules',False))
    if getattr(args,'futures',False):
        from research.shortest_x86.futures.profile import run as analyze
        # Verify the suffix projection before sharing the machine across
        # equivalent representations. No raw byte counts price neural bits.
        require(len({signature(plan) for plan in PLANS}) == 1)
        result = analyze(args.inputs,args.directory)
        model = json.loads((args.directory/'predictor.json').read_text())
        def follow(q, x):
            return model['banks'][model['states'][q][1]][x]
        def classify(h):
            return follow(follow(model['start'],h>>8),h&255)
        # Every 16-bit history is reached by two bytes. Share by complete
        # future behavior, not just by equality of the current forecast.
        classes = [classify(h) for h in range(65536)]
        require(len(set(classes)) == len(model['states']))
        for plan in PLANS:
            _,shift,turns = plan
            for h,q in enumerate(classes):
                decoded = canonical(*plan,h<<shift,0,turns%8)[0]
                require(classes[decoded] == q)
        result['shtuka'] = dict(plans=len(PLANS),checked=len(PLANS)*65536,
                                shared_states=len(set(classes)))
        (args.directory/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
        return result
    if args.audit:
        return audit(json.loads((branch.HERE/'shtuka_results.json').read_text()))
    folder = args.inputs.resolve()
    out = args.directory.resolve()
    out.mkdir()
    exe = out/'winner.run'
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        report = dict(screen=screen(folder,Path(tmp)),images=images(folder,exe))
    require(digest(exe.read_bytes()) == WIN)
    exe.chmod(0o700)
    tick = usage()
    with tempfile.TemporaryDirectory() as tmp:
        data = subprocess.check_output([exe],env={},cwd=tmp,stdin=subprocess.DEVNULL)
    report['native'] = dict(image=WIN,output=digest(data),size=len(data),
                            exit=0,files=verify(data),**elapsed(tick))
    (out/'report.json').write_text(json.dumps(report,indent=2))
    return audit(report)
