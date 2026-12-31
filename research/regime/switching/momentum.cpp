// Score causal calibration on a captured forecast tape. Decoder recomputes
// the statistic from decoded history. No future outcome enters predict().
#include "../../dynamics_interval.h"
#include <algorithm>
#include <ctime>
#include <cmath>
#include <cstdlib>
struct Event {uint16_t p;uint8_t file,bit;};
constexpr unsigned N=18022496;
Event events[N];
struct Fit {
    struct Cell {float error,weight;};
    Cell table[8192]{};
    int mode,rate,prior;
    unsigned hist=0;
    Cell *c=nullptr;
    float m;
    unsigned predict(unsigned p,unsigned f,unsigned i){
        if(!mode)return p;
        unsigned v=std::min(p,32767-p);
        m=(v+.5f)/32768;
        unsigned key=31-__builtin_clz(v+1);
        if(mode==2)key+=16*(f>=10);
        if(mode==3)key+=16*f;
        if(mode==4)key+=16*(i&7);
        if(mode==5)key+=16*(hist&15);
        if(mode==6)key+=16*((p>>14)+2*(hist&7));
        if(mode==7)key+=16*(hist&255);
        if(mode==8)key=hist&255;
        c=table+key;
        float adjust=c->error/(prior+c->weight);
        adjust=std::clamp(adjust,-.75f,2.f);
        int w=int((v+.5f)*(1+(1-m)*adjust));
        w=std::min(w,32767);
        return p>=16384?32767-w:w;
    }
    void observe(unsigned p,unsigned y){
        if(!mode)return;
        float decay=rate?1.f-1.f/rate:1;
        c->error=c->error*decay+((y^(p>=16384))-m);
        c->weight=c->weight*decay+m*(1-m);
        hist=2*hist+y;
    }
};
int main(){
    FILE *f=fopen("forecast","rb"); if(!f||fread(events,sizeof(Event),N,f)!=N||getc(f)!=EOF)return 1;
    uint8_t side[4];f=fopen("wrap","rb");if(!f||fread(side,1,4,f)!=4)return 2;
    int mode,rate,prior;
    while(scanf("%d%d%d",&mode,&rate,&prior)==3){
        if(mode<0||mode>8||rate<0||prior<1)return 3;
        auto start=clock();Fit enc{},dec{};
        enc.mode=mode;enc.rate=rate;enc.prior=prior;dec=enc;
        Coder ac;unsigned i=0;
        for(auto v:events){
            if(v.file>=16||v.p>=32768||v.bit>1)abort();
            ac.add(enc.predict(v.p,v.file,i++),v.bit);
            enc.observe(v.p,v.bit);
        }
        char name[80];snprintf(name,sizeof name,"out-%d-%d-%d",mode,rate,prior);
        ac.finish(name);
        Reader rd;rd.init(name,side);i=0;
        for(auto v:events){
            unsigned y=rd.read(dec.predict(v.p,v.file,i++));
            if(y!=v.bit)abort();
            dec.observe(v.p,y);
        }
        printf("%s %zu %.4f\n",name,ac.data.size(),double(clock()-start)/CLOCKS_PER_SEC);
        fflush(stdout);
    }
}
