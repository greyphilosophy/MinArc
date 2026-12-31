#include "correction.h"
#include <cassert>
#include <cstdio>

int main() {
    unsigned mask, word, period, shift, mode, denom;
    unsigned count=0;
    while(scanf("%u%u%u%u%u%u",&mask,&word,&period,&shift,&mode,&denom)==6){
        Correction<4096> enc{}, dec{};
        unsigned phase=0, state=17, full=0, banks=1+!!word;
        unsigned lanes[8];
        for (unsigned i=0;i<8;++i)
            lanes[i]=i<period ? (word>>i)&1 : lanes[i-period];
        for (unsigned i=0;i<8192;++i){
            state=state*1664525u+1013904223u;
            unsigned p=i%4==0?0:i%4==1?32767:state>>17;
            unsigned y=i<2048?0:i<4096?1:i<6144?("MinArc"[(i/8)%6]>>(i%8))&1:(state>>12)&1;
            unsigned a=enc.forecast(p,mask,lanes[i%8],banks,shift,mode);
            unsigned b=dec.forecast(p,mask,(word>>phase)&1,banks,shift,mode);
            phase=(phase+1)&(period-1);
            assert(a==b && a<32768 && enc.cell<(mask+1)*(16384u>>shift)*banks);
            unsigned residual=y^enc.prediction;
            unsigned restored=residual^dec.prediction;
            assert(restored==y);
            enc.learn(y,1.f/denom,mode,mask);
            dec.learn(restored,1.f/denom,mode,mask);
            full=2*full+(mode?y:residual);
            assert((full&mask)==dec.history);
        }
        ++count;
    }
    assert(count==432);
}
