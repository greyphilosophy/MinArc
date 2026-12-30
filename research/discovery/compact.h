// A common training forecast makes all four interval prices independent
// of past selector choices. Mode 4 is only for the fixed control schedule.
namespace compact {
constexpr U one=1u<<30;
constexpr U direct(U h) {
    return __builtin_parity(h&21)+2*__builtin_parity(h&11)+4*__builtin_parity(h&19);
}
constexpr U factored(U h) {
    U v=h^(h>>1), w=h^(h>>4);
    return ((w^(h>>2))&1) | (((v^(h>>3))&1)<<1) | (((w^(h>>1))&1)<<2);
}
constexpr auto makeTable() {
    array<B,32> map{};
    for (U i=0;i<32;++i) map[i]=factored(i);
    return map;
}
static constexpr auto map=makeTable();
template<int key> static inline U getKey(U h) {
    if constexpr(key==0) return direct(h);
    if constexpr(key==1) return factored(h);
    if constexpr(key==2) return map[h&31];
    if constexpr(key==3) {
        B a,b,c;
        asm("testb $21,%b3; setpo %0; testb $11,%b3; setpo %1; testb $19,%b3; setpo %2"
            : "=&q"(a),"=&q"(b),"=q"(c) : "q"(h) : "cc");
        return a+2*b+4*c;
    }
    U out;
    asm("andl $31,%k0; movzbl %c1(,%q0,1),%k0"
        : "=r"(out) : "i"(map.data()),"0"(h) : "cc","memory");
    return out;
}

struct Bin {U expected,observed,n;};
template<int mode,int key> struct Bank {
    static constexpr U pooled=mode&1, reuse=(mode>>1)&1;
    Bin bins[pooled?1024:2048];
    U history;
    Bin *selected;
    U estimate,high;

    void begin(U ref, U k, U adaptive) {
        high=ref>one/2;
        estimate=(min(ref,one-ref)+8192)>>14;
        U bucket=31-__builtin_clz(estimate|1);
        U side=pooled?0:high;
        selected=&bins[(((side*16+bucket)*8+k)*8)+getKey<key>(reuse?adaptive:history)];
    }
    U apply(U q) const {
        U p=min(q,one-q);
        constexpr U prior=32u<<16;
        W z=W(p)*(prior+selected->observed)/(prior+selected->expected);
        z=max<W>(max(1u,p/2),min<W>(z,min(one-1,2*p+1)));
        return q>one/2 ? one-U(z) : U(z);
    }
    void learn(U bit){
        U error=bit^high;
        if constexpr(!reuse) history=2*history+error;
        selected->expected+=estimate;
        selected->observed+=error<<16;
        if(++selected->n==16384){
            selected->expected>>=1; selected->observed>>=1; selected->n>>=1;
        }
    }
};
}
