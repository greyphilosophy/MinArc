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
        const uint32_t cut=lo+(span/8192)*weight+(span%8192)*weight/8192;
        if (x<lo || x>hi || p>=4096 || cut>=hi) std::abort();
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

#ifndef MINARC_CODER_ONLY
int main() {
    uint8_t side[4];
    if (std::fread(side,1,4,stdin)!=4) return 1;
    Reader readers[5];
    const char *files[]={"rh.bin","quarter.bin","half.bin","sk.bin","text.bin"};
    for (int i=0;i<5;i++) readers[i].init(files[i],side);
    uint16_t r[3];
    int previous=0;
    for (int i=0;i<22947440;i++) {
        if (std::fread(r,2,3,stdin)!=3) return 2;
        uint32_t a=r[0]/2, b=r[1];
        uint32_t probs[]={a,(a*3+b)>>2,(a+b)>>1,b,previous<10?b:a};
        for (int j=0;j<5;j++) if (readers[j].read(probs[j])!=r[0]%2) return 3;
        previous=r[2];
    }
    return std::getc(stdin)==EOF ? 0 : 4;
}
#endif
