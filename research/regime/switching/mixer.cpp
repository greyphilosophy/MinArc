// Offline research. Reuse the frozen upstream tape and PPM outputs.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <ctime>
#include <algorithm>
#include "../../dynamics_interval.h"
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
    if(argc!=6 || rule<0 || rule>2)return 2;
    int action=atoi(argv[5]);
    if(action<0||action>2)return 3;
    int a=1,b=1,sign=0;double threshold=0;unsigned pause=0;
    if(rule){
        FILE *policy=fopen(rule==1?"policies/refined":"policies/signedrule","r");
        if(!policy||fscanf(policy,"%d%d%d%lf%u",&a,&b,&sign,&threshold,&pause)!=5)return 4;
        fclose(policy);
    }
    char name[96];float damp,scale;int train;
    while(scanf("%95s%d%f%f",name,&train,&damp,&scale)==4){
        for(auto &s:steps)if(scanf("%f",&s)!=1)abort();
        for(auto &s:gains)if(scanf("%f",&s)!=1)abort();
        memset(Expert::weights,0,sizeof Expert::weights);
        memset(shadow,0,sizeof shadow);
        memset(gradient,0,sizeof gradient);memset(grad2,0,sizeof grad2);
        Trial m{};cursorPPM=0;Coder ac;
        unsigned age=0, alarms=0,remaining=0;
        double fast=0,slow=0,loss=0;
        for(unsigned i=0;i<n;i++){
            auto f=signals[i];unsigned y=f[0]&1;f[0]^=y;
            unsigned p=m.forecast(f);f[0]|=y;
            ac.add(p,y);saved[i]=2*p+y;
            bool alarm=false;
            if(rule){
                float lr=remaining?scale:1;
                if(remaining)--remaining;
                for(float &step:steps)step=lr;
                loss-=log2(max((y?p+.5:32767.5-p)/32768.,1e-5));
                if(i%8==7){
                    fast+=(loss-fast)/a;
                    slow+=(loss-slow)/b;loss=0;
                    if(age)--age;
                    else if(fast+sign*slow>threshold){
                        age=pause;alarms++;alarm=true;
                        if(!action)remaining=8*256;
                    }
                }
            }
            m.adjust(y,damp,scale,train);
            if(alarm&&action){
                int rows=action==1?1:24064;
                for(int j=0;j<rows;j++)for(float &w:Expert::weights[j])w*=.25f;
            }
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
