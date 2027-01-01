#pragma once
// Frozen predictors are side inputs. Only the router and correction state are replayed.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#ifdef NDEBUG
#error Validation requires assertions
#endif

constexpr unsigned K=12, P=9;
using Bank=std::array<unsigned,K>;
using Plan=std::array<unsigned,P>;
static unsigned short inputs[K][N];
static unsigned charge(unsigned p,unsigned y){return loss[y?p:32767-p];}

struct Race {
    U risk[K]={};
    unsigned choose(unsigned n) const {
        return std::min_element(risk,risk+n)-risk;
    }
    void update(const unsigned *p,unsigned n,unsigned y){
        for(unsigned j=0;j<n;j++) risk[j]+=charge(p[j],y)-(risk[j]>>6);
    }
};
struct Correction {
    int error=0;
    unsigned forecast(unsigned p) const {
        // Dampen probability corrections near certainty.
        int shift=(error/64)*int(std::min(p,32767-p))/65536;
        return std::clamp(int(p)+shift,0,32767);
    }
    void update(unsigned p,unsigned y){
        error+=int(y*32768)-int(p)-error/64;
    }
};
static void loadBank(unsigned count,char **argv){
    load();
    for(unsigned i=0;i<N;i++)inputs[0][i]=trace[i].p;
    for(unsigned j=1;j<count;j++){
        FILE *f=fopen(argv[j],"rb");
        assert(f);
        for(unsigned i=0;i<N;i++){
            Row r;
            assert(fread(&r,4,1,f)==1 && r.file==trace[i].file && r.y==trace[i].y && r.p<32768);
            inputs[j][i]=r.p;
        }
        assert(getc(f)==EOF && !ferror(f));
        fclose(f);
    }
    for(unsigned p=0;p<32768;p++)loss[p]=cost(2*p+1);
}
