// Adaptive binary errors. Both sides derive the prediction from decoded bytes.
#include "codec.h"

struct Counts {
    U tag=0;
    uint16_t n[2]{};
    void add(U bit) {
        if (++n[bit] == 4096) {
            for (auto &v : n) v = (v+1)/2;
        }
    }
};

constexpr U one = 1u<<30;
constexpr int orders[] = {0,1,2,3,4,5,6,8,12,16};
constexpr int levels = size(orders);

// Two confidence buckets per power of two. p is strictly positive.
U confidence(U p) {
    int exponent = 31-__builtin_clz(p);
    return 2*exponent + ((p >> max(0, exponent-1)) & 1);
}

// Eight pseudo-observations at the preceding estimate.
U adjust(U p, const Counts &c) {
    W numerator = W(c.n[1])*one + W(8)*p;
    return clamp(U(numerator/(8+c.n[0]+c.n[1])),1u,one-1);
}

template<bool decode> void process(U length, bool calibrated = true) {
    vector<B> input(istreambuf_iterator<char>(cin), {});
    AC coder;
    if constexpr (decode) {
        coder.b.v = move(input);
        coder.x = coder.b.get(32);
    } else if (input.size() != length) throw runtime_error("length mismatch");
    vector<B> data(length);
    U capacity = 1u<<16;
    while (capacity < length*32 && capacity < (1u<<24)) capacity *= 2;
    vector<Counts> table(capacity);
    Counts calibration[8][64][32]{};
    Counts depth[12][64][4]{};
    U recent=0;
    for (U i=0; i<length; ++i) {
        U hashes[levels], hash=0;
        int active=0, used=0;
        for (int order : orders) {
            if (U(order)>i) break;
            while (used<order) hash = hash*257 + data[i-(++used)] + 1;
            hashes[active++] = hash + U(order)*0x9e3779b9u;
        }
        U prefix=1;
        for (int bit=7; bit>=0; --bit) {
            Counts *contexts[levels];
            U p=one/2, deepest=0;
            for (int j=0;j<active;++j) {
                U key=hashes[j]*257 + prefix;
                key ^= key>>16;
                key *= 0x7feb352du;
                key ^= key>>15;
                auto &c=table[key & (capacity-1)];
                if (c.tag!=key) c=Counts{key,{0,0}};
                contexts[j]=&c;
                U z=c.n[0], o=c.n[1];
                if (!z && !o) continue;
                deepest=j+1;
                // Interpolate longer histories with the shorter estimate.
                U prior = (z && o) ? 4 : 1;
                p = (W(o)*3*one + W(prior)*p)/(3*(z+o)+prior);
            }
            p=clamp(p, 1u, one-1);
            U prediction=p>one/2;
            U errorP=prediction ? one-p : p;
            U bucket=confidence(errorP);
            Counts &group=calibration[bit][bucket][recent];
            Counts &other=depth[deepest][bucket][recent&3];
            if (calibrated) errorP=adjust(adjust(errorP, group), other);
            U actual=0;
            if constexpr (!decode) actual=(input[i]>>bit)&1;
            U error=coder.code<decode>(errorP, actual^prediction);
            U value=prediction^error;
            group.add(error);
            other.add(error);
            recent=(recent*2+error)&31;
            for (int j=active-1;j>=0;--j) {
                contexts[j]->add(value);
            }
            prefix=2*prefix+value;
        }
        data[i]=B(prefix);
    }
    if constexpr (decode) coder.check_end();
    else coder.finish();
    auto &result = decode ? data : coder.b.v;
    cout.write(reinterpret_cast<const char*>(result.data()), result.size());
}

int main(int argc, char **argv) try {
    if (argc!=3) return 2;
    auto n=stoul(argv[2]);
    if (!n || n>block) return 2;
    if (string(argv[1])=="decode") process<true>(n);
    else if (string(argv[1])=="encode") process<false>(n);
    // Size ablation only. These streams are never emitted by the archive CLI.
    else if (string(argv[1])=="baseline") process<false>(n,false);
    else return 2;
    return cout ? 0 : 1;
} catch (const exception &e) {
    cerr<<e.what()<<'\n';
    return 1;
}
