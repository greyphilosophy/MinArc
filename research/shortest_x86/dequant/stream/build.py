"""Rebuild the entire nested executable for each stream, then audit its byte count."""
from concurrent.futures import ThreadPoolExecutor
import json
import shutil
from zipfile import ZipFile
import struct
import subprocess as sp
from .plan import SRC, X, LAWS, BASE, change, header
from ..search import diagnostic, link, clock, elapsed, write, require, sha, OTHER, FRONT, HERE
from ..model import normalize, parse_masks

FLAGS = ('-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 '
         '-fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib '
         '-ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables '
         '-fno-exceptions -fno-rtti -fno-pie -no-pie').split()

def checkpoint(path):
    """Use just the two pinned historical inputs. No archive member is extracted."""
    with ZipFile(path) as z:
        def member(name, size, digest):
            info = z.getinfo(name)
            require(info.file_size == size, 'checkpoint size: '+name)
            data = z.read(info)
            require(sha(data) == digest, 'checkpoint hash: '+name)
            return data

        source = member('runs/key5/decoder.cpp', 23968,
                        '3f7acf01087b2c5d9c17b7cefafe9e707ea1b78c2877ce727f52262faffcb8a9')
        table = member('src/c', 3437,
                       '189144651f9594d45e5aa066e5f17d13ca0a449314a8fc2d7e7290ba001f88b5')
    return source.decode('utf-8'), table


def compile_reader(d, packet, source, model, table):
    def run(*a):
        result=sp.run(a,cwd=d,stdout=sp.DEVNULL,stderr=sp.PIPE,text=True)
        if result.returncode:
            raise RuntimeError(result.stderr)
    # Isolate headers from other generated experiments in the checkout.
    for name in ('backoff.h','composition.h','numeric.h','post.h','patch.h'):
        shutil.copyfile(X/name,d/name)
    (d/'c').write_bytes(table)
    (d/'payload').write_bytes(packet)
    (d/'decoder.cpp').write_text(source)
    (d/'expert.h').write_text(model)
    run('g++','-I',SRC,*FLAGS,'-c','decoder.cpp','-o','decoder.o')
    run('gcc','-c',SRC/'packet.S','-o','packet.o')
    run('ld','--build-id=none','-T',SRC/'image.ld','decoder.o','packet.o','-o','inner')
    b=bytearray((d/'inner').read_bytes())
    end=max(sum(struct.unpack_from('<Q16xQ',b,72+56*i)) for i in range(3))
    b[40:48]=bytes(8)
    b[58:64]=bytes(6)
    inner=bytes(b[:end])
    require(inner.endswith(packet),'inner layout')
    (d/'inner').write_bytes(inner)
    return inner

def reader_source(source,size,bits,wide=False):
    src=change(source,'539642',str(42581+size))
    if wide:
        return change(src,'q+b*(z-q>>13)+(b*(z-q&0x1fff)>>13)',
                      f'q+((unsigned long long)(z-q)*b>>{bits+1})')
    return change(src,'q+b*(z-q>>13)+(b*(z-q&0x1fff)>>13)',
                  f'q+b*(z-q>>{bits+1})+(b*(z-q&{(2<<bits)-1})>>{bits+1})')

def build(out,idx,k,reader):
    d=out/f'b{idx}_{k}'
    d.mkdir()
    wide = k==len(LAWS)
    if wide:
        k=2
    info=json.loads((out/str(idx)/'streams.json').read_text())
    key=info['key']
    # Reject arbitrary C++ expressions from modified candidate receipts.
    from .plan import keys, more
    allowed=keys()
    if idx>=len(allowed):
        allowed+=more(json.loads((out/'spectrum.json').read_text())['rows'])
    require(key==list(allowed[idx]),'unknown key')
    law=LAWS[k]
    stream=(out/str(idx)/f'stream{k}').read_bytes()
    require(info['streams'][k]==dict(law=list(law),size=len(stream),sha=sha(stream)),'stream')
    raw=(out/'inner').read_bytes()[FRONT:]
    packet=raw[:42581]+stream+raw[-23977:]
    source,table=reader
    inner=compile_reader(d,packet,reader_source(source,len(stream),law[0],wide),header(key,law),table)
    front=len(inner)-len(packet)
    length=front+4800
    norm=normalize(inner[:front])
    require(normalize(norm,True)==inner[:front],'branch filter')
    digits=(out/'control').read_bytes()[986:1086]
    sp.run(['gcc','-O3','-ffp-contract=off','-I',HERE,f'-DLENGTH={length}',
            HERE/'host.c','-o','packer'],cwd=d,check=True)
    packed=sp.check_output(['./packer'],cwd=d,input=struct.pack('<32QfI',*parse_masks(digits),
                           9e-11,0)+norm+inner[front:length])
    args=(digits,packed,inner[length:],'9e-11',False,None)
    elf=link(d,*args,front=front,main=len(stream))
    require(diagnostic(d,*args,front=front,main=len(stream))==inner,'outer roundtrip')
    require(len(elf)==1086+OTHER+len(stream)+len(packed),'total')
    if (idx,k)==(0,0):
        require(sha(elf)==BASE,'control executable')
    row=dict(id=(120+idx if wide else idx*len(LAWS)+k),key=idx,law=k,main=len(stream),stream=sha(stream),
             packed=len(packed),front=front,inner=sha(inner),total=len(elf),sha=sha(elf))
    (d/'candidate.run').write_bytes(elf)
    write(d/'row.json',row)
    print(idx,k,len(stream),len(packed),len(elf),flush=True)
    return row

def batch(out,ids,jobs,name,reader):
    start=clock()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows=list(pool.map(lambda pair:build(out,*pair,reader),ids))
    write(out/(name+'.json'),dict(jobs=jobs,rows=rows,time=elapsed(start)))
