"""Measure the single-bank inheritance reader. Run as a module."""
import fcntl
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time

from ..precision.search import image, X
from ..inheritance.diagnostics import ORDER

FILES = ORDER + ['geo', 'pic']
HERE = Path(__file__).resolve().parent
WRITE = '''
static void send(const void* p, Z n) {
  long written;
  asm volatile("syscall" : "=a"(written) : "a"(1L),"D"(1L),"S"(p),"d"(n)
               : "rcx","r11","memory");
  if (written != (long)n) exit(19);
}
'''
END = '  for (Z i = 0; i < sizeof output;)'
FLAGS = ('-O3', '-ffp-contract=off')


def check(test):
    if not test:
        raise ValueError("split benchmark mismatch")


def setup(w, src):
    w.mkdir()
    for name in ['image.ld','adaptive_expert.h','backoff.h','composition.h',
                 'fork.h','learned.inc','c']:
        shutil.copyfile(src/name, w/name)


def run(w, elf, name):
    path = w/name
    path.write_bytes(elf)
    path.chmod(0o755)
    start = time.monotonic()
    with (w/(name+'.out')).open('wb') as out:
        subprocess.run([path], cwd=w, env={}, stdin=subprocess.DEVNULL,
                       stdout=out, check=True)
    return (w/(name+'.out')).read_bytes(), round(time.monotonic()-start, 3)


def prepare(root, w, raw):
    src = root/'single_keep-keys'
    setup(w, src)
    forecast = root/'single_keep'/'forecast'
    check(hashlib.sha256(forecast.read_bytes()).hexdigest() ==
          'e8df51cb416702dbaa4da22c7b9b2726d2cb6a7217a7ecebad962c3ce1ae3379')
    shutil.copyfile(forecast,w/'forecast')
    code = (src/'decoder.cpp').read_text()
    inner = (src/'image').read_bytes()
    pos = inner.index((src/'main').read_bytes())-42267
    packet = inner[pos:pos+558095]
    check(len(packet)==42267+493002+22826)
    probe = code.replace('class Der{',WRITE+'class Der{').replace(
        '++fnu;\n    if (dst', 'unsigned rowinfo[]={ti,sp,k,r}; send(rowinfo,16);\n++fnu;\n    if (dst')
    data, _ = run(w,image(w,probe,packet,fast=True),'trace')
    check(data[192:]==raw)
    rows = list(struct.iter_unpack('<4I',data[:192]))
    print(rows,flush=True)
    (w/'rows.json').write_text(json.dumps(rows))
    (w/'packet').write_bytes(packet)


def corpus(cal):
    files = {}
    for line in (X.parent/'calgary.sha256').read_text().splitlines():
        sha,name = line.split()
        files[name]=(cal/name).read_bytes()
        check(hashlib.sha256(files[name]).hexdigest()==sha)
    return files


def variant(code, encode):
    code = code.replace('class Der{', WRITE+'''
unsigned ti, forecasts[5031488];
class Der{''').replace('auto bbStart=packet+535269;memcpy(bb,bbStart,4573);',
'''fnu=packet[0];
    auto bbStart=packet+11;
    unsigned side=packet[1]+256*packet[2];
    memcpy(bb,bbStart,side);
    memcpy(&k,packet+3,4); memcpy(&r,packet+7,4);''').replace(
        'cursor=42267','cursor=11+side').replace(
        'for(int i=0;i<5;i++)\nk=k*256+bb[sp++];','').replace(
        'for(auto &row:table){','{auto &row=table[fnu];').replace(
        'output+dst,packet);','output+dst,bbStart);').replace(
        'bbStart+4573+0','bbStart').replace('++fnu; continue;', 'goto done;').replace(
        '++fnu;continue;', 'goto done;').replace('++fnu;\n    if','    if')
    if encode:
        code=code[:code.index('y=0;\nif(predicted')] + '''
y=packet[11+packet[1]+256*packet[2]+ti];
forecasts[ti++]=(b>>1)|(fnu<<16)|(y<<24);
post.learn(y);pru();
''' + code[code.index('c=c*2+y;'):]
    ending = 'send(forecasts,ti*4);' if encode else ''
    return code[:code.index(END)]+'done: '+ending+'''
  send(output+table[fnu][1],table[fnu][0]); exit(0);
}
'''


