// Compare the actual forecast on stdin with the paired pre-update mixer.
// Reuse the exact Q24 price table and implied-byte reconstruction checks.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#ifdef NDEBUG
#error Assertions required
#endif
struct Stats {
    U n=0, improved=0, harmed=0, fixed=0, broken=0, errors=0;
    U after=0, before=0, saved=0, lost=0;
    void add(unsigned p,unsigned q,unsigned y){
        // Higher assigned mass for the realized bit is always better.
        unsigned a=y?p:32767-p,b=y?q:32767-q;
        ++n;
        improved+=a>b;
        harmed+=a<b;
        errors+=a<16384;
        fixed+=a>=16384 && b<16384;
        broken+=a<16384 && b>=16384;
        after+=loss[a]; before+=loss[b];
        if(a>b) saved+=loss[b]-loss[a];
        if(a<b) lost+=loss[a]-loss[b];
    }
    void print() const {
        for(auto x:{n,improved,harmed,fixed,broken,errors,after,before,saved,lost})
            printf("%llu ",(unsigned long long)x);
        puts("");
    }
};
int main(int argc,char **argv){
    assert(argc==2);
    load();
    for(unsigned i=0;i<32768;i++){
        loss[i]=cost(2*i+1);
        assert(!i || loss[i]<=loss[i-1]);
    }
    auto file=fopen(argv[1],"rb");
    assert(file);
    Stats groups[2]{};
    Coder actual,delayed;
    static uint16_t previous[N];
    unsigned changed=0,peak=0,firstChanged=0;
    U total=0;
    for(unsigned i=0;i<N;i++){
        uint16_t old;
        assert(fread(&old,2,1,file)==1 && old<32768);
        auto t=trace[i];
        if(i<16384){
            unsigned diff=std::max(old,t.p)-std::min(old,t.p);
            if(diff && !firstChanged) firstChanged=i+1;
            changed+=diff!=0;
            peak=std::max(peak,diff);
            total+=diff;
        }
        if(i>=first && implied[(i-first)/8]) continue;
        previous[i]=old;
        actual.add(t.p,t.y);
        delayed.add(old,t.y);
        groups[t.file>=10].add(t.p,old,t.y);
    }
    assert(fgetc(file)==EOF && !ferror(file) && fclose(file)==0);
    printf("%u %u %u %llu\n",firstChanged,changed,peak,(unsigned long long)total);
    actual.finish("actual");
    delayed.finish("delayed");
    const uint8_t tail[4]={};
    Reader a,b;
    a.init("actual",tail);
    b.init("delayed",tail);
    for(unsigned i=0;i<N;i++){
        if(i>=first && implied[(i-first)/8]) continue;
        assert(a.read(trace[i].p)==trace[i].y && b.read(previous[i])==trace[i].y);
    }
    printf("%zu %zu\n",actual.data.size(),delayed.data.size());
    for(auto &s:groups)s.print();
}
