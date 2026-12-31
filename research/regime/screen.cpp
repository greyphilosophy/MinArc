// Offline research. Reuse the frozen upstream tape and PPM outputs.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <ctime>
#include <algorithm>
#include "../dynamics_interval.h"
using namespace std;
constexpr unsigned N=18022496;
static uint16_t levels[N],signals[N][16];
static unsigned cursorPPM;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#include "adaptive_expert.h"
static float steps[16],gains[17];
static unsigned short saved[N];
static double gradient[16],grad2[17];
static float shadow[24064][17];
struct Trial:Expert {
    void adjust(unsigned y,float damp,float scale,bool train){
        float err=(float(y)-prob);
        float e=err*(18.f/(16*(1<<RATE)));
        if(damp){
            float norm=0;
            for(int k=0;k<17;k++)norm+=features[k]*features[k];
            e*=scale/(1+damp*norm);
        }
        for(int j=0;j<16;j++){
            float *w=rows[j];
            float rate=e*steps[j];
            if(train){
                float *a=shadow[(reinterpret_cast<char*>(w)-reinterpret_cast<char*>(weights))/sizeof(weights[0])];
                float d=0;
                for(int k=0;k<17;k++){
                    float z=err*a[k]*features[k];
                    d+=z;grad2[k]+=z;
                    a[k]=.98f*a[k]+rate*gains[k]*features[k];
                }
                gradient[j]+=d;
            }
            for(int k=0;k<17;k++)w[k]+=rate*gains[k]*features[k];
        }
        fails=2*fails+(y^guess);hist=2*hist+y;
    }
};
template<class T>void load(const char*name,T &a,int skip){
    FILE*f=fopen(name,"rb");
    if(!f||fseek(f,skip,SEEK_SET)||fread(&a,1,sizeof a,f)!=sizeof a||getc(f)!=EOF)abort();
    fclose(f);
}
int main(int argc,char**argv){
    if(argc<4)return 1;
    load(argv[1],signals,0);load(argv[2],levels,0);
    unsigned n=atoi(argv[3]);if(n>N||!n)return 1;
    int rule=0;
    if(argc>4)rule=atoi(argv[4]);
    char name[96];float damp,scale;int train;
    while(scanf("%95s%d%f%f",name,&train,&damp,&scale)==4){
        for(auto &s:steps)if(scanf("%f",&s)!=1)abort();
        for(auto &s:gains)if(scanf("%f",&s)!=1)abort();
        memset(Expert::weights,0,sizeof Expert::weights);
        memset(shadow,0,sizeof shadow);
        memset(gradient,0,sizeof gradient);memset(grad2,0,sizeof grad2);
        Trial m{};cursorPPM=0;Coder ac;
        unsigned age=rule==1?4096:0, alarms=0,remaining=0;
        double fast=2,slow=2,single=0,loss=0;
        for(unsigned i=0;i<n;i++){
            auto f=signals[i];unsigned y=f[0]&1;f[0]^=y;
            unsigned p=m.forecast(f);f[0]|=y;
            ac.add(p,y);saved[i]=2*p+y;
            if(rule){
                float lr=remaining?scale:1;
                if(remaining)--remaining;
                for(float &step:steps)step=lr;
                loss-=log2(max((y?p+.5:32767.5-p)/32768.,1e-5));
                if(i%8==7){
                    single+=(loss-single)/3;
                    fast+=(loss-fast)/32;slow+=(loss-slow)/512;loss=0;
                    if(age)--age;
                    else if(rule==1 ? fast>slow+1.85 : single>9.709906896433548){
                        age=rule==1?4096:3402;
                        slow=fast;alarms++;
                        remaining=8*256;
                    }
                }
            }
            m.adjust(y,damp,scale,train);
        }
        ac.finish(name);
        if(n==N){
            unsigned char side[4];FILE *f=fopen("wrap","rb");
            if(!f||fread(side,1,4,f)!=4)abort();fclose(f);
            Reader rd;rd.init(name,side);
            for(auto x:saved)if(rd.read(x>>1)!=(x&1))abort();
        }
        printf("%s %zu %.4f",name,ac.data.size(),double(clock())/CLOCKS_PER_SEC);
        if(train){for(auto g:gradient)printf(" %.5g",g);for(auto g:grad2)printf(" %.5g",g);}
        if(rule)printf(" %u",alarms);
        puts("");fflush(stdout);
    }
}
