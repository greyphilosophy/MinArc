#include "../conditional/dynamics_interval.h"
#include <algorithm>
#include <cmath>
#include <cassert>
using namespace std;
constexpr unsigned N=18022496;
static unsigned short levels[N],batch[4096][16];
static unsigned cursorPPM,order,fnu;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#include "adaptive_expert.h"

int main(int argc,char** argv){
    assert(argc==4 || argc==5);
    unsigned n=atoi(argv[3]);
    auto f=fopen(argv[1],"rb"), g=fopen(argv[2],"rb");
    assert(n && n<=N && f && g && fread(levels,2,n,g)==n);
    Expert model{};
    unsigned output[4096];
    double grad[64][16]={},loss=0;
    for(unsigned i=0;i<n;i++){
        if(i%4096==0){
            unsigned count=min(4096u,n-i);
            assert(fread(batch,32,count,f)==count);
        }
        auto &v=batch[i%4096];
        unsigned y=v[0]&1;
        v[0]^=y;
        fnu=v[6]>>8;
        order=v[6]&255;
        auto q=model.forecast(v);
        if(n==N){
            unsigned record=q|(fnu<<16)|(y<<24);
            output[i%4096]=record;
            if(i%4096==4095 || i+1==n){
                unsigned count=i%4096+1;
                if(fwrite(output,4,count,stdout)!=count)return 4;
            }
        }else{
            loss-=log2(((y?q:32767-q)+.5)/32768.);
            for(int j=0;j<16;j++)
                grad[argc==5 ? (model.fails&7) : i*64/n][j]+=(y-model.finalP)*model.hidden[j];
        }
        model.learn(y);
    }
    assert(cursorPPM==n);
    if(n!=N){
        printf("%.10f\n",loss);
        for(auto &row:grad)for(double x:row)printf("%.12g\n",x);
    }
}
