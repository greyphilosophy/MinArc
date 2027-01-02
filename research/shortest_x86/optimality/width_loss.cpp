// Use the same implicit object decisions as the arithmetic round trip.
#define MINARC_COLLECT_ONLY
#include "quant/envelope.cpp"
#ifdef NDEBUG
#error Width accounting requires checks
#endif

int main(int argc,char **argv){
    assert(argc==3);
    load();
    FILE *table=std::fopen(argv[1],"rb"), *control=std::fopen(argv[2],"rb");
    static uint32_t q24[32768];
    assert(table && control && fread(q24,4,32768,table)==32768);
    uint64_t costs[12]={}, better=0, worse=0, gain=0, harm=0;
    for(unsigned i=0;i<N;i++){
        Row b;
        auto t=trace[i];
        assert(fread(&b,sizeof b,1,control)==1 && b.file==t.file && b.y==t.y && b.p<32768);
        if(i>=first && implied[(i-first)/8])continue;
        unsigned a=q24[t.y?t.p:32767-t.p], ref=q24[t.y?b.p:32767-b.p];
        costs[t.file]+=a;
        if(a<ref){++better;gain+=ref-a;}
        if(a>ref){++worse;harm+=a-ref;}
    }
    assert(getc(control)==EOF);
    for(auto x:costs)std::printf("%llu ",(unsigned long long)x);
    for(auto x:{better,worse,gain,harm})std::printf("%llu ",(unsigned long long)x);
    std::puts("");
}
