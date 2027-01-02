"""Replay split cold neural forecasts, then run each complete ELF."""
import json
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from ..split import bench as s

HERE = Path(__file__).resolve().parent


def edit(text, old, new):
    s.check(text.count(old) == 1)
    return text.replace(old, new)


def build(root, out, active):
    src = root/'single_keep-keys'
    s.setup(out, src)
    code = s.variant((src/'decoder.cpp').read_text(), False)
    charge = (s.HERE/'charge.cpp').read_text()
    raster = (s.X/'dequant/stream/src/raster.h').read_text()
    prefix = ''
    if active:
        prefix = (HERE/'field.h').read_text()
        code = edit(code, 'post.forecast(pr)*2', 'adjust(post.forecast(pr),32768)*2')
        code = edit(code, 'post.learn(y);pru();', 'observe(y);post.learn(y);pru();')
        charge = edit(charge, 'static int prefix=8;', '''
        t.p=adjust(t.p,32768);
        observe(t.y);
        static int prefix=8;''')
        raster = edit(raster, 'Word mid=', 'unsigned mixed=adjust(p,65536); Word mid=')
        raster = edit(raster, '65536-p))>>16', '65536-mixed))>>16')
        raster = edit(raster, 'if(bit)low=', 'observe(bit); if(bit)low=')
        (out/'raster.h').write_text(raster)
    s.image(out, prefix+code, bytes(16), extra_flags=s.FLAGS)
    pack = '#include <cstdio>\n#define PACK_FIELDS\n'+prefix
    pack += code[code.index('#define LAW'):code.index('#include "composition.h"')]
    pack += '#include <initializer_list>\n'+raster+'''
int main(){
    static unsigned char a[513216];
    if(fread(a,1,sizeof a,stdin)!=sizeof a)return 1;
    raster::run(a,sizeof a,216,nullptr);
}
'''
    for name, source in [('pack',pack), ('charge',prefix+charge)]:
        (out/(name+'.cpp')).write_text(source)
        subprocess.run(['g++','-O3','-I',s.X,'-I',s.HERE,name+'.cpp','-o',name],
                       cwd=out,check=True)


def measure(cache, out, files, i):
    name = s.FILES[i]
    d = out/name
    d.mkdir()
    old = cache/name
    payload = (old/'payload').read_bytes()
    header = payload[:11+int.from_bytes(payload[1:3],'little')]
    s.check(header[0] == i)
    if i == 13 and out.name == 'control':
        stream = payload[len(header):]
    elif i == 13:
        stream = subprocess.check_output([out/'pack'],input=files[name])
    else:
        s.code_stream(out,d,old/'cold',i)
        stream = (d/'coded').read_bytes()+bytes(4)
    elf = s.link(out.parent,out.name,d,header+stream)
    result, seconds = s.run(d,elf,'standalone')
    s.check(result == files[name])
    row = dict(file=name, mode=out.name, header=len(header), stream=len(stream),
               reader=len(elf)-len(header)-len(stream), total=len(elf),
               sha256=s.hashlib.sha256(elf).hexdigest(), decode_seconds=seconds)
    print(json.dumps(row),flush=True)
    return row


if __name__ == '__main__':
    root, cache, cal, work = [Path(x).resolve() for x in sys.argv[1:]]
    files = s.corpus(cal)
    work.mkdir()
    with ThreadPoolExecutor(4) as pool:
        jobs = []
        for mode in ('control','field'):
            out = work/mode
            build(root,out,mode=='field')
            jobs.extend(pool.submit(measure,cache,out,files,i) for i in (13,11,0))
        rows = [job.result() for job in jobs]
    from .audit import certify
    (work/"Prices.lean").write_text(certify(rows))
    (work/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
