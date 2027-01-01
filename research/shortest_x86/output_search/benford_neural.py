"""Apply the same recursive prior to the posterior vocabulary model."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from ..word_retention.models import generate as posterior, once
from ..suffix import bench

HERE = Path(__file__).resolve().parent
PIN = 'c04595d18cec95dfbb77f2649afa30270683cee1fd6f7d67bf815c868e2fd74e'

# Preserve the 15-bit forecast. Only the auxiliary mixture uses 12-bit weights.
STATE = """
static U bf_prefix, bf_k, bf_prev, bf_last;
static U predict15(U v){
    if (!bf_prefix) { bf_prefix=1; bf_k=7; }
    U p=1+(v*4094u)/32767u;
    bf_last=bf_predict(p,bf_prefix,bf_k,bf_prev);
    int r=(int)v+8*((int)bf_last-(int)p);
    return r<0?0:r>32767?32767:r;
}
static void learn15(U y){
    bf_update(bf_prefix,bf_k,bf_prev,y,bf_last);
    bf_prefix=2*bf_prefix+y;
    if(bf_k) --bf_k;
    else { bf_prev=bf_prefix-256; bf_prefix=1; bf_k=7; }
}
"""


def header(mode):
    b,x,l = mode
    if b not in (0,*range(2,257)) or x not in (0,1) or l not in (0,1):
        raise ValueError(mode)
    return (f'#define BENFORD {b}\n#define BF_XOR {x}\n#define BF_LEARN {l}\n'
            +'namespace bf { using U=unsigned;\n'
            +(HERE/'benford.h').read_text().replace('uint64_t','unsigned long long')
            +STATE+'}\n')


def generate(mode):
    src,trie = posterior('posterior')
    src = once(src,'return v>32767?32767:v;', 'return bf::predict15(v>32767?32767:v);')
    src = once(src,'void learn(U y){for','void learn(U y){bf::learn15(y);for')
    return header(mode)+src,trie


def replay(out, forecast, mode, correction=header):
    src = correction(mode)+"""
#include <cstdio>
int main(){
    unsigned v;
    while(fread(&v,4,1,stdin)==1){
        auto p=bf::predict15(v&65535);
        bf::learn15(v>>24);
        v=(v&0xffff0000u)|p;
        if(fwrite(&v,4,1,stdout)!=1)return 1;
    }
    return ferror(stdin);
}
"""
    exe = out/'correct'
    subprocess.run(['g++','-O3','-x','c++','-','-o',exe],input=src.encode(),check=True)
    with forecast.open('rb') as f:
        result = subprocess.check_output([exe],stdin=f)
    if len(result)!=4*18022496:
        raise ValueError('truncated trace')
    return result


def measure(out, forecast, modes, incumbent, *, render=generate, correction=header,
            clocks=False):
    start=bench.r.clock()
    if clocks:
        from ..association.models import generate as association
        pin='27f88b86e981ed164720d49aaf0d352e69457f38a1e51d94bd36566d7c7a3527'
        expected='6ff2e61769eaaad7994e33b45317cc351483ea3e6aaa0ff0d94305070b3177d8'
        old_main=493552
        control=association('clocks')
    else:
        pin=PIN
        expected='0d72f4026c87c51882679145947c9535ca1a2ef82acf39600f367af0310e0918'
        old_main=493602
        control=posterior('posterior')
    if sha256(forecast.read_bytes()).hexdigest()!=pin:
        raise ValueError('expected pinned neural forecast')
    out.mkdir()
    blob=incumbent.read_bytes()
    if sha256(blob).hexdigest()!=expected:
        raise ValueError('expected pinned neural ELF')
    packet=bench.r.handoff(blob)[-(42267+old_main+22826):]
    header_text=bench.configure(out,bench.audit.read('descent')['winner'],bench.audit.read('pool')['params'],64)
    (out/'composition.h').write_text(header_text)
    (out/'side').write_bytes(packet[-22826:-18253])
    subprocess.run(['g++','-O3','-I',out,HERE.parent/'precision/trace.cpp','-o',out/'trace'],check=True)
    rows=[]
    for m in [None]+modes:
        data=forecast.read_bytes() if m is None else replay(out,forecast,m,correction)
        subprocess.run([out/'trace','0','8'],input=data,cwd=out,check=True,stdout=subprocess.DEVNULL)
        rows.append(dict(mode=m,main=(out/'main').stat().st_size,forecast=sha256(data).hexdigest()))
        src,trie=control if m is None else render(m)
        (out/'backoff.h').write_text(trie)
        rows[-1]['images']=[]
        for columns in (False,True):
            elf,row=bench.link(out,packet,columns,src,old_main=old_main)
            if m is None and columns==clocks and elf!=blob:
                raise ValueError('control mismatch')
            rows[-1]['images'].append(row)
            (out/(row['sha']+'.run')).write_bytes(elf)
        rows[-1]['cumulative']=bench.r.elapsed(start)
        (out/'neural.json').write_text(json.dumps(rows,indent=2)+'\n')
    return rows


if __name__=='__main__':
    out,forecast,report=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    modes=[tuple(r['mode']) for r in json.loads(report.read_text())['rows'][1:]]
    measure(out,forecast,modes,Path(sys.argv[4]))
