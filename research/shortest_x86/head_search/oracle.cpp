// Relaxation only. The outcome is visible to this selector, never to a decoder.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#ifdef NDEBUG
#error Trace validation requires assertions
#endif
static Row other[N];

int main(int argc,char **argv) {
    assert(argc>1);
    load(); // main's single-bank forecast on stdin, including implied obj2
    for(unsigned p=0;p<32768;p++) loss[p]=cost(2*p+1);
    for(unsigned p=1;p<32768;p++) assert(loss[p]<=loss[p-1]);
    auto good=[](Row t){return t.y?t.p:32767-t.p;};
    for(int j=0;j<argc;j++){
        unsigned changed=0, coded=0;
        if(j){
            FILE *f=fopen(argv[j],"rb");
            assert(f && fread(other,4,N,f)==N && getc(f)==EOF);
            fclose(f);
        }
        Coder ac, original;
        U total=0;
        for(unsigned i=0;i<N;i++){
            Row &t=trace[i];
            if(j) assert(other[i].p<32768 && other[i].file==t.file && other[i].y==t.y);
            if(i>=first && implied[(i-first)/8])continue;
            const Row raw=j?other[i]:t;
            original.add(raw.p,raw.y);
            if(j && loss[good(other[i])]<loss[good(t)]){
                t=other[i];
                changed++;
            }
            total+=loss[good(t)];
            ac.add(t.p,t.y);
            coded++;
        }
        assert(coded==18014432);
        original.finish("source.main");
        ac.finish("oracle.main");
        Reader rd;
        const uint8_t tail[4]={};
        rd.init("oracle.main",tail);
        for(unsigned i=0;i<N;i++){
            if(i>=first && implied[(i-first)/8])continue;
            assert(rd.read(trace[i].p)==trace[i].y);
        }
        if(argc==12) fprintf(stderr,"%zu\n",original.data.size());
        assert(total<=U(ac.data.size())<<27);
        printf("%d %u %llu %zu\n",j,changed,(unsigned long long)total,ac.data.size());
    }
}
