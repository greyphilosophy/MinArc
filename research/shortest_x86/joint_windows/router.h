// Same integer price as QuantEnvelope. Split the 90-bit dividend into
// quotient and remainder to avoid runtime 128-bit division in the ELF.
namespace clocks {
using L = unsigned long long;
#ifdef SIX_WINDOWS
constexpr unsigned levels=6;
using Mask=L;
#else
constexpr unsigned levels=5;
using Mask=unsigned;
#endif
constexpr unsigned span[levels][4] = {
    {8,16,32,64}, {128,256,512,1024}, {1536,2048,4096,8192},
    {12288,16384,32768,65536}, {131072,196608,233472,327680}
#ifdef SIX_WINDOWS
    ,{1,4,98304,458752}
#endif
};
inline unsigned price(unsigned q){
    L d=16384ull*(2*q+1)+1, unit=1ull<<60;
    unsigned v=0;
    while(2*d <= (1u<<30)){d*=2; ++v;}
    L m=((unit/d)<<30)+((unit%d)<<30)/d;
    for(int i=0;i<24;i++){
        m=(__uint128_t(m)*m)>>60;
        v*=2;
        if(m>=2*unit){m/=2; ++v;}
    }
    return v;
}
struct Router {
    int history[524288];
    long long sums[levels];
    unsigned t, a, b;
    unsigned predict(unsigned pa,unsigned pb,Mask mask){
        a=pa; b=pb;
        unsigned key=0;
        for(unsigned j=0;j<levels;j++)key|=unsigned(sums[j]>0)<<j;
        return (mask>>key)&1 ? b : a;
    }
    void advance(unsigned y,bool skip,unsigned id){
        unsigned inv=y?0:32767;
        int delta=skip?0:int(price(a^inv))-int(price(b^inv));
        for(int j=0;j<levels;j++){
            unsigned w=span[j][(id>>(2*j))&3];
            sums[j]+=delta-history[(t-w)&524287];
        }
        history[t++&524287]=delta;
    }
};
}
