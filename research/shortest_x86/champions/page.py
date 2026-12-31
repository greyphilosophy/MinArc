"""Causal symbol continuation and 128-unit SGD residual on the existing page."""
import json
import subprocess
import sys
from pathlib import Path
from ..sharing import run as r
from .bank import ANCHOR, synthesize

BEFORE = """
#if PAGE & 1
        // Reuse the next pixel following a matching partial glyph.
        struct Symbol { Word tag; int vote; };
        static Symbol glyph[65536];
        Word tag=left&255;
        for(Word row=1;row<=8;row++)
            tag=tag*16777619u+((window(row*stride-4))&255);
        Symbol &sym=glyph[(tag*2654435761u)>>16];
        if(active && sym.tag==tag)sum+=sym.vote;
#endif
#if PAGE & 2
        static float in[128][8],out[128];
        float h[128],inputs[8],residual=0;
        if(active){
            for(int j=0;j<8;j++)inputs[j]=x[j<6?j:Features+j-6]/128.f;
            for(int j=0;j<128;j++){
                float a=0;
                for(int k=0;k<8;k++){
                    a+=inputs[k]*(in[j][k]+(int(((j*8u+k)*2654435761u)>>24)-128)/256.f);
                }
                h[j]=a/(1+__builtin_fabsf(a));
                residual+=out[j]*h[j];
            }
            sum+=int((residual>4?4:residual< -4?-4:residual)*1048576);
        }
#endif
"""
AFTER = """
#if PAGE & 1
        if(active){
            if(sym.tag!=tag)sym={tag,0};
            int u=sym.vote+(bit*65536-p)*4;
            sym.vote=u>2097152?2097152:u< -2097152?-2097152:u;
        }
#endif
#if PAGE & 2
        if(active){
            float step=(bit*65536-p)*(1.f/8388608);
            for(int j=0;j<128;j++){
                float t=1-__builtin_fabsf(h[j]);
                float delta=step*out[j]*t*t;
                out[j]+=step*h[j];
                for(int k=0;k<8;k++)in[j][k]+=delta*inputs[k];
            }
        }
#endif
"""


def model(mask):
    src=(r.X/'dequant/stream/src/raster.h').read_text()
    r.check(mask in range(4))
    return ('#define PAGE '+str(mask)+'\n'+src.replace('        int z=(sum',BEFORE+
            '        int z=(sum').replace('        if(active)patch::learn(bit);',
            AFTER+'        if(active)patch::learn(bit);'))


def bench(w,control,pic):
    t=r.clock()
    w.mkdir()
    r.reader_inputs(w)
    blob=control.read_bytes()
    r.check(r.sha256(blob).hexdigest()==ANCHOR)
    packet=r.handoff(blob)[-(42581+496323+22826):]
    src=r.decoder(w,496323,False)
    (w/'adaptive_expert.h').write_text(synthesize('control'))
    flags=src.split('#include "raster.h"')[0].replace('#include "composition.h"',"")
    digits=min(json.loads((r.X/'shared.json').read_text())['rows'],key=lambda d:d['total'])
    masks=r.parse_masks(bytes.fromhex(digits['digits']))
    raw=pic.read_bytes()
    r.check(len(raw)==513216)
    rows=[]
    for mask in range(4):
        start=r.clock()
        (w/'raster.h').write_text(model(mask))
        (w/'driver.cpp').write_text('#include <cstdio>\n'+flags+'''
#include "raster.h"
static unsigned char page[513216],bytes[1000000];
int main(){
#ifdef PACK_FIELDS
 if(fread(page,1,sizeof page,stdin)!=sizeof page)return 1;
 raster::run(page,sizeof page,216,nullptr);
#else
 if(!fread(bytes,1,sizeof bytes,stdin))return 1;
 raster::run(page,sizeof page,216,bytes);
 fwrite(page,1,sizeof page,stdout);
#endif
}
''')
        row=dict(mask=mask)
        for mode in ('encode','decode'):
            s=r.clock()
            enc=mode=='encode'
            subprocess.run(['g++','-I',r.X,'-O3','-ffp-contract=off','-fwrapv',
                            *(['-DPACK_FIELDS'] if enc else []),'driver.cpp','-o','page'],
                           cwd=w,check=True)
            out=subprocess.check_output([w/'page'],input=raw if enc else coded)
            if enc:
                coded=out
                if not coded.endswith(bytes(4)):
                    coded+=bytes(4)
                print(mask,len(coded),flush=True)
                if not mask:
                    r.check(coded==packet[-18253:])
            else:
                r.check(out==raw)
            row[mode]=r.elapsed(s)
        payload=packet[:-18253]+coded
        inner=r.image(w,src,payload)
        elf,packed,count=r.outer(w,inner,payload[4800:],masks)
        elf=r.compact(elf,masks,count)
        r.check(r.handoff(elf)==inner)
        digest=r.sha256(elf).hexdigest()
        if not mask:
            r.check(digest==ANCHOR)
        row.update(total=len(elf),packed=packed,pic=len(coded),sha=digest,cost=r.elapsed(start))
        rows.append(row)
        print(mask,len(elf),flush=True)
        (w/f'{mask}.run').write_bytes(elf)
        (w/'page.json').write_text(json.dumps(dict(rows=rows,cost=r.elapsed(t)),indent=2)+'\n')


if __name__=='__main__':
    bench(*(Path(x).resolve() for x in sys.argv[1:]))
