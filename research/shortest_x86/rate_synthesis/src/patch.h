// Online Hamming-neighbor search for the fixed 1728 x 2376 page. Each
// record is published only after its target bit becomes available.
namespace patch {
using U=unsigned;
using W=unsigned long;
struct Record {W strip[PATCH_ROWS/4];U prev,y;};
static Record store[4105729];
static U heads[65536],used,key;
static inline U distance(W a){
    W n;
    asm("popcntq %1,%0":"=r"(n):"r"(a));
    return n;
}
template<class Window>
static bool predict(Window window,U stride,U left,U up,U two,int &vote,int &gap){
    key=(left&7)|(((up>>5)&63)<<3)|(((two>>6)&15)<<9);
    vote=gap=0;
    if(!key || key==8191)return false;
    Record &now=store[++used];
    for(U k=0;k<PATCH_ROWS/4;k++){
        W x=0;
        for(U j=1;j<=4;j++)x=x*65536+window((4*k+j)*stride-8);
        now.strip[k]=x;
    }
    U sums[2]={1,1},nearest[2]={128,128};
    now.prev=heads[key];
    U p=now.prev;
    for(U n=0;n<PATCH_CHAIN && p;n++){
        Record &old=store[p];
        p=old.prev;
        U d=0;
        for(U k=0;k<PATCH_ROWS/4;k++){
            W diff=old.strip[k]^now.strip[k];
            d+=distance(diff);
            if(!k)d+=distance(diff&0x1ff01ff01ff01ff0ul);
        }
        U b=old.y;
        if(d<nearest[b])nearest[b]=d;
        if(d/PATCH_UNIT<18)sums[b]+=(1u<<17)>>(d/PATCH_UNIT);
    }
    union Bits {float f;int i;};
    vote=(Bits{float(sums[1])}.i-Bits{float(sums[0])}.i)>>20;
    gap=(int)nearest[0]-(int)nearest[1];
    return true;
}
static void learn(U y){
    store[used].y=y;
    heads[key]=used;
}
}
