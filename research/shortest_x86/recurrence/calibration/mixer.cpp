#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#define PPM_ESCAPE 1
#define PPM_UPDATE 1
constexpr unsigned N=18022496;
static unsigned fnu, order, cursorPPM;
static unsigned short levels[N];
#ifdef CAPTURE
#define LOG_PPM
#else
#define CACHED_PPM
#endif
#include "adaptive_expert.h"
int main(int argc,char** argv){
    assert(argc==3);
    FILE *input=fopen(argv[1],"rb");
    assert(input);
#ifndef CAPTURE
    FILE *cache=fopen(argv[2],"rb");
    assert(cache && fread(levels,sizeof levels,1,cache)==1 && getc(cache)==EOF);
#endif
    unsigned first,n,warm,panel,file;
    while(scanf("%u%u%u%u%u",&first,&n,&warm,&panel,&file)==5){
        assert(warm<=first && first+n<=N && (first-warm)%8==0);
        assert(!fseek(input,32L*(first-warm),SEEK_SET));
        memset(Expert::weights,0,sizeof Expert::weights);
        Expert e{};
        cursorPPM=first-warm;
        double loss=0;
        for(unsigned i=first-warm;i<first+n;i++){
            unsigned short x[16];
            assert(fread(x,sizeof x,1,input)==1);
            unsigned y=x[0]&1;
            x[0]-=y;
            fnu=x[6]>>8;
            order=x[6]&255;
            unsigned p=e.forecast(x);
            assert(p<32768 && std::isfinite(e.finalP));
            if(n==N){
                unsigned word=p|(fnu<<16)|(y<<24);
                assert(fwrite(&word,4,1,stdout)==1);
            }else if(i>=first){
                assert(fnu==file);
                loss-=std::log2(((y?p:32767-p)+.5)/32768.);
            }
            e.learn(y);
        }
        assert(cursorPPM==first+n);
        if(n!=N)printf("%.12f\n",loss);
    }
#ifdef CAPTURE
    assert(cursorPPM==N);
    FILE *cache=fopen(argv[2],"wb");
    assert(cache && fwrite(levels,sizeof levels,1,cache)==1 && !fclose(cache));
#endif
}
