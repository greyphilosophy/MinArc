#include <cstdio>
#include <cstdint>
#include <cstdlib>
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
unsigned cursorPPM,order;
int fnu;
uint16_t levels[1];
#include "adaptive_expert.h"
int main(int argc,char**argv){
    if(argc!=4)return 1;
    FILE *s=fopen(argv[1],"rb"), *p=fopen(argv[2],"rb");
    unsigned n=atoi(argv[3]);
    if(!s||!p||n>18022496)return 2;
    static Expert e{};
    for(unsigned i=0;i<n;i++){
        uint16_t v[16];
        if(fread(v,2,16,s)!=16||fread(levels,2,1,p)!=1)return 3;
        unsigned y=v[0]&1;v[0]^=y;
        fnu=v[6]>>8;order=v[6]&255;cursorPPM=0;
        if(v[7]==0||v[7]>255)return 4;
        unsigned q=e.forecast(v);
        putchar(q&255);putchar(q>>8);putchar(fnu);putchar(y);
        e.learn(y);
    }
    return ferror(stdout);
}
