"""Paired end-to-end General costs, including all automatic screening."""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from .general_bench import ROOT, cases
from .search import CORPUS
from optimization import hurwitz

FLAGS={'base':['--no-hurwitz'],'auto':[],'full':['--hurwitz']}


def held_out():
    rng=random.Random(728194)
    yield 'source',(ROOT/'core/sfx/write.h').read_bytes()
    yield 'records',b''.join(b'log %05d %s\n'%(i,rng.choice([b'pass',b'retry',b'fail']))
                             for i in range(118))
    yield 'sparse',bytes(rng.choices([0,1,255],weights=[96,3,1],k=1536))
    yield 'bursts',b''.join(bytes([rng.randrange(256)])*rng.randrange(2,45)
                            for _ in range(108))
    yield 'random',rng.randbytes(2048)
    yield 'phase',rng.randbytes(4096)+b'change '*640


def measure(root,src,key):
    wire=root/(key+'.min')
    raw=root/(key+'.raw')
    for operation,paths,suffix,options in [
            ('compress',[src,wire],'',FLAGS[key]),
            ('decompress',[wire,raw],'-dec',[])]:
        receipt=root/(key+suffix+'.json')
        with receipt.open('xb') as f:
            subprocess.run([sys.executable,ROOT/'minarc.py',operation,*paths,'-j','1',*options],
                           stdout=f,check=True)


def collect(root,name,kind,data):
    sha=hashlib.sha256(data).hexdigest()
    row=dict(name=name,split=kind,n=len(data),sha=sha)
    for key in FLAGS:
        wire=(root/(key+'.min')).read_bytes()
        raw=(root/(key+'.raw')).read_bytes()
        result={}
        for op,suffix,output in [('encode','',wire),('decode','-dec',raw)]:
            receipt=json.loads((root/(key+suffix+'.json')).read_text())
            fields=('cpu_s','wall_s','peak_process_KiB','output_bytes','output_sha256','format')
            result[op]={field:receipt[field] for field in fields}
            if (len(output)!=receipt['output_bytes'] or
                    hashlib.sha256(output).hexdigest()!=receipt['output_sha256']):
                raise ValueError('receipt mismatch')
            if key=='auto' and op=='encode':
                result['screen']=receipt['hurwitz_screen']
        if raw!=data:
            raise ValueError('recovery mismatch')
        row[key]=result
    sizes=[row[k]['encode']['output_bytes'] for k in FLAGS]
    if sizes!=sorted(sizes,reverse=True):
        raise ValueError('size ordering')
    if sizes[0]==sizes[1] and row['base']['encode']['output_sha256']!=row['auto']['encode']['output_sha256']:
        raise ValueError('changed tie')
    print(name,*sizes,file=sys.stderr,flush=True)
    return row


def main(paths):
    rows=[]
    if paths:
        src=Path(paths[0]).resolve()
        data=src.read_bytes()
        if hashlib.sha256(data).hexdigest()!=CORPUS:
            raise ValueError('expected manifest-order Calgary')
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            if len(paths)==2:
                root=Path(paths[1])
            else:
                for key in FLAGS:
                    measure(root,src,key)
            rows.append(collect(root,'calgary','reference',data))
    else:
        for split,samples in [('development',cases()),('held-out',held_out())]:
            for name,data in samples:
                with tempfile.TemporaryDirectory() as td:
                    root=Path(td)
                    src=root/'raw'
                    src.write_bytes(data)
                    for key in FLAGS:
                        measure(root,src,key)
                    rows.append(collect(root,name,split,data))
    print(json.dumps(dict(threads=1,chunk_mib=8,helper_bytes=hurwitz.TOOL.stat().st_size,
                          compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
                          rows=rows),indent=2))


if __name__=='__main__':
    main(sys.argv[1:])
