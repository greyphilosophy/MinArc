"""Equivalent adaptive states and compact mask readers for the Calgary branch."""
import json
import resource
import subprocess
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
            require(branch.hashlib.file_digest(f,'sha256').hexdigest() == expected)
    subprocess.run(['g++','-std=c++17','-O3',branch.HERE/'intermediate.cpp',
                    '-o',tmp/'events'],check=True)
    report = {'setup':elapsed(start),'states':[]}
    for drop, shift, turns in [(0,0,0),(0,0,1),(1,0,0),(1,1,0),(1,1,3),(1,1,8)]:
        tick = usage()
        model = states(src.decode(), drop, shift, turns).encode()
        (tmp/'10.h').write_bytes(model)
        for name in branch.CACHE:
            if not (tmp/name).exists():
                (tmp/name).symlink_to(folder/name)
        branch.replay(tmp,tmp,dict(row,model=digest(model)))
        report['states'].append(dict(drop=drop,shift=shift,turns=turns,
                                     trace=row['trace'],model=digest(model),
                                     diagnostic=(tmp/'predict').stat().st_size,
                                     **elapsed(tick)))
    tick = usage()
    image, _ = branch.restore(folder,tmp,row,0,1)
    require(digest(image)==branch.WINNER)
    report['arithmetic'] = elapsed(tick)
    return report


def canonical(drop, shift, turns):
    # Only the pinned model observes these suffixes. All row blocks are aligned.
    require((drop, shift) in ((0,0),(1,0),(1,1)) and 0 <= turns <= 8)
    return (16, 10, 0)  # inverse rotate, unscale, retain observable suffixes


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
