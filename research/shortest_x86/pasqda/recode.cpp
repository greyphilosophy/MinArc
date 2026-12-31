// Reprice captured decisions without changing the teacher or updating it twice.
// U32 inclusive interval and E1/E2/E3 renormalization match the pinned reader.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

struct Coder {
    using U = uint32_t;
    static constexpr U half = 1u<<31, quarter = half/2;
    U lo=0, hi=~0u, pending=0;
    unsigned count=0, byte=0;
    std::vector<unsigned char> data;

    void bit(unsigned x) {
        byte=byte*2+x;
        if (++count==8) {
            data.push_back(byte);
            byte=count=0;
        }
    }
    void emit(unsigned x) {
        bit(x);
        while (pending) {bit(x^1); --pending;}
    }
    void add(U p, unsigned y) {
        if (p>4095) std::abort();
        U mid=lo+((uint64_t(hi-lo)*(2*p+1))>>13);
        if (y) hi=mid;
        else lo=mid+1;
        for (;;) {
            if (hi<half) emit(0);
            else if (lo>=half) {emit(1); lo-=half; hi-=half;}
            else if (lo>=quarter && hi<3*quarter) {
                ++pending;
                lo-=quarter; hi-=quarter;
            } else break;
            lo*=2; hi=hi*2+1;
        }
    }
    void finish(const char *name) {
        ++pending;
        emit(lo>=quarter);
        while (count) bit(0);
        FILE *f=std::fopen(name,"wb");
        if (!f || std::fwrite(data.data(),1,data.size(),f)!=data.size() || std::fclose(f))
            std::abort();
    }
};

#ifndef MINARC_CODER_ONLY
int main() {
    Coder coders[5];
    const char *names[]={"rh.bin","quarter.bin","half.bin","sk.bin","text.bin"};
    uint16_t rec[3];
    for (int i=0;i<22947440;++i) {
        if (std::fread(rec,2,3,stdin)!=3 || rec[2]>=14) return 2;
        unsigned p=rec[0]>>1, q=rec[1], y=rec[0]&1;
        // At a file boundary, use the probability already computed by the
        // preceding update. In particular, text mode ends after file nine.
        static bool text=true;
        unsigned preds[]={p,(3*p+q)/4,(p+q)/2,q,text?q:p};
        for (int j=0;j<5;++j) coders[j].add(preds[j],y);
        text=rec[2]<10;
    }
    if (std::getc(stdin)!=EOF) return 3;
    for (int j=0;j<5;++j) coders[j].finish(names[j]);
}
#endif
