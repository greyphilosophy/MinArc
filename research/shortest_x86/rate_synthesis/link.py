"""Compile the nested MinArc Calgary executable with the partition loader.

Only the trusted host-side prefix encoder is run here. No generated ELF is run.
The caller supplies one private output directory for each build.
"""
import hashlib
import re
import shutil
import struct
import subprocess as sp
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC, REF = ROOT/'src', ROOT/'ref'
FLAGS = ('-std=gnu++17 -Oz -fno-inline-functions-called-once -fno-schedule-insns2 '
         '-fpermissive -fno-strict-aliasing -fno-threadsafe-statics -fwrapv -nostdlib '
         '-ffreestanding -static -fno-stack-protector -fno-asynchronous-unwind-tables '
         '-fno-exceptions -fno-rtti -fno-pie -no-pie').split()

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def replace_one(text, old, new):
    if text.count(old) != 1:
        raise ValueError('ambiguous source substitution: '+old)
    return text.replace(old, new)

def strip(path):
    data = bytearray(path.read_bytes())
    if data[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<Q',data,32)[0]!=64 or struct.unpack_from('<HH',data,54)!=(56,3):
        raise ValueError('unexpected ELF geometry')
    end = max(sum(struct.unpack_from('<Q16xQ',data,72+56*i)) for i in range(3))
    if end < 232 or end > len(data):
        raise ValueError('invalid ELF extent')
    data[40:48] = bytes(8)
    data[58:64] = bytes(6)
    blob = bytes(data[:end])
    path.write_bytes(blob)
    return blob

def filter_bytes(data, undo=False):
    a = bytearray(data)
    i = 0
    while i+4 < len(a):
        if a[i] in (232,233):
            if undo:
                t = int.from_bytes(a[i+1:i+5],'big')
                if 256 <= t < 65536:
                    a[i+1:i+5] = (t-i-5).to_bytes(4,'little',signed=True)
                    i += 4
            else:
                t = i+5+int.from_bytes(a[i+1:i+5],'little',signed=True)
                if 256 <= t < min(65536,len(a)):
                    a[i+1:i+5] = t.to_bytes(4,'big')
                    i += 4
        i += 1
    return bytes(a)

PREFIX_BYTES = 42581


def for_stream(source, main_bytes):
    """Relocate the one side-stream pointer after the arithmetic stream."""
    pointer = f"bbStart=packet+{PREFIX_BYTES + main_bytes};"
    result, count = re.subn(r"bbStart=packet[+][0-9]+;", pointer, source)
    if count != 1:
        raise ValueError("expected one side-stream pointer")
    return result


def build(folder, expert_text, decoder_text, trial_bytes, newer=False):
    """Use the 572820 loader parameters, or 572771 with newer=True.

    The caller selects the C++ model and probability law. Relocate the
    side-stream pointer in the template if the main stream has changed.
    """
    alpha, rate = ('0.05', '9e-11') if newer else ('0.1', '1e-10')
    decoder_text = for_stream(decoder_text, len(trial_bytes))

    d = Path(folder).resolve()
    if d in (ROOT, SRC, REF, ROOT/'newer'):
        raise ValueError('need private build directory')
    d.mkdir(parents=True,exist_ok=True)
    def cmd(*args, data=b''):
        return sp.check_output(args, cwd=d, input=data, timeout=300)
    base = (SRC/'inner').read_bytes()
    if sha(base) != '320c7b9315e8db240eeab689df8a9eb35afae6c41c530c65caf5a8f5484449f7':
        raise ValueError('Calgary source image mismatch')
    packet = base[24744:24744+PREFIX_BYTES] + trial_bytes + base[-23977:]
    (d/'expert.h').write_text(expert_text)
    (d/'decoder.cpp').write_text(decoder_text)
    (d/'payload').write_bytes(packet)
    cmd('g++','-I',SRC,*FLAGS,'-c','decoder.cpp','-o','decoder.o')
    cmd('gcc','-c',SRC/'packet.S','-o','packet.o')
    cmd('ld','--build-id=none','-T',SRC/'image.ld','decoder.o','packet.o','-o','inner')
    inner = strip(d/'inner')
    if not inner.endswith(packet):
        raise ValueError('incorrect inner payload placement')
    front = len(inner) - len(packet)
    length = front + 4800
    tail = inner[length:]
    norm = filter_bytes(inner[:front])
    if filter_bytes(norm,True) != inner[:front]:
        raise ValueError('branch filter collision')
    for source in (SRC/'prefix.c', REF/'screen.c', REF/'masks.inc', REF/'digits'):
        shutil.copyfile(source, d/source.name)
    digits = (d/'digits').read_bytes()
    masks = [int.from_bytes(x,'big') for x in digits.split(b'B')[:-1]]
    if len(masks)!=32 or len(digits)!=100 or digits[-1]!=66:
        raise ValueError('mask encoding')
    cmd('gcc','-O3','-DHOST','-DMIX_PREFIX','-DDISCOVERY_MASK','-ffp-contract=off',
        f'-DLENGTH={length}','screen.c','-o','encode')
    packed = cmd('./encode',data=struct.pack('<3f32Q',.014,float(alpha),float(rate),*masks)+norm+inner[front:length])
    code = (REF/'code.S').read_text()
    code = replace_one(code,'prior: .float 0.016','prior: .float 0.014')
    code = replace_one(code,'alpha: .float 0.12',f'alpha: .float {alpha}')
    code = replace_one(code,'mov edx,558819','mov edx,'+str(len(tail)))
    (d/'code.S').write_text(code)
    (d/'payload').write_bytes(packed+tail)
    cmd('gcc','-nostdlib','-static','-no-pie','-Wl,--build-id=none','-Wl,-T,'+str(REF/'loader.ld'),
        f'-DLENGTH={length}',f'-DFILTER_SIZE={front}',f'-DNDIGITS={len(digits)}',
        f'-DPACKED={len(packed)}',f'-DSPEED={rate}','-DSMALL','code.S','-o','winner.run')
    elf = strip(d/'winner.run')
    if not elf.endswith(digits+packed+tail) or len(tail)-len(trial_bytes)!=61758:
        raise ValueError('incorrect outer payload placement')
    loader = len(elf)-len(packed)-len(tail)
    return dict(main=len(trial_bytes),packed=len(packed),loader=loader,other=61758,total=len(elf),
                front=front,inner=sha(inner),sha=sha(elf),stream=sha(trial_bytes))
