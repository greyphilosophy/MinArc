#include "../../dynamics_interval.h"
#include "fork_fields.h"
#ifdef JUMPS
#include "fork_jump.h"
#endif
static int implied(const uint8_t* b,unsigned off){
#ifdef JUMPS
    int v=entry(b,off);
    if(v>=0)return v;
#endif
    return field(b,off-245639);
}
struct Sample{uint16_t p; uint8_t file,y;};
static Sample trace[18022496];
static uint8_t obj[246814];
constexpr unsigned first=18022496-8*sizeof obj;
int main(){
    uint8_t side[4];
    FILE* f=fopen("wrap","rb");
    if(!f||fread(side,1,4,f)!=4||fread(trace,4,18022496,stdin)!=18022496||getchar()!=EOF)return 1;
    Coder ac;
    unsigned skipped=0;
    for(unsigned n=0;n<18022496;n++){
        Sample s=trace[n];
        int pred=-1;
        if(n>=first){
            if(s.file!=11)return 2;
            unsigned off=(n-first)/8;
            pred=implied(obj,off);
            obj[off]=2*obj[off]+s.y;
        }
        if(pred<0)ac.add(s.p,s.y);
        else {
            if(((pred>>(7-n%8))&1)!=s.y)return 3;
            skipped++;
        }
    }
#ifdef JUMPS
    if(skipped!=96*24+360*16)return 4;
#else
    if(skipped!=96*24)return 4;
#endif
    ac.finish("mapstream");
    Reader rd;
    rd.init("mapstream",side);
    for(unsigned n=0;n<18022496;n++){
        int p=n<first?-1:implied(obj,(n-first)/8);
        unsigned y=p<0?rd.read(trace[n].p):((p>>(7-n%8))&1);
        if(y!=trace[n].y)return 5;
    }
    printf("%zu bytes, %u implied bits\n",ac.data.size(),skipped);
}
