// The reference predictor continues to learn from decoded labels, never
// from the replacement probabilities. Encoder and decoder share this code.
struct Bucket {
    unsigned ones, n;
    unsigned correct(unsigned p, unsigned strength) const {
        // Residual shrinkage towards the observed conditional frequency.
        unsigned q=(4096*ones+2048)/(n+1);
        return (p*(strength-1)+q)/strength;
    }
    void add(unsigned y) {
        if(n==4096){ones/=2; n/=2;}
        ones+=y; ++n;
    }
};

template<int mode> struct Post {
    struct Node { unsigned child[2]; Bucket bucket; };
    static Bucket calibration[8][64], layer[2][256];
    static Node tree[32768];
    unsigned history=0, failures=0, next=1, base=0, node=0;
    Bucket *used[2];

    // Each additional layer consults the output of the preceding one.
    template<int remaining> unsigned refine(unsigned p) {
        if constexpr (!remaining) return p;
        else {
            auto &b=layer[remaining-1][(p>>6)*4+((history>>(remaining-1))&3)];
            used[remaining-1]=&b;
            return refine<remaining-1>(b.n>=64 ? b.correct(p,32) : p);
        }
    }
    unsigned forecast(unsigned p) {
        base=p;
        if constexpr(mode&1) {
            auto &b=calibration[failures][base>>6];
            if(b.n>=32) p=b.correct(p,failures ? 16 : 32);
        }
        if constexpr(mode&2) p=refine<2>(p);
        if constexpr(mode&4) {
            node=0;
            for(unsigned j=0;j<15;++j) {
                unsigned &edge=tree[node].child[(history>>j)&1];
                if(!edge && next<32768 && tree[node].bucket.n>=16) edge=next++;
                if(!edge) break;
                node=edge;
            }
            auto &b=tree[node].bucket;
            if(b.n>=16) p=b.correct(p,64);
        }
        return p;
    }
    void learn(unsigned y) {
        if constexpr(mode&1) {
            calibration[failures][base>>6].add(y);
            failures=(failures*2+((y?4095-base:base)>1819))&7;
        }
        if constexpr(mode&2) for(auto b:used) b->add(y);
        if constexpr(mode&4) tree[node].bucket.add(y);
        history=history*2+y;
    }
};
template<int M> Bucket Post<M>::calibration[8][64];
template<int M> Bucket Post<M>::layer[2][256];
template<int M> typename Post<M>::Node Post<M>::tree[32768];
template<> struct Post<0> {
    int forecast(int p){return p;}
    void learn(int){}
};
