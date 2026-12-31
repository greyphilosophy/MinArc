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
        if (p>32767) std::abort();
        U mid=lo+((uint64_t(hi-lo)*(2*p+1))>>16);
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

// Independent interval decoder for the emitted main streams. The probability
// inputs come from the captured histories. This does not execute an ELF.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

struct Reader {
    uint32_t lo=0, hi=~0u, x=0;
    size_t offset=0;
    std::vector<uint8_t> bytes;
    unsigned take() {
        if (offset/8>=bytes.size()) std::abort();
        size_t bit=offset++;
        return (bytes[bit/8]>>(7-bit%8))&1;
    }
    void init(const char *path,const uint8_t *side) {
        FILE *f=std::fopen(path,"rb");
        if (!f) std::abort();
        for (int c;(c=std::getc(f))!=EOF;) bytes.push_back(c);
        if (std::ferror(f) || std::fclose(f)) std::abort();
        bytes.insert(bytes.end(),side,side+4);
        for (int i=0;i<32;i++) x=2*x+take();
    }
    unsigned read(uint32_t p) {
        const uint32_t span=hi-lo, weight=2*p+1;
        const uint32_t cut=lo+(span/65536)*weight+(span%65536)*weight/65536;
        if (x<lo || x>hi || p>=32768 || cut>=hi) std::abort();
        unsigned y=x<=cut;
        if (y) hi=cut;
        else lo=cut+1;
        for (;;) {
            uint32_t base;
            if (hi<0x80000000u) base=0;
            else if (lo>=0x80000000u) base=0x80000000u;
            else if (lo>=0x40000000u && hi<0xc0000000u) base=0x40000000u;
            else break;
            lo=2*(lo-base);
            hi=2*(hi-base)+1;
            x=2*(x-base)+take();
        }
        return y;
    }
};
