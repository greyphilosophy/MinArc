// Full Calgary stdout executable. Independent main, partition and page streams.
#include <initializer_list>
#ifdef ENCODE
#include <cstdio>
#define PACK_FIELDS
#endif
using B=unsigned char;
using U=unsigned;
constexpr U N=3141622,G=1490888,O=1970397,P=2374075,NG=102400,NO=21504,NP=513216;
constexpr U other=N-NG-NO-NP;
static B output[N],rest[other],pairbuf[NG+NO];
namespace mainstream {
#include "../../core/sfx/model.h"
}
namespace joined {
#include "../../core/sfx/model.h"
}
namespace isolated {
#include "../../core/sfx/model.h"
}
#ifdef VOTE
// PR 56 mode 17. Same causal 8-row vote and integer log as image_patch.h,
// using a flat bounded ring per key instead of dynamic C++ allocation.
#define PATCH_ROWS 8
namespace patch {
struct Record {unsigned long a,b;};
struct Bucket {Record rows[256];B labels[256];U size,next;};
static Bucket buckets[8192],*current;
static Record pending;
static int lg(U n){
    int k=31-__builtin_clz(n);
    return 8*k+int((8ul*n)>>k)-8;
}
template<class W> bool predict(W window,U stride,U left,U up,U two,int &vote,int &gap){
    U key=(left&7)|(((up>>5)&63)<<3)|(((two>>6)&15)<<9);
    vote=gap=0;
    if(!key||key==8191)return false;
    current=buckets+key;
    pending={};
    for(U j=1;j<=4;j++){
        pending.a=(pending.a<<16)|window(j*stride-8);
        pending.b=(pending.b<<16)|window((j+4)*stride-8);
    }
    U sums[2]={1,1};
    int near[2]={128,128};
    for(U j=0;j<current->size;j++){
        auto a=pending.a^current->rows[j].a;
        auto b=pending.b^current->rows[j].b;
        int d=__builtin_popcountl(a)+__builtin_popcountl(b)+__builtin_popcountl(a&0x1ff01ff01ff01ff0ul);
        U y=current->labels[j];
        if(d<near[y])near[y]=d;
        if(d<54)sums[y]+=(1u<<17)>>(d/3);
    }
    vote=lg(sums[1])-lg(sums[0]);gap=near[0]-near[1];
    return true;
}
void learn(U y){
    U j=current->next;
    current->rows[j]=pending;current->labels[j]=y;
    if(current->size<256)++current->size;
    current->next=(j+1)&255;
}
}
#endif
#define MINARC_WIDE_RASTER
#define MINARC_MULTISCALE
#include "../../core/sfx/raster.h"

static void fixed(const B *packet){
    U j=0;
    for(U x=0;x<N;x++)if(x-G>=NG&&x-O>=NO&&x-P>=NP){
#ifdef ENCODE
        rest[j++]=output[x];
#else
        if(!j)mainstream::model(rest,other,packet,65535,0);
        output[x]=rest[j++];
#endif
    }
#ifdef ENCODE
    mainstream::model(rest,other,packet,65535,0);
#endif
}

static void pair(const B *cfg,const B *data,U split){
    U mode=cfg[0],stride=cfg[4]+256*cfg[5],width=cfg[6]+256*cfg[7],mask=cfg[1]?65535:255;
    auto selected=[=](U j){
        if(mode==1)return j%12432%5576<200 && (j>>8)!=384;
        return mode==2 && j%stride<width;
    };
    U size=0;
    for(U j=0;j<NG;j++)size+=selected(j);
    auto lag=[=](U j){return mode==1?(j<4728?200u:328u):width;};
#ifdef ENCODE
    for(U j=0;j<NO;j++)pairbuf[j]=output[O+j];
    U a=NO,b=NO+size;
    for(U j=0;j<NG;j++)pairbuf[selected(j)?a++:b++]=output[G+j];
    if(cfg[2])for(U j=size;j--;)
        if(j>=lag(j))pairbuf[NO+j]-=pairbuf[NO+j-lag(j)];
#else
    U a=NO,b=NO+size;
#endif
    U n=cfg[3]?NO+size:NO;
#ifdef ENCODE
    if(!split)joined::model(pairbuf,n,data,mask,0);
    else isolated::model(pairbuf+n,NO+NG-n,data,mask,0);
#else
    joined::model(pairbuf,n,data,mask,0);
    isolated::model(pairbuf+n,NO+NG-n,data+split,mask,0);
    if(cfg[2])for(U j=0;j<size;j++)
        if(j>=lag(j))pairbuf[NO+j]+=pairbuf[NO+j-lag(j)];
    for(U j=0;j<NO;j++)output[O+j]=pairbuf[j];
    for(U j=0;j<NG;j++)output[G+j]=pairbuf[selected(j)?a++:b++];
#endif
}
#ifdef ENCODE
int main(int argc,char**argv){
    if(argc!=2||fread(output,1,N,stdin)!=N)return 1;
    B cfg[8];
    if(argv[1][0]=='f')fixed(nullptr);
    else if(argv[1][0]=='p')raster::run(output+P,NP,216,nullptr);
    else if(fread(cfg,1,8,stdin)!=8)return 2;
    else pair(cfg,nullptr,argv[1][0]=='b');
}
#else
#define LENGTH 3141622
#include "../../core/sfx/write.h"
extern "C" const B packet[];
static U get(const B *p){return p[0]+(p[1]<<8)+(p[2]<<16);}
extern "C" __attribute__((noreturn,force_align_arg_pointer)) void start(){
    const B *q=packet+17;
    fixed(q);
    q+=get(packet+8);
    pair(packet,q,get(packet+11));
    raster::run(output+P,NP,216,q+get(packet+11)+get(packet+14));
    emit_bytes(output);
}
#endif
