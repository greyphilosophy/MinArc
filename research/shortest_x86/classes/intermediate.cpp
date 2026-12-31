// The input is a digest-pinned forecast trace and its matching arithmetic stream.
// Recover the canonical event bytes in order, including omitted obj2 operands.
#include "../curvature/seed/interval.h"
#include "../curvature/seed/fork_fields.h"
#include "../curvature/seed/fork_jump.h"

struct Event { uint16_t p; uint8_t file, bit; };
static_assert(sizeof(Event)==4);
static constexpr unsigned N=18022496;
static uint8_t obj[246814];
static Event events[N];

int main(int argc,char **argv) {
    if(argc!=2 || fread(events,4,N,stdin)!=N || getchar()!=EOF)return 1;
    const bool omit=argv[1][0]=='1';
    uint8_t side[4];
    FILE *f=fopen("side","rb");
    if(!f || fread(side,1,4,f)!=4 || fclose(f))return 2;
    Reader rd;
    rd.init("main",side);
    Coder ac;
    unsigned skipped=0;
    constexpr unsigned first=N-8*sizeof obj;
    for(unsigned n=0;n<N;n++) {
        const Event &e=events[n];
        if(e.p>32767 || e.file>11 || e.bit>1)return 3;
        int inferred=-1;
        if(n>=first && omit) {
            if(e.file!=11)return 4;
            unsigned at=(n-first)/8;
            inferred=field(obj,at-245639);
            if(inferred<0)inferred=entry(obj,at);
        }
        unsigned bit;
        if(inferred<0) {
            bit=rd.read(e.p);
            ac.add(e.p,bit);
        } else {
            bit=(inferred>>(7-n%8))&1;
            ++skipped;
        }
        if(bit!=e.bit)return 5;
        if(n>=first) {
            auto &v=obj[(n-first)/8];
            v=2*v+bit;
        }
    }
    if(skipped!=(omit?8064u:0u))return 6;
    ac.finish("roundtrip");
    printf("%u\n",skipped);
}
