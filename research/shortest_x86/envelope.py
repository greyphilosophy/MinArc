"""Price a separate ZIP delivery of the verified ELF, with the host zlib."""
import argparse
import io
import json
from pathlib import Path
import subprocess
import zipfile
import zlib

from frontier import HERE, r, receipt


def pack(raw,level):
    entry=zipfile.ZipInfo('restore')
    entry.external_attr=0o100755<<16
    buf=io.BytesIO()
    method=zipfile.ZIP_DEFLATED if level else zipfile.ZIP_STORED
    with zipfile.ZipFile(buf,'w') as out:
        out.writestr(entry,raw,compress_type=method,compresslevel=level)
    with zipfile.ZipFile(buf) as check:
        if check.read('restore')!=raw:
            raise ValueError('ZIP replay')
        size=check.getinfo('restore').compress_size
    data=buf.getvalue()
    if len(data)!=size+112:
        raise ValueError('unexpected ZIP headers')
    return data,size


def price(raw):
    t=r.clock()
    if r.digest(raw)!=receipt(10)['winner']['sha256']:
        raise ValueError('unexpected ELF')
    rows=[]
    best=None
    for i in range(10):
        data,size=pack(raw,i)
        rows.append(dict(level=i,body=size,total=len(data),sha256=r.digest(data)))
        if best is None or len(data)<len(best):
            best=data
    return best,dict(rows=rows,version=zlib.ZLIB_RUNTIME_VERSION,
                     total=len(best),sha256=r.digest(best),timing=r.elapsed(t))


def check(data):
    rows=data['rows']
    if [a['level'] for a in rows]!=list(range(10)):
        raise ValueError('missing levels')
    if any(type(a[k]) is not int or a[k]<=0 for a in rows for k in ('body','total')):
        raise ValueError('bad price')
    if min(rows,key=lambda a:a['total'])['sha256']!=data['sha256']:
        raise ValueError('wrong selection')
    if type(data['total']) is not int:
        raise ValueError('bad minimum')
    pairs=','.join("(%d,%d)"%(a['body'],a['total']) for a in rows)
    proof=f"""import Std
def entries : List (Nat × Nat) := [{pairs}]
theorem envelopeMinimum :
    entries.length = 10 ∧ entries.any (fun e => e.2 == {data['total']}) = true ∧
    entries.all (fun e => decide (e.1 + 112 = e.2 ∧ {data['total']} ≤ e.2)) = true := by decide
"""
    subprocess.run(['lean','-j1','-DwarningAsError=true','--stdin'],
                   input=proof,text=True,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if bool(args.image)!=bool(args.output):
        parser.error('provide both --image and --output, or neither to check')
    if args.image:
        best,report=price(args.image.read_bytes())
        check(report)
        with args.output.open('xb') as out:
            out.write(best)
        print(json.dumps(report,indent=2))
    else:
        check(json.loads((HERE/'envelope.json').read_text()))
