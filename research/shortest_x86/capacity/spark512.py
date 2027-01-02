"""Serial native Linux CPU experiment. ARM and x86 ELF sizes are separate."""
import argparse
import hashlib
import json
import platform
import struct
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]/'core'/'sfx'
ACTIVE = (32,64,128,256,512)
BOOK = '9ffa47cd93bccd732f20e0c304203cfbc1b8a91bedac536e2d8f6051003d9951'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def experiment(data,k,output,smoke=False):
    width = 8 if smoke else 512
    if k not in ACTIVE or len(data)<4:
        raise ValueError('bad experiment')
    arch = platform.machine()
    if arch not in ('x86_64','aarch64') or platform.system()!='Linux':
        raise ValueError('expected Linux x86-64 or AArch64')
    banks = 1+(512-k)//8
    common = ['g++','-std=c++17','-ffp-contract=off','-fno-math-errno',
              '-mcmodel=large','-fno-pic','-fno-pie','-no-pie',
              '-DTRANSFER=0','-DSAT_BLOCK=0','-DAUX_END=0',
              '-DSPARK512',f'-DEXPERT_WIDTH={width}',f'-DPARALLEL={k}',f'-DBANKS={banks}',
              '-DMODE=1','-DRATE64=1','-DDIFFER=12','-DGUIDE=8','-DSTOP=1',
              '-DINITIAL=64','-DSTEER=3.75','-DPHASE_ERRORS=32768',f'-DLENGTH={len(data)}',
              HERE/'spark512.cpp']
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        script = (BASE/'image.ld').read_text().replace('*(.bss*)','*(.bss*) *(.lbss*)')
        if arch=='aarch64':
            script = script.replace('ALIGN(4096)','ALIGN(65536)')
        (work/'image.ld').write_text(script)
        subprocess.run([*common,'-O3','-DENCODE','-o','encode'],cwd=work,check=True)
        start = time.monotonic()
        enc = subprocess.run([work/'encode'],input=data,cwd=work,capture_output=True,check=True)
        encode = time.monotonic()-start
        (work/'payload').write_bytes(enc.stdout)
        subprocess.run([*common,'-Oz','-fno-tree-ter','-nostdlib','-static','-ffreestanding',
                        '-fno-stack-protector','-fno-exceptions','-fno-asynchronous-unwind-tables',
                        '-Wl,--build-id=none,-T,image.ld',BASE/'packet.S','-o','reader'],cwd=work,check=True)
        image = work/'reader'
        buf = bytearray(image.read_bytes())
        # Keep exactly the program headers and their file-backed ranges.
        ph = struct.unpack_from('<Q',buf,32)[0]
        size,count = struct.unpack_from('<HH',buf,54)
        end = ph+size*count
        ram = 0
        for i in range(count):
            typ,flags,offset,_,_,length,mem,_ = struct.unpack_from('<II6Q',buf,ph+i*size)
            if length:
                end = max(end,offset+length)
            if typ==1 and flags&2:
                ram += mem
        if ram < 512*33025*width*4+len(data):
            raise ValueError('incomplete writable segment')
        buf[40:48] = bytes(8)
        buf[58:64] = bytes(6)
        image.write_bytes(buf[:end])
        empty = work/'empty'
        empty.mkdir()
        start = time.monotonic()
        out = subprocess.check_output([image],cwd=empty,env={},stdin=subprocess.DEVNULL)
        decode = time.monotonic()-start
        if out!=data:
            raise ValueError('native standalone mismatch')
        if output:
            output.write_bytes(buf[:end])
            output.chmod(0o700)
        seen = {(x*256+y)%banks for x,y in zip(bytes(2)+data,bytes(1)+data)}
        return dict(visited_banks=len(seen),architecture=arch,active=k,banks=banks,available=512,width=width,
                    n=len(data),input_sha256=sha(data),stream=len(enc.stdout),reader=end-len(enc.stdout),
                    total=end,ram=ram,encode=encode,decode=decode,verified=sha(buf[:end]))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('book1',type=Path)
    parser.add_argument('--smoke',action='store_true',help='test 512 expert routing at width 8 on 32 bytes')
    parser.add_argument('--prefix',type=int)
    parser.add_argument('--active',type=int,choices=ACTIVE,nargs='+',default=ACTIVE)
    parser.add_argument('--directory',type=Path,required=True)
    args = parser.parse_args()
    data = args.book1.read_bytes()
    if sha(data)!=BOOK:
        parser.error('unexpected book1 hash')
    if args.smoke:
        data = data[:32]
    elif args.prefix is not None:
        if not 4<=args.prefix<=len(data):
            parser.error('prefix outside book1')
        data = data[:args.prefix]
    args.directory.mkdir(exist_ok=True,parents=True)
    for k in args.active:
        path = args.directory/f'{platform.machine()}-{len(data)}-{k}-w{8 if args.smoke else 512}'
        result = experiment(data,k,path.with_suffix('.run'),args.smoke)
        path.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result),flush=True)
