// Offline research. Reuse the frozen upstream tape and PPM outputs.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <ctime>
#include <algorithm>
#include "dynamics_interval.h"
using namespace std;
constexpr unsigned N=18022496;
static uint16_t levels[N],signals[4096][16];
static unsigned cursorPPM;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
int fnu,order,c0;
#include "model.h"
int main(int argc,char**argv){
    if(argc!=3)return 1;
    FILE *f=fopen(argv[1],"rb"),*g=fopen(argv[2],"rb");
    if(!f||!g||fread(levels,1,sizeof levels,g)!=sizeof levels)return 2;
    Expert e{};
#ifdef TRACE_ONLY
    unsigned char out[4096][4];
#else
    Coder ac;
#endif
    for(unsigned i=0;i<N;){
        unsigned n=min(4096u,N-i);
        if(fread(signals,sizeof signals[0],n,f)!=n)return 3;
        for(unsigned j=0;j<n;j++){
            auto &v=signals[j];
            unsigned y=v[0]&1;v[0]^=y;
            fnu=v[6]>>8;order=v[6]&255;c0=v[7];
            unsigned p=e.forecast(v);
#ifdef TRACE_ONLY
            auto &row=out[j];
            row[0]=p;row[1]=p>>8;row[2]=v[6]>>8;row[3]=y;
#else
            ac.add(p,y);
            putchar(p&255);putchar(p>>8);putchar(v[6]>>8);putchar(y);
#endif
            e.learn(y);
        }
#ifdef TRACE_ONLY
        if(fwrite(out,sizeof out[0],n,stdout)!=n)return 4;
#endif
        i+=n;
    }
    if(fflush(stdout))return 5;
#ifndef TRACE_ONLY
    ac.finish("combined-control");
#endif
    fprintf(stderr,"cpu %.5f\n",double(clock())/CLOCKS_PER_SEC);
}
