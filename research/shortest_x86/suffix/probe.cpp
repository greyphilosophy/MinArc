#include <cassert>
#include <cstdio>
#include <cmath>
#include <cstdlib>
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#define PPM_ESCAPE 1
#define PPM_UPDATE 1
static unsigned fnu,order;
#include "adaptive_expert.h"
int main(int argc,char** argv){
    assert(argc==3);
    FILE *in=fopen(argv[1],"rb");
    unsigned n=atoi(argv[2]);
    assert(in && n && n<=18022496);
    Expert e{};
    unsigned short x[16];
    double loss=0,ppm=0;
    for(unsigned i=0;i<n;i++){
        assert(fread(x,sizeof x,1,in)==1);
        unsigned y=x[0]&1;
        x[0]-=y;
        fnu=x[6]>>8;
        order=x[6]&255;
        auto p=e.forecast(x);
        assert(p<32768 && std::isfinite(e.finalP));
        if(n==18022496){
            unsigned word=p|(fnu<<16)|(y<<24);
            assert(fwrite(&word,4,1,stdout)==1);
        }else{
            loss-=std::log2(((y?p:32767-p)+.5)/32768.);
            unsigned q=e.ppm.forecast();
            ppm-=std::log2(((y?q:4095-q)+.5)/4096.);
        }
        e.learn(y);
    }
    assert(backoff::trie[0].count==0 && e.ppm.used<sizeof(backoff::trie)/sizeof(*backoff::trie));
    if(n<18022496)printf("%.8f %.8f %u\n",loss,ppm,e.ppm.used);
}
