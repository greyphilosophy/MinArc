"""Opt-in specialized Calgary search. Private inputs and outputs stay local."""
import argparse
import hashlib
import json
from pathlib import Path
import resource
import shutil
from struct import unpack_from
import subprocess
import multiprocessing
import tempfile
import time

from ..classes.transform_classes import safe
from ..fisher.audit import CONTROL, OUTPUT, certificate, read, receipts
from ..tempering.build import compile_inner, r
from .model import MENU, render

HERE = Path(__file__).resolve().parent
X = HERE.parent
HEADERS = ('adaptive_expert.h', 'backoff.h')
PINS = {
    'composition.h': 'e085910410d672ab073f497a0eccc9973136893dd9270975330810515253a298',
    'fork.h': 'e0157c3df688bd4cdcaf8a68a94e0f383e2158d17e029ad49f6f709910cda1fe',
    'image.ld': '8322758661da7431442ac804bd0b0e3301b611f8f374a0afaf2f6e5a4465e70b',
    'learned.inc': 'b93bf9b306f04155752294148e12556efbd45f649f45b4c6c03d30a9d4e99e9d',
    'packet': '33e2e8d47755ba14d526b43ff0c447fdaf281af345e04580bcb0dd1a36e9cbe9',
    'reader': '40aecb34c4c74f1d51ac114882f45c5b7086d322bbf359b1b1fa6855fec1d7f9',
    'side': '7a9543b64ab27ff60cc0bc274143f053c81a51e657b60e31178796cca43b4bf7',
    'signals': 'c704aaea42d9c0d1a942f47640ebb527c97667b6a61132ec86b13e8baee6eb0b',
}


def require(ok):
    if not ok:
        raise ValueError('evidence verification failed')


def digest(path):
    with path.open('rb') as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
        return h.hexdigest()


def price(w, inputs):
    for k in ('reader','composition.h','fork.h','image.ld','learned.inc','side'):
        shutil.copyfile(inputs/k,w/k)
    packet=(inputs/'packet').read_bytes()
    main=(w/'main').stat().st_size
    rows=[]
    for col in (True,False):
        inner,payload=compile_inner(w,packet,col,(w/'adaptive_expert.h').read_text(),493023)
        masks=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda x:x['total'])
        words=r.parse_masks(bytes.fromhex(masks['digits']))
        for key in (0,87):
            if key:
                for i,j in ((1,4),(20,21)):words[i],words[j]=words[j],words[i]
            elf,packed,count=r.outer(w,inner,payload[4800:],words,**({'speed_pm':107} if key else {}))
            if safe(unpack_from('<I',elf,0x349)[0]+5,unpack_from('<I',elf,0x31c)[0]):elf=r.compact(elf,words,count)
            else:packed+=18
            require(len(elf)==61369+packed+main and r.handoff(elf)==inner)
            row=dict(main=main,packed=packed,total=len(elf),key=key,columns=col,sha=r.sha256(elf).hexdigest())
            if not rows or len(elf)<min(x['total'] for x in rows):
                (w/'elf.run').write_bytes(elf)
                (w/'result.json').write_text(json.dumps(row))
            rows.append(row)
    (w/'layouts.json').write_text(json.dumps(rows))

def measure(w, inputs):
    t = time.monotonic()
    for header, source in zip(HEADERS, render(w.name), strict=True):
        (w/header).write_text(source)
    subprocess.run(['g++','-O3','-ffp-contract=off','-I',w,X/'suffix/probe.cpp',
                    '-o',w/'probe'],check=True)
    with (w/'forecast').open('wb') as out:
        subprocess.run([w/'probe',inputs/'signals','18022496'],stdout=out,check=True)
    shutil.copyfile(inputs/'side',w/'side')
    with (w/'forecast').open('rb') as src, (w/'groups').open('wb') as out:
        subprocess.run([w.parent/'trace','0','8'],cwd=w,stdin=src,stdout=out,check=True)
    price(w, inputs)
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    (w/'cost').write_text(json.dumps(dict(cpu=u.ru_utime+u.ru_stime+time.process_time(),
                                         wall=time.monotonic()-t,peak=u.ru_maxrss)))


