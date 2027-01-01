// The candidate labels are rounded counts on the coarsest grid that
// distinguishes both possible continuations of the already known prefix.
struct Window {
    unsigned history;
    static unsigned denominator(unsigned n,unsigned k){
        unsigned d=1;
        while((k*d+n/2)/n==((k+1)*d+n/2)/n)++d;
        return d;
    }
    unsigned key(unsigned n) const {
        unsigned k=history&((1u<<(n-1))-1);
#if defined(__aarch64__)
        k=__builtin_popcount(k);
#else
        asm("popcnt %0,%0":"+r"(k));
#endif
        return denominator(n,k);
    }
    void observe(unsigned y){history=history*2+y;}
};
struct Bias:Window {
    int weight[33];
    int *cell;
    unsigned base;
    unsigned forecast(unsigned p,unsigned n){
        base=p;
        cell=weight+key(n);
        // Adjust odds with a bounded integer correction that vanishes at
        // the tails. The teacher continues to see the original outcome.
        int w=*cell/256;
        int q=int(p)+int((long long)w*p*(32767-p)/(1ll<<30));
        return q;
    }
    void update(unsigned y){
        int v=*cell+(int(y*32768)-int(base))/32;
        *cell=v < -1048576 ? -1048576 : v > 1048576 ? 1048576 : v;
        observe(y);
    }
};
