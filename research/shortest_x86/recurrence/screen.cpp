#include "correction.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
struct Row {unsigned short p; unsigned char file, y;};
static Row trace[18022496];
int main(int argc, char** argv) {
    assert((argc==3 || argc==4) && sizeof(Row)==4);
    FILE* f=fopen(argv[1],"rb");
    assert(f && fread(trace,sizeof trace,1,f)==1 && getc(f)==EOF);
    unsigned n=atoi(argv[2]);
    assert(n && n<=18022496 && n%8==0);
    unsigned mask, word, period, shift, mode, denom;
    while(scanf("%u%u%u%u%u%u",&mask,&word,&period,&shift,&mode,&denom)==6){
        assert(mask<=127 && period && period<=8 && !(period&(period-1))
               && shift>=10 && shift<=14 && mode<=2 && denom);
        Correction<4096> c{};
        // Expand one productive phase cycle once. Each byte starts at phase zero.
        unsigned lanes[8];
        for(unsigned i=0;i<8;i++)
            lanes[i]=i<period ? (word>>i)&1 : lanes[i-period];
        double saved=0;
        for(unsigned i=0;i<n;i++){
            Row t=trace[i];
            unsigned p=c.forecast(t.p,mask,lanes[i%8],1+!!word,shift,mode);
            assert(p<32768);
            c.learn(t.y,1.f/denom,mode,mask);
            unsigned y=t.y;
            if(argc==4){
                Row out{(unsigned short)p,t.file,(unsigned char)y};
                assert(fwrite(&out,4,1,stdout)==1);
            }else{
                double base=y?t.p+.5:32767.5-t.p;
                double next=y?p+.5:32767.5-p;
                saved+=log2(next/base);
            }
        }
        if(argc!=4)printf("%.8f\n",saved/8);
    }
}