def compile_readers(root,w):
    src=root/'single_keep-keys'
    for mode in ('encode','decode'):
        dest=w/mode
        setup(dest,src)
        code=variant((src/'decoder.cpp').read_text(),mode=='encode')
        image(dest,code,bytes(16),extra_flags=FLAGS)


def link(w,mode,d,payload):
    (d/'payload').write_bytes(payload)
    subprocess.run(['gcc','-c',w/mode/'packet.S','-o','packet.o'],cwd=d,check=True)
    subprocess.run(['ld','--build-id=none','-T',w/mode/'image.ld',w/mode/'decoder.o',
                    'packet.o','-o','image'],cwd=d,check=True)
    return (d/'image').read_bytes()


def measure(w,files,i):
    check(0<=i<len(FILES))
    name=FILES[i]
    d=w/name
    d.mkdir()
    rows=json.loads((w/'rows.json').read_text())
    packet=(w/'packet').read_bytes()
    side=packet[535269:539842]
    a,sp,k,r=rows[i-1] if 0<i<12 else (0,5,int.from_bytes(side[1:5],'big'),4294967295)
    check(side[0]==0)
    extra=side[sp:rows[i][1]] if i<5 else b''
    header=struct.pack('<BHII',i,len(extra),k,r)+extra
    enc=0
    if i<12:
        with (w/'forecast').open('rb') as f:
            f.seek(a)
            raw=f.read(rows[i][0]-a)
        result,enc=run(d,link(w,'encode',d,header+raw[3::4]),'encode')
        check(result[len(raw):]==files[name])
        check(result[3:len(raw):4]==raw[3::4])
        (d/'cold').write_bytes(result[:len(raw)])
        print(name,'forecast',enc,flush=True)
        (d/'seconds').write_text(str(enc))
        return
    stream=packet[:42267] if i==12 else packet[539842:]
    recover(w,d,name,header,stream,files[name],enc)


def recover(w,d,name,header,stream,expected,enc):
    elf=link(w,'decode',d,header+stream)
    result,elapsed=run(d,elf,'standalone')
    check(result==expected)
    row=dict(main=len(stream),header=len(header),elf=len(elf),
             sha=hashlib.sha256(elf).hexdigest(),encode_seconds=enc,decode_seconds=elapsed)
    (d/'price.json').write_text(json.dumps(row))
    print(name,row,flush=True)


def code_stream(w,d,input_path,i):
    with input_path.open('rb') as src:
        report=subprocess.check_output([w/'charge',str(i)],stdin=src,cwd=d)
    return [list(map(int,line.split())) for line in report.splitlines()]


def joint(w,root):
    subprocess.run(['g++','-O3','-I',w,HERE/'charge.cpp','-o',w/'charge'],check=True)
    rows=code_stream(w,w,w/'forecast',-1)
    check((w/'coded').read_bytes()==(root/'single_keep-keys'/'main').read_bytes())
    check([row[0] for row in rows]==list(range(12)))
    (w/'charges.json').write_text(json.dumps(rows))
    print(rows,flush=True)


def replay(w,files,i):
    check(0<=i<12)
    d=w/FILES[i]
    with (d/'replay.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if (d/'price.json').exists():
            receipt=json.loads((d/'price.json').read_text())
            check((d/'standalone.out').read_bytes()==files[FILES[i]])
            check(hashlib.sha256((d/'standalone').read_bytes()).hexdigest()==receipt['sha'])
            return
        decode(w,files,i)


def decode(w,files,i):
    name=FILES[i]
    d=w/name
    rows=json.loads((w/'rows.json').read_text())
    side=(w/'packet').read_bytes()[535269:539842]
    _,sp,k,r=rows[i-1] if i else (0,5,int.from_bytes(side[1:5],'big'),4294967295)
    extra=side[sp:rows[i][1]] if i<5 else b''
    header=struct.pack('<BHII',i,len(extra),k,r)+extra
    code_stream(w,d,d/'cold',i)
    stream=(d/'coded').read_bytes()+bytes(4)
    recover(w,d,name,header,stream,files[name],float((d/'seconds').read_text()))


if __name__=='__main__':
    root,w,cal=map(lambda s: Path(s).resolve(),sys.argv[1:4])
    files=corpus(cal)
    for step in sys.argv[4:]:
        if step=='prepare':
            prepare(root,w,b''.join(files.values()))
        elif step=='joint':
            joint(w,root)
        elif step.startswith('decode'):
            replay(w,files,int(step[6:]))
        elif step=='compile':
            compile_readers(root,w)
        else:
            measure(w,files,int(step))
