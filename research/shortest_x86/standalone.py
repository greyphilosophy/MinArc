"""Build Linux x86-64 stdout executables. Never run arbitrary candidate code."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parent
BASE = 0x400000
HEADER = 176


@lru_cache(None)
def compile_reader(mode):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)/'reader'
        flags = {'literal':['-DLITERAL'],'period':['-DPERIOD'],'deflate':[]}[mode]
        subprocess.run(['gcc','-Oz','-ffreestanding','-fno-pie','-no-pie','-nostdlib',
                        '-fno-stack-protector','-fno-asynchronous-unwind-tables',
                        '-Wl,--build-id=none','-Wl,-T,'+str(ROOT/'code.ld'),*flags,
                        ROOT/'inflate.c','-o',p],check=True)
        entry, = struct.unpack_from('<Q',p.read_bytes(),24)
        subprocess.run(['objcopy','-O','binary','-j','.text',p,p.with_suffix('.bin')],check=True)
        return entry,p.with_suffix('.bin').read_bytes()


def image(payload,mode='deflate',output_length=None):
    entry,code = compile_reader(mode)
    if mode=='period':
        if not payload or len(payload)!=payload[0]+2 or output_length is None:
            raise ValueError('bad pattern')
    size = HEADER+len(code)+8+len(payload)
    def segment(kind,flags,n,align):
        return struct.pack('<II6Q',kind,flags,0,BASE,BASE,n,n,align)
    header = struct.pack('<16sHHI3QI6H',b'\x7fELF\x02\x01\x01',2,62,1,entry,64,0,
                         0,64,56,2,0,0,0)
    header += segment(1,5,size,4096)+segment(0x6474e551,6,0,16)
    return header+code+struct.pack('<Q',output_length if mode=='period' else len(payload))+payload


def write(path,blob):
    with path.open('xb') as f:
        f.write(blob)
    path.chmod(0o700)


def choose(data):
    stream = zlib.compress(data,9,-15)
    if zlib.decompress(stream,-15)!=data:
        raise ValueError('bad payload')
    choices = {'literal':image(data,'literal'),'deflate':image(stream)}
    if data:
        sample = data[:512]
        for width in range(1,min(256,len(sample))+1):
            if sample[width:]==sample[:-width] and data[width:]==data[:-width]:
                choices['period']=image(bytes([width-1])+data[:width],'period',len(data))
                break
    winner = min(choices,key=lambda k:len(choices[k]))
    return choices[winner],dict(selected=winner,input_bytes=len(data),
        deflate_payload=len(stream),literal_elf=len(choices['literal']),
        deflate_elf=len(choices['deflate']),period_elf=len(choices['period']) if 'period' in choices else None,output_bytes=len(choices[winner]))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--raw',action='store_true',help='wrap one existing raw DEFLATE stream')
    args=p.parse_args()
    data=args.source.read_bytes()
    if args.raw:
        blob=image(data)
        report=dict(selected='deflate',deflate_payload=len(data),output_bytes=len(blob))
    else:
        blob,report=choose(data)
    write(args.output,blob)
    print(json.dumps(report))
