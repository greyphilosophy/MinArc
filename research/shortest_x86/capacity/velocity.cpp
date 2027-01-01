// Reprice identical current features with the mixer before the preceding
// update. All upstream state and the actual learning trajectory stay intact.
#include <algorithm>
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
static unsigned fnu,order;
#include "adaptive_expert.h"

struct Previous {
    float *row[16]{}, weights[16][Expert::D]{}, *active{}, corr[16]{};
    void save(Expert &e){
        for(int j=0;j<16;j++){
            row[j]=e.rows[j];
            std::memcpy(weights[j],row[j],sizeof weights[j]);
        }
        active=e.active;
        std::memcpy(corr,active,sizeof corr);
    }
    unsigned predict(Expert &e,unsigned p) const {
        float z=0,h[16]{};
        for(int j=0;j<16;j++){
            const float *a=e.rows[j];
            for(int i=0;i<16;i++) if(row[i]==a){a=weights[i];break;}
            for(int k=0;k<Expert::Channels;k++){
                float r=a[k]*e.features[k];
                h[j]+=r;
                z+=r;
            }
        }
        z=std::clamp(z,-8.f,8.f);
        const float *c=active==e.active?corr:e.active;
        for(int i=0;i<16;i++)z+=c[i]*h[i];
        z=std::clamp(z,-8.f,8.f);
        Expert::Bits gain;
        gain.i=0x3f800000+int(z*8388608);
        float x=(2*p+1)*gain.f;
        return std::min(32767u,unsigned((x/(x+(8191-2*p)))*32768));
    }
};
#ifdef NDEBUG
#error Checks required
#endif
int main(int argc,char** argv){
    assert(argc==1 || argc==2);
    FILE *before=argc==2?fopen(argv[1],"wb"):nullptr;
    assert(argc==1 || before);
    unsigned limit=before?18022496:16384;
    Expert e{};
    Previous last{},current{};
    unsigned first=0,count=0,peak=0;
    unsigned long long total=0;
    for(unsigned i=1;i<=limit;i++){
        unsigned short x[16];
        assert(fread(x,sizeof x,1,stdin)==1);
        unsigned y=x[0]&1;
        x[0]-=y;
        fnu=x[6]>>8; order=x[6]&255;
        unsigned p=e.forecast(x);
        assert(p<32768 && std::isfinite(e.finalP));
        assert(current.predict(e,x[0]>>1)==p);
        unsigned q=last.predict(e,x[0]>>1);
        if(before){
            unsigned word=p|(fnu<<16)|(y<<24);
            unsigned short old=q;
            assert(fwrite(&word,4,1,stdout)==1 && fwrite(&old,2,1,before)==1);
        }
        unsigned change=std::max(p,q)-std::min(p,q);
        if(change){if(!first)first=i; count++;}
        peak=std::max(peak,change);
        total+=change;
        last.save(e);
        e.learn(y);
    }
    if(before){
        assert(getchar()==EOF && fclose(before)==0 && fflush(stdout)==0);
        return 0;
    }
    printf("%u %u %u %llu\n",first,count,peak,total);
}
