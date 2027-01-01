// Filter the single-bank forecast. No other predictor or spread bits required.
#include "frozen.h"
int main(){
    load();
    static Correction table[1<<20];
    unsigned hist=0;
    for(unsigned i=0;i<N;i++){
        auto &t=trace[i];
        if(i<first || !implied[(i-first)/8]){
            unsigned p=t.p;
            auto &e=table[(hist^((p>>12)*2*0x9e3779b9u))&0xfffff];
            t.p=e.forecast(p);
            e.update(p,t.y);
        }
        hist=2*hist+t.y;
    }
    assert(fwrite(trace,4,N,stdout)==N);
}
