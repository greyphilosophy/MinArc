#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#include "../../dynamics_interval.h"
#include <ctime>
using namespace std;
constexpr unsigned N=18022496;
static uint16_t levels[N],signals[N][16];
static unsigned cursorPPM;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define BANKS 7
#define PPM_DEPTH 12
#define RATE 12
#define Expert Fast
#include "adaptive_expert.h"
#undef Expert
#undef RATE
#define RATE 14
#define Expert Slow
#include "adaptive_expert.h"
#undef Expert
static uint16_t tape[N][2];
struct Mixture {
    double w[3]={1./3,1./3,1./3};
    unsigned p[3];
    unsigned predict(unsigned i,unsigned baseline){
        p[0]=baseline;p[1]=tape[i][0];p[2]=tape[i][1];
        return unsigned(.5+w[0]*p[0]+w[1]*p[1]+w[2]*p[2]);
    }
    void update(unsigned y,double share){
        double total=0;
        for(int k=0;k<3;k++){
            w[k]*=y?p[k]+.5:32767.5-p[k];
            total+=w[k];
        }
        for(double& x:w)x=x/total*(1-share)+share/3;
    }
};
struct Event {uint16_t p;uint8_t file,y;};
Event baseline[N];
template<class T>void load(const char*name,T &a){
    FILE*f=fopen(name,"rb");
    if(!f||fread(&a,1,sizeof a,f)!=sizeof a||getc(f)!=EOF)abort();
    fclose(f);
}
int main(int argc,char**argv){
    if(argc!=3)return 1;
    load(argv[1],signals);load(argv[2],levels);load("forecast",baseline);
    Fast fast{};Slow slow{};
    for(unsigned i=0;i<N;i++){
        auto f=signals[i];auto y=f[0]&1;f[0]^=y;
        if(y!=baseline[i].y)abort();
        tape[i][0]=fast.forecast(f);--cursorPPM;
        tape[i][1]=slow.forecast(f);
        fast.learn(y);slow.learn(y);
    }
    printf("tape %.5f\n",double(clock())/CLOCKS_PER_SEC);fflush(stdout);
    unsigned char side[4];FILE* f=fopen("wrap","rb");
    if(!f||fread(side,1,4,f)!=4)return 2;
    for(int shift:{15,10,20}){
        auto t=clock();
        Mixture enc,dec;Coder ac;
        double share=ldexp(1.,-shift);
        for(unsigned i=0;i<N;i++){
            ac.add(enc.predict(i,baseline[i].p),baseline[i].y);
            enc.update(baseline[i].y,share);
        }
        char name[64];snprintf(name,sizeof name,"rates-%d",shift);
        ac.finish(name);
        Reader rd;rd.init(name,side);
        for(unsigned i=0;i<N;i++){
            auto y=rd.read(dec.predict(i,baseline[i].p));
            if(y!=baseline[i].y)abort();
            dec.update(y,share);
        }
        printf("%s %zu %.5f\n",name,ac.data.size(),double(clock()-t)/CLOCKS_PER_SEC);
        fflush(stdout);
    }
}
