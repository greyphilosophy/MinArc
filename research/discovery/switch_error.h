// Causal post-processing of the chosen 30-bit forecast. Keep OCSW's
// underlying mixer, match and predictor-switch histories unchanged.
#ifdef SEARCH_CALIBRATION
static U discoveryPrior, discoveryLimit;
#else
#ifndef DISCOVERY_PRIOR
#define DISCOVERY_PRIOR 16
#define DISCOVERY_LIMIT 4096
#endif
static constexpr U discoveryPrior=DISCOVERY_PRIOR, discoveryLimit=DISCOVERY_LIMIT;
#endif
struct Correction {
    static constexpr U one=1u<<30;
    struct Bin { U expected, misses, visits; };
    struct Stage {
        Bin bins[2*16*8*8];
        Bin* selected;
        U history, high, expected;

        U predict(U q, U pos, U a, U b, U c) {
            high=q>one/2;
            U p=high ? one-q : q;
            expected=(p+8192)>>14;
            U bucket=31-__builtin_clz(expected|1);
            U key=__builtin_parity(a&history)+2*__builtin_parity(b&history)
                 +4*__builtin_parity(c&history);
            selected=&bins[(((high*16+bucket)*8+(pos&7))*8)+key];
            U prior=discoveryPrior*65536;
            U z=U(min<W>(one-1,W(p)*(prior+selected->misses)/(prior+selected->expected)));
            z=clamp(z,max(1u,p/2),min(one-1,2*p+1));
            return high ? one-z : z;
        }
        void learn(U bit) {
            U miss=bit^high;
            history=history*2+miss;
            Bin& r=*selected;
            r.expected+=expected;
            r.misses+=miss<<16;
            if(++r.visits==discoveryLimit){
                r.visits>>=1; r.expected>>=1; r.misses>>=1;
            }
        }
    };
#ifdef DISCOVERY_MASK
    static constexpr U a=DISCOVERY_MASK,b=DISCOVERY_SECOND,c=DISCOVERY_THIRD;
    static constexpr int depth=DISCOVERY_DEPTH;
#else
    U a,b,c;
    int depth;
#endif
    Stage stages[2];
    U pos;
    U predict(U q) {
        for(int j=0;j<depth;++j) q=stages[j].predict(q,pos,a,b,c);
        ++pos;
        return q;
    }
    void learn(U bit) {
        for(int j=0;j<depth;++j) stages[j].learn(bit);
    }
};
