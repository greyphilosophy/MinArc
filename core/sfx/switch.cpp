// OCSW v1. Specialize only the framing and storage. Use the same causal
// feature, update, forecast and interval restart code as the native reader.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include "write.h"
using namespace std;
using U=uint32_t; using B=unsigned char; using W=uint64_t;
constexpr U pad=132;
extern "C" const B packet[], packet_end[];

[[noreturn]] static void reject(){
    __asm__ volatile("syscall"::"a"(60L),"D"(2L):"rcx","r11","memory");
    __builtin_unreachable();
}

struct Bits {
    const B *base;
    U bytes, pos=0;
    U get(int count=1){
        U v=0;
        while(count--){
            if(pos/8>=bytes)reject();
            v=v*2+((base[pos/8]>>(7-pos%8))&1);
            ++pos;
        }
        return v;
    }
};
struct AC {
    Bits b;
    U lo,hi,x;
    template<bool decode> U code(U p){
        static_assert(decode);
        if (!p || p==(1u<<30)) return p!=0;
        U mid=lo+(((W(hi)-lo+1)*((1u<<30)-p))>>30);
        bool bit=x>=mid;
        if(bit)lo=mid;else hi=mid-1;
        for(;;){
            if((lo^hi)>>31){
                if(!(lo&0x40000000)||(hi&0x40000000))break;
                lo^=0x40000000;hi^=0x40000000;x^=0x40000000;
            }
            lo*=2;hi=hi*2+1;x=x*2+b.get();
        }
        return bit;
    }
};

#define abs(x) __builtin_abs(x)
#include "../outcome/main.cpp"
#undef abs

#ifdef LEVEL
#include "restore.h"
#if CAUSAL == 5
#include "format.h"
#endif
#endif
static array<B,pad+LENGTH> output;
extern "C" __attribute__((noreturn,force_align_arg_pointer)) void start(){
    initialize();
    cfg.g=packet[0]+256*packet[1];
    for(int j=0;j<4;j++)cfg.delta[j]=int16_t(packet[2+2*j]+256*packet[3+2*j]);
    constexpr U guide=(LENGTH+32767)/32768;
#ifdef GLN_FIXED
    for(U j=0;j<size(cfg.actions);++j)
        cfg.actions[j]=(packet[10+j/4]>>(6-2*(j%4)))&3;
    reader.choice=4;
    reader.width=GLN_FIXED;
    const B* stream=packet+10+guide;
#else
    Bits actions{packet+10,guide};
    for(auto &a:cfg.actions)a=actions.get(2);
    U grid=packet[10+guide];
    if(grid>=size(widths))reject();
#ifdef COMPACT_ALPHA
    if(widths[grid]!=alphabet::spanBytes)reject();
#endif
    reader.choice=4;
    reader.width=widths[grid];
    const B* stream=packet+11+guide;
#endif
#if defined(GLN_GENERATE) && (GLN_CONTEXT & 12)
    make_coefficients();
#endif
    AC ac{{stream,U(uintptr_t(packet_end)-uintptr_t(stream))},0,0,0};
    process<true>(output,ac);
    reader.finish(ac);
#ifdef LEVEL
#if CAUSAL == 5
    formatting::run(output.data()+pad,LENGTH,tile);
#endif
    restore(output.data()+pad);
#else
    emit_bytes(output.data()+pad);
#endif
}

// Freestanding GCC may lower copies and zero initialization to library calls.
extern "C" void *memset(void *dst,int c,size_t n){
    auto p=static_cast<B*>(dst);
    while(n--)*p++=c;
    return dst;
}
extern "C" void *memmove(void *dst,const void *src,size_t n){
    auto p=static_cast<B*>(dst);
    auto q=static_cast<const B*>(src);
    if(uintptr_t(p)>uintptr_t(q)){while(n){--n;p[n]=q[n];}}
    else while(n--)*p++=*q++;
    return dst;
}
extern "C" void *memcpy(void *dst,const void *src,size_t n){return memmove(dst,src,n);}

#ifdef COMPACT_ALPHA
extern "C" const char *find_char(const char *s,int c) asm("strchr");
extern "C" const char *find_char(const char *s,int c){
    while(*s && *s!=c)++s;
    return *s==c?s:nullptr;
}
#endif
