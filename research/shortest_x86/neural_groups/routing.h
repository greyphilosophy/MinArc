// Confidence band zero is always in the first group. The neural model
// observes the original outcomes in their original order, including skips.
struct Routing {
    int error[2]{};
    static unsigned group(unsigned p, unsigned mask) {
        unsigned folded=p<16384?p:32767-p;
        return (mask>>(folded>>12))&1;
    }
    unsigned forecast(unsigned p, unsigned g) const {
        // A signed confidence correction, with headroom at either tail.
        int step=int((long long)(error[g]/131072)*p*(32767-p)/(1LL<<30));
        return p<16384 ? p+step : p-step;
    }
    void observe(unsigned p,unsigned g,unsigned bit) {
        int diff=int(bit*32768)-int(p);
        int e=error[g]+(p<16384?diff:-diff);
        error[g]=e < -536870912 ? -536870912 : e > 536870912 ? 536870912 : e;
    }
};
