"""Capture the unmodified raster teacher once for exact range coding."""
import subprocess
from ..split import bench as s


def capture(root, work, pixels):
    src = (root/'single_keep-keys/decoder.cpp').read_text()
    header = src[:src.index('#include "composition.h"')]
    raster = (s.X/'dequant/stream/src/raster.h').read_text()
    raster = raster.replace('if(bit)low=', 'unsigned rec=p+(bit<<24); fwrite(&rec,4,1,stdout); if(bit)low=')
    code = '#include <cstdio>\n#define PACK_FIELDS\n#define putchar(x) ((void)0)\n'
    code += header+'#include <initializer_list>\n'+raster+'''
int main(){
    static unsigned char a[513216];
    if(fread(a,1,sizeof a,stdin)!=sizeof a)return 1;
    raster::run(a,sizeof a,216,nullptr);
}
'''
    (work/'teacher.cpp').write_text(code)
    subprocess.run(['g++','-O3','-I',s.X,'teacher.cpp','-o','teacher'],cwd=work,check=True)
    with (work/'pixels').open('wb') as out:
        subprocess.run([work/'teacher'], input=pixels, stdout=out, check=True)
    s.check((work/'pixels').stat().st_size==32*len(pixels))
