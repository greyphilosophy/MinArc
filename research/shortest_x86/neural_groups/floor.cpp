// A conservative integer lower bound for every permutation and every
// partition into independent inclusive 32-bit arithmetic streams.
#include "events.h"
int main(){
    load();
    uint64_t v=1ull<<31;
    unsigned e=31, n=0;
    for(int i=0;i<N;i++){
        if(i>=first && implied[(i-first)/8]) continue;
        Row t=trace[i];
        assert(t.p<32768 && t.y<=1);
        unsigned m=t.y ? 2*t.p+1 : 65535-2*t.p;
        // width after a split <= oldWidth * (m/65536 + 1/2^30)
        uint64_t u=uint64_t(m)*16384+1, product=v*u;
        unsigned drop=std::max(0,32-__builtin_clzll(product));
        assert(drop<=30);
        v=(product+((1ull<<drop)-1))>>drop;
        assert(v<=(1ull<<32) && product<=(v<<drop));
        e+=30-drop;
        ++n;
    }
    assert(n==18014432 && e>=32);
    printf("%u %llu %u %u\n",n,(unsigned long long)v,e,(e-32+7)/8);
}
