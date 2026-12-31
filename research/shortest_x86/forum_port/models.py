"""Three fixed-point/float adaptations of the winning direct-reader features."""
from ..followers.models import generate as large, once

GATE = """
float cell[4];
static inline float gateHead[256][4];
void project(U prefix){
    if(prefix==1){
        float sum[4]={},total=0;
        for(U j=0;j<256;j++){
            float v=ppm.mass[256+j];
            total+=v;
            for(int r=0;r<4;r++)sum[r]+=((j^(j>>4))>>r)&1?v:-v;
        }
        float last=cell[3];
        for(int r=0;r<4;r++){
            float u=sum[r]/(total+1.e-20f),old=cell[r];
            float g=.5f+.5f*(u+old*.25f),v=u+last*.5f;
            g=g>1?1:g<0?0:g;
            v=v>1?1:v<0?0:v;
            cell[r]=g*old+(1-g)*v;
            last=old;
        }
    }
    for(int r=0;r<4;r++)features[18]+=gateHead[prefix][r]*cell[r];
}
"""


def render(name):
    mask = int(name)
    if mask not in range(4):
        raise ValueError(name)
    src, trie = large('large')
    if mask & 1:
        anchor = 'void consult(U node,U file){'
        src = once(src, anchor, GATE+anchor)
        src = once(src, 'consult(prefix,file);', 'consult(prefix,file);project(prefix);')
        anchor = 'void observe(U y){'
        src = once(src, anchor, anchor+'''
    for(int r=0;r<4;r++)gateHead[bitNode][r]+=.015625f*(float(y)-finalP)*cell[r];''')
    if mask & 2:
        src = once(src, 'Vector state, delta;', 'Vector state, delta; static inline Vector avg[256];')
        src = once(src, 'inner(state,outputs[node])', 'inner(state,avg[node])')
        anchor = '    U c=2*bitNode+y;'
        src = once(src, anchor, '''    for(int r=0;r<WIDTH;r++){
        float &v=avg[bitNode].v[r];
        v+=(outputs[bitNode].v[r]-v)*.0625f;
    }
'''+anchor)
    return src, trie