def replay(w):
    blob=(w/'elf.run').read_bytes()
    sha=hashlib.sha256(blob).hexdigest()
    require(sha==json.loads((w/'result.json').read_text())['sha'])
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'winner'
        p.write_bytes(blob);p.chmod(0o700)
        t=time.monotonic()
        raw=subprocess.run([p],cwd=td,env={},stdin=subprocess.DEVNULL,capture_output=True,check=True)
        usage=resource.getrusage(-1)
        require(not raw.stderr)
        b=raw.stdout
        require(len(b)==3141622 and hashlib.sha256(b).hexdigest()==OUTPUT)
        off=0
        for line,n in zip((X.parent/'calgary.sha256').read_text().splitlines(),[111261,768771,610856,102400,377109,21504,246814,53161,82199,513216,39611,71646,49379,93695],strict=True):
            require(hashlib.sha256(b[off:off+n]).hexdigest()==line.split()[0])
            off+=n
        require(off==len(b))
        result=dict(sha=sha,status=raw.returncode,output=hashlib.sha256(b).hexdigest(),exact=True,size=len(b),wall=time.monotonic()-t,cpu=usage.ru_utime+usage.ru_stime,peak=usage.ru_maxrss,native=True)
        print(result)
        (w/'native.json').write_text(json.dumps(result,indent=2)+'\n')


def collect(out):
    data = {}
    for name in MENU:
        w = out/name
        require((w/'forecast').stat().st_size == 4*18022496)
        require(digest(w/'elf.run') == read(w/'native.json')['sha'])
        data[name] = dict(sources=[digest(w/h) for h in HEADERS],
                          forecast=digest(w/'forecast'), groups=read(w/'groups'),
                          main=(w/'main').stat().st_size, layouts=read(w/'layouts.json'),
                          build=read(w/'cost'), replay=read(w/'native.json'))
    return data


def validate(data):
    require(tuple(data) == MENU)
    rows = []
    for name in MENU:
        rec = data[name]
        require(rec['sources'] == [hashlib.sha256(s.encode()).hexdigest()
                                   for s in render(name)])
        require(len(rec['groups']) == 2 and
                sum(g['coded'] for g in rec['groups']) == 18022496-8064)
        require([(x['columns'],x['key']) for x in rec['layouts']] ==
                [(c,k) for c in (True,False) for k in (0,87)])
        for x in rec['layouts']:
            require(x['main'] == rec['main'] and x['packed'] > 0 and
                    x['total'] == x['main'] + x['packed'] + 61369)
            rows.append(dict(x,name=name))
        for phase in ('build','replay'):
            require(all(rec[phase][k] > 0 for k in ('cpu','wall','peak')))
    require(min(rows[:4],key=lambda x:x['total'])['sha'] == CONTROL)
    receipts({n:data[n]['replay'] for n in MENU},rows,MENU)
    return certificate(rows,MENU,'EvidencePrices')


def publish(out):
    data = collect(out)
    proof = validate(data)
    (out/'EvidencePrices.lean').write_text(proof)
    (out/'results.json').write_text(json.dumps(data,indent=2)+'\n')


def main():
    if not __debug__:
        raise RuntimeError('assertions required for inherited tools')
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action',required=True)
    sub.add_parser('audit')
    b = sub.add_parser('bench')
    b.add_argument('inputs',type=Path)
    b.add_argument('work',type=Path)
    args = parser.parse_args()
    if args.action == 'audit':
        require(validate(read(HERE/'results.json')) == (HERE/'EvidencePrices.lean').read_text())
        return
    inputs, out = args.inputs.resolve(), args.work.resolve()
    for name, pin in PINS.items():
        require(digest(inputs/name) == pin)
    out.mkdir(mode=0o700)
    subprocess.run(['g++','-O3','-I',inputs,X/'precision/trace.cpp','-o',out/'trace'],check=True)
    for name in MENU:
        w = out/name
        w.mkdir()
        for stage, params in ((measure,(w,inputs)), (replay,(w,))):
            # Isolate child resource counters for each phase.
            worker = multiprocessing.get_context('spawn').Process(target=stage,args=params)
            worker.start()
            worker.join()
            require(worker.exitcode == 0)
    publish(out)


if __name__ == '__main__':
    main()
