// Fixed suffix teacher, independent signed nibble corrections.
// The main coder's implied decisions update history but cost no bits.
#include "fork.h"
#include "../../dynamics_interval.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <string>

using U = uint64_t;
using Wide = __uint128_t;
constexpr unsigned N = 18022496, B = 1u << 17;
struct Row { uint16_t p; uint8_t file, y; };
static_assert(sizeof(Row)==4);
static Row trace[N];
static unsigned char obj[246814], implied[sizeof obj];
constexpr unsigned first = N - 8*sizeof obj;

// Lower fixed-point log2(2^30 / (16384*b+1)). All divisions round down.
// The mantissa is in [2^60,2^61) throughout, even at exact powers of two.
static unsigned cost(unsigned b) {
    assert(b && b < 65536);
    U d = 16384ull*b + 1, unit = 1ull<<60;
    unsigned v = 0;
    while (2*d <= (1u<<30)) { d *= 2; ++v; }
    U m = (Wide(unit)<<30)/d;
    for (unsigned j=0; j<24; ++j) {
        m = Wide(m)*m >> 60;
        v *= 2;
        if (m >= 2*unit) { m /= 2; ++v; }
    }
    return v;
}

static void load() {
    assert(fread(trace,4,N,stdin)==N && getchar()==EOF);
    for (auto t:trace) assert(t.p<32768 && t.y<2);
    unsigned skipped=0;
    for (unsigned j=0;j<sizeof obj;++j) {
        int p=field(obj,j-245639u);
        if (p<0) p=entry(obj,j);
        for (unsigned i=0;i<8;++i) obj[j]=2*obj[j]+trace[first+8*j+i].y;
        if (p>=0) { assert(p==obj[j]); implied[j]=1; skipped+=8; }
    }
    assert(skipped==8064);
}

using Cell = std::array<U,16>;
static Cell cells[B];
static unsigned loss[32768];
static unsigned prices[32768][17];
static unsigned key(unsigned h, unsigned p, unsigned tap=0) {
    return (h ^ (tap ? h>>tap : 0u) ^ (p>>11)) & (B-1);
}

// Optional cross-check with the existing exact arithmetic coder and reader.
// All predictions here are recomputed from the chosen weights.
static size_t replay(unsigned n, int grid, U bound, unsigned only=B, int weight=0) {
    static int weights[B];
    for (unsigned i=0;i<n;++i) {
        auto &c=cells[i];
        weights[i]=only==B ? int(std::min_element(c.begin(),c.end())-c.begin())-8
                           : (i==only ? weight : 0);
    }
    Coder coder;
    Reader reader;
    for (int pass=0;pass<2;++pass) {
        unsigned h=0;
        for (unsigned i=0;i<N;++i) {
            auto t=trace[i];
            int w=weights[key(h,t.p)&(n-1)];
            int p=t.p + w*grid*(std::min<int>(t.p,32767-t.p)/128);
            assert(0<=p && p<=32767);
            h=h*2+t.y;
            if (i>=first && implied[(i-first)/8]) continue;
            if (!pass) coder.add(p,t.y);
            else assert(reader.read(p)==t.y);
        }
        if (!pass) {
            coder.finish("stream");
            const uint8_t tail[4]={};
            reader.init("stream",tail);
        }
    }
    assert(bound <= (U(coder.data.size())<<27));
    return coder.data.size();
}

// k=1: the joint rank costs ceil(log2(15*n)) bits. Only replay
// assignments whose upper saving bound survives both byte alignments.
static void singles(unsigned n, int grid, U base, unsigned target) {
    unsigned bytes=(4+__builtin_ctz(n)+7)/8;
    if (bytes >= target) return;
    U limit=U(target-1-bytes)<<27;
    for (unsigned i=0;i<n;++i) {
        auto &c=cells[i];
        for (int j=0;j<16;++j) {
            U charge=base-c[8]+c[j];
            if (j==8 || charge>limit) continue;
            size_t actual=replay(n,grid,charge,i,j-8);
            fprintf(stderr,"%d %u %u %d %llu %u %zu\n",grid,n,i,j-8,
                    (unsigned long long)charge,bytes,actual);
        }
    }
}

static void collect(int grid, unsigned tap=0, unsigned length=N) {
    // q is confidence assigned to the observed bit. Reverse the sign
    // for zeros by reversing the direction inside the lookup.
    for (int q=0;q<32768;++q) {
        int step=grid*(std::min(q,32767-q)>>7);
        for (int k=-8;k<=8;++k) prices[q][k+8]=loss[q+k*step];
    }
    std::fill_n(cells,B,Cell{});
    unsigned h=0;
    for (unsigned i=0;i<length;++i) {
        auto t=trace[i];
        auto &c=cells[key(h,t.p,tap)];
        h=2*h+t.y;
        if (i>=first && implied[(i-first)/8]) continue;
        if (t.y) {
            for (int j=0;j<16;++j) c[j]+=prices[t.p][j];
        } else {
            for (int j=0;j<16;++j) c[j]+=prices[32767-t.p][16-j];
        }
    }
}

#ifndef MINARC_COLLECT_ONLY
static void scan(int grid, bool audit, unsigned target) {
    collect(grid);
    for (unsigned n=B;n;n/=2) {
        U base=0, best=0;
        std::vector<U> gains;
        for (unsigned i=0;i<n;++i) {
            auto &c=cells[i];
            U m=*std::min_element(c.begin(),c.end());
            base+=c[8]; best+=m;
            gains.push_back(c[8]-m);
        }
        if (audit) {
            auto size=replay(n,grid,best);
            fprintf(stderr,"%d %u %zu %llu\n",grid,n,size,(unsigned long long)best);
        }
        if (target) singles(n,grid,base,target);
        std::sort(gains.rbegin(),gains.rend());
        printf("%d %u %llu %llu",grid,n,(unsigned long long)base,(unsigned long long)best);
        for (auto g:gains) printf(" %llu",(unsigned long long)g);
        puts("");
        for (unsigned i=0;i<n/2;++i)
            for (int j=0;j<16;++j) cells[i][j]+=cells[i+n/2][j];
    }
}

int main(int argc, char **argv) {
    bool audit=argc==2 && std::string(argv[1])=="--audit";
    bool one=argc==3 && std::string(argv[1])=="--single";
    assert(argc==1 || audit || one);
    load();
    for (int q=0;q<32768;++q) loss[q]=cost(2*q+1);
    for (int grid:{1,4,16}) scan(grid,audit,one ? std::stoul(argv[2]) : 0);
    return 0;
}
#endif
