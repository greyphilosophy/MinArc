// Shared by the scanner and the standalone reader. Zero-initialized.
// The high vote uses the previous pair, never the current outcome.
struct Router {
    int history[262144];
    long long sums[5];
    unsigned t, a, b, high;
    unsigned key() const {
        unsigned k = high << 5;
        for (unsigned j=0; j<5; ++j) k |= unsigned(sums[j]>0)<<j;
        return k;
    }
    unsigned predict(unsigned pa, unsigned pb, Mask mask) {
        a=pa; b=pb;
        return (mask>>key())&1 ? b : a;
    }
    void update(int delta, unsigned id) {
        for (unsigned j=0; j<5; ++j) {
            unsigned w=span[j][(1742u>>(2*j))&3];
            sums[j]+=delta-history[(t-w)&262143];
        }
        unsigned gap=a>b ? a-b : b-a;
        high=id && gap >= (1u<<((id-1)&15));
        history[t++&262143]=delta;
    }
    void advance(unsigned y, bool skip, unsigned id) {
        unsigned inv=y?0:32767;
        update(skip?0:int(price(a^inv))-int(price(b^inv)),id);
    }
};
