// Ablate the dense layer to isolate its learned alignment bias.
// Each cell is updated only after the bit is decoded.
namespace expansion {
static unsigned t, history;
#if PLAN < 37
static float bias[8192], *offset;
#else
// A nested sparse readout over successively coarser aligned word prefixes.
constexpr unsigned stride=PLAN<41 ? 4 : 8;
static float bias[131072][32], *offset[16/stride+1];
#endif
static unsigned forecast(unsigned base){
    unsigned lane=t%16;
#if PLAN < 37
    unsigned op=(history>>(lane+8))&255;
    offset=bias+32*op+lane*2+(base>>14);
    float z=*offset;
#else
    unsigned key=65536+((history>>lane)&65535);
    float z=0;
    for(auto &ptr:offset){
        ptr=&bias[key][lane*2+(base>>14)];
        z+=*ptr;
        key>>=stride;
    }
#endif
    float p=2*base+1, q=65536-p;
    if(z>0)p*=1+z;else q*=1-z;
    unsigned result=unsigned(32768.f*p/(p+q));
    return result<32768 ? result : 32767;
}
static void learn(unsigned y,unsigned pred){
#if PLAN < 37
    *offset+=(float(y)-(2*pred+1)/65536.f)*(1.f/(1u<<(PLAN-29)));
#else
    for(auto ptr:offset)
        *ptr+=(float(y)-(2*pred+1)/65536.f)*(1.f/(1u<<(5+(PLAN-37)%4)));
#endif
    history=history*2+y;
    ++t;
}
}
