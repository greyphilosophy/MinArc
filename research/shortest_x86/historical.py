"""Evaluate the pinned April 2005 PAsQDa entry under the MinArc stdout contract."""
import argparse
import ctypes as c
from ctypes.util import find_library
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from bench_deflate import cases, clock, elapsed, digest
from encoding import lift
from pasqda.pack import pack
import certified
import standalone as s

ROOT = s.ROOT / 'pasqda'
HA = 'cc3a9bd3471747f20d3b50279350d8ce35e33a47dee5e0cbe77f035ad60490cb'
SOURCE = '736271529234d3e2e004ff994ecf475ffca9724271efbf6c8600ee7ffa8645fc'
DATA = '71fbac9be355cdc8bb5059745d6c4951601528bb29eaf17b64512f71ec3fcdbf'


def extract(archive):
    # Reject any other input before parsing, compiling or executing anything.
    if digest(archive)!=HA:
        raise ValueError('expected the original pc.ha')
    # Stored HA members, 32-byte first header and 23-byte second header.
    rar=archive[32:32+10875]
    data=archive[-592486:]
    lib=c.CDLL(find_library('archive') or 'libarchive.so.13')
    lib.archive_read_new.restype=c.c_void_p
    handle=c.c_void_p(lib.archive_read_new())
    entry=c.c_void_p()
    buf=c.create_string_buffer(39774)
    lib.archive_read_data.restype=c.c_ssize_t
    try:
        if (lib.archive_read_support_format_rar(handle)!=0 or
            lib.archive_read_open_memory(handle,rar,c.c_size_t(len(rar)))!=0 or
            lib.archive_read_next_header(handle,c.byref(entry))!=0 or
            lib.archive_read_data(handle,buf,c.c_size_t(len(buf)))!=39773):
            raise ValueError('libarchive could not read pc.cpp')
    finally:
        lib.archive_read_free(handle)
    src=buf.raw[:39773]
    if digest(src)!=SOURCE or digest(data)!=DATA:
        raise ValueError('member mismatch')
    return src,data


def adapt(archive,packed):
    src,data=extract(archive)
    code=src.decode('ascii').replace('\r','')
    code=code[code.index('#define au'):code.index('int main(')]
    code=code[:code.index('string getline(')]+code[code.index('char* di['):]
    code=code.replace('unsigned long U32','unsigned int U32').replace('(int)alc','(long)alc')
    code=code.replace('using namespace std;','')
    if packed:
        code=pack(code)
    header,payload=data.split(b'\x1a',1)
    files=[(f,int(n)) for n,f in (line.split() for line in header.splitlines()[1:])]
    table=[]
    for f,n in files:
        offset=sum(k for name,k in files if name<f)
        table.append('{'+str(n)+','+str(offset)+'}')
    code=('#include "pre.h"\n'+code+'\n#undef min\n#undef max\nstatic const int table[][2]={'
          +','.join(table)+'};\n#include "run.h"\n')
    return code,payload


def build(archive,packed,work,*,transform=None,flags=(),trace=False,states=False,inspect=None,
          adapter=adapt,run_header=None):
    backend=s.backend()
    if states and not trace:
        raise ValueError("state observations need a diagnostic build")
    code,payload=adapter(archive,packed)
    if transform:
        code=transform(code)
    if trace:
        code=code.replace('#include "pre.h"', '#include "pre.h"\n#include "trace.h"')
        if code.count('por.u(y);')!=1:
            raise ValueError('missing arithmetic decision')
        code=code.replace('por.u(y);','observe(p,y); por.u(y);')
        shutil.copyfile(ROOT/'trace.h',work/'trace.h')
    for name in ('image.ld','pre.h'):
        shutil.copyfile(ROOT/name,work/name)
    run=run_header if run_header is not None else (ROOT/'run.h').read_text()
    if packed:
        run=run.replace('for (Init', 'unpack();\n  for (Init')
        if 'unpack();' not in run:
            raise ValueError('missing table initialization')
    if trace:
        run=run.replace('exit(0);','flushTrace(); exit(0);')
        if states:
            run=run.replace("flushTrace();", "flushTrace(); for(auto x:seen) observe(0,x); flushTrace();")
    (work/'run.h').write_text(run)
    (work/'decoder.cpp').write_text(code)
    (work/'payload').write_bytes(payload)
    backend.tool(work,'g++','-std=gnu++17','-Oz',*flags,'-fpermissive','-fno-strict-aliasing',
        '-fwrapv','-nostdlib','-ffreestanding','-static','-fno-stack-protector',
        '-fno-asynchronous-unwind-tables','-fno-exceptions','-fno-rtti','-fno-pie',
        '-no-pie','-Wl,--build-id=none,-T,image.ld','decoder.cpp',backend.BASE/'packet.S',
        '-o','image')
    sym={a[2]:int(a[0],16)-s.BASE for line in backend.tool(work,'nm','image').splitlines()
         if len(a:=line.split())==3}
    if inspect:
        inspect(backend.tool(work,"nm","-S","image"))
    backend.strip_sections(work/'image')
    blob=(work/'image').read_bytes()
    start,end=sym[b'codeStart'],sym[b'codeEnd']
    if blob[sym[b'packet']:sym[b'packet_end']]!=payload:
        raise ValueError('incorrect packet layout')
    records=lift(blob[start:end],s.BASE+start)
    if any(x['text'] is None for x in records):
        raise ValueError('unresolved instructions')
    return blob,dict(packed=packed,sha256=digest(blob),offset=start,code=end-start,
                     instructions=len(records),payload=len(payload),total=len(blob),
                     other=len(blob)-len(payload)-(end-start))


def evaluate(archive,packed,target,rattle=None):
    with tempfile.TemporaryDirectory() as d:
        t=clock()
        blob,row=build(archive,packed,Path(d))
        row['build']=elapsed(t)
    if rattle:
        t=clock()
        row['resolved']=certified.audit(blob,row,os.environ.get('RATTLE_LEAN','lean'),rattle)
        row['audit']=elapsed(t)
    with tempfile.TemporaryDirectory() as d:
        t=clock()
        s.write(Path(d)/'recover',blob)
        out=subprocess.check_output(['./recover'],env={},cwd=d,timeout=960)
        row['replay']=elapsed(t)
        if out!=target:
            raise ValueError('Calgary replay mismatch')
        row.update(output_sha256=digest(out),output_bytes=len(out))
    return blob,row


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('calgary',type=Path)
    p.add_argument('--rattle',type=Path)
    p.add_argument('--output',type=Path,help='save the smallest verified standalone image')
    args=p.parse_args()
    target=dict(cases(args.calgary))['calgary-solid']
    raw=args.archive.read_bytes()
    best=None
    for packed in (False,True):
        blob,row=evaluate(raw,packed,target,args.rattle)
        print(json.dumps(row),flush=True)
        if best is None or len(blob)<len(best):
            best=blob
    if args.output:
        s.write(args.output,best)
