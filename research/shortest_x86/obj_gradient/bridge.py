"""Generate recurrent-teacher calibration networks and price complete ELFs."""
import json
from pathlib import Path
import resource
import subprocess
import sys
import time
from .audit import HERE, PINS, digest, require
from .expand import pack

TEACHER = 'w256-g4'
PIN = '3d4033534b28c58674a55b42152df40c1282e5bbdc8d573438f690c0b6d38849'
TRACE = '6b6bd1fca63e99e9280202fc7b2b3312438924a709ec58374187ff34166506b2'
MENU = ('word', '((word>>8)|(word<<8&65535))', '(word^(word>>8))',
        '((word-((history>>lane)>>16))&65535)')
BANK = json.loads((HERE/'bank.json').read_text())


# Best complete cost, shared misses, stream gain and severe misses in stage one.
PARENTS = (1,3,25,31)


def generate(i):
    if i == -1:
        return '#define CONTROL_ONLY\n'
    require(0<=i<48,'architecture')
    mode=0
    if i>=32:
        mode=1+(i-32)%4
        i=PARENTS[(i-32)//4]
    word=MENU[i//8]
    return (f'#define TRANSFORM {word}\n#define STRIDE {2+(i//2)%4}\n'
            f'#define BRIDGE_MODE {mode}\n#define BRIDGE_RATE (1.f/{64 << (i%2)}.f)\n'+(HERE/'bridge.h').read_text())


def build(root, cache, output, i):
    t=time.monotonic()
    ref=root/TEACHER
    paths=[cache/name for name in list(BANK)[:4]]
    for name,path in zip(BANK,paths):
        require(digest(path)==BANK[name],name)
    for f,h in {**PINS,'forecast':TRACE}.items():
        require(digest(ref/f)==h,f)
    w=output/str(i)
    w.mkdir(parents=True)
    header=generate(i)
    (w/'generated.h').write_text(header)
    for f in ('side','fork.h'):
        (w/f).write_bytes((ref/f).read_bytes())
    subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-I',w,
                    HERE/'bridge.cpp','-o',w/'encode'],check=True)
    with (ref/'forecast').open('rb') as f:
        values=subprocess.check_output([w/'encode',*paths],cwd=w,stdin=f).split()
    row=pack(root,w,i,teacher=TEACHER,custom=header,pin=PIN,
             control='c3b189250b2c2efb3683e8aeb392a2e07986ab501fe1d684b6f1ec0e571d4d7d',
             image_sha='a609af574a654363669516f1e6240985bb1dda0eca6eaaf673936c6fd41a8aab')
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    row.update(zip(('wrong','severe','gain','shared','hard','tail','lower','probe_cpu',
                    'shared_min_micro','shared_max_micro','hard_min_micro','hard_max_micro'),
                   map(float,values),strict=True))
    row.update(wall=round(time.monotonic()-t,3),child_cpu=round(usage.ru_utime+usage.ru_stime,3),
               peak_kib=usage.ru_maxrss)
    (w/'receipt.json').write_text(json.dumps(row)+'\n')
    print(i,row['total'],row['shared'],flush=True)


if __name__=='__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:4]),int(sys.argv[4]))
