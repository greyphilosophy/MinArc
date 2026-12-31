"""Use the reader's known pitch instead of rediscovering it in the raster lane."""
import subprocess as sp
from ..suffix.models import once, r

EXTRA = """
        static Word shape[65536],tile[65536],s,t;
        if(!(i&7)){
            Word j=i/8;
            s=t=0;
            if(j>width){
                Word a=data[j-1],b=data[j-width-1],c=data[j-width];
                Word &u=shape[(a<<8)|(b^c)];
                Word &v=tile[(((b<<24)|(c<<16)|(data[j-width+1]<<8)|a)*2654435761u)>>16];
                s=u;t=v;
                u=v=j+1;
            }
        }
        auto vote=[&](Word j){
            return !j?0:((data[j-1]>>(7-i%8))&1)?64:-64;
        };
        int h=x[Features+2]=vote(s);
        h+=x[Features+3]=vote(t);
        x[Features+4]=h>0?h:0;
"""


def spatial():
    src = (r.X/'dequant/stream/src/raster.h').read_text()
    assert src.count('Features+2') == 4
    src = src.replace('Features+2','Features+5')
    anchor = '        for(int j=Features;j<Features+5;j++)'
    return once(src,anchor,EXTRA+anchor)


def raster(w,cal,enabled):
    src = (w/'reader').read_text().split('#include "composition.h"')[0]
    src = src.replace('PATCH_UNIT 3','PATCH_UNIT 2')
    if enabled:
        (w/'raster.h').write_text(spatial())
    else:
        (w/'raster.h').unlink(missing_ok=True)
    code = '''#include <cstdio>
#include <initializer_list>
#define PACK_FIELDS
#define MINARC_WIDE_RASTER
''' + src + '''
#include "raster.h"
int main(){
    static unsigned char data[513216];
    if(fread(data,1,sizeof data,stdin)!=sizeof data)return 1;
    raster::run(data,sizeof data,216,nullptr);
}
'''
    (w/'spatial.cpp').write_text(code)
    sp.run(['g++','-O3','-fwrapv','-I',r.X,'-I',r.X/'dequant/stream/src',
            w/'spatial.cpp','-o',w/'spatial'],check=True)
    raw = sp.check_output([w/'spatial'],input=(cal/'pic').read_bytes())
    zeros = len(raw) - len(raw.rstrip(b"\x00"))
    return raw + bytes(max(0,4-zeros))


def check_pic(w,cal,packet):
    """Exercise inverse orientation and every predicted bit without the main lane."""
    src = (w/'spatial.cpp').read_text().split('int main()')[0]
    src = src.replace('#define PACK_FIELDS','')
    src += """
int main(){
    static unsigned char data[513216], stream[1048576];
    if(!fread(stream,1,sizeof stream,stdin))return 1;
    raster::run(data,sizeof data,216,stream);
    fwrite(data,1,sizeof data,stdout);
}
"""
    (w/'restore.cpp').write_text(src)
    sp.run(['g++','-O3','-fwrapv','-I',r.X,'-I',r.X/'dequant/stream/src',
            w/'restore.cpp','-o',w/'restore'],check=True)
    r.check(sp.check_output([w/'restore'],input=packet)==(cal/'pic').read_bytes())
