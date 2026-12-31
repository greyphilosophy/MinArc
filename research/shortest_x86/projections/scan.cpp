#include "../../dynamics_interval.h"
#include "fork.h"
#include <cassert>
#include <cmath>
#include <algorithm>
using namespace std;
constexpr unsigned N=18022496,first=N-246814*8;
static unsigned short levels[N],batch[4096][16];
static unsigned cursorPPM,order,fnu;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#include "adaptive_expert.h"
static unsigned char obj[246814];
#ifdef SCREEN
struct Stat {double g,h;};
static Stat stat[17][17][5][3];
static bool input(int a){return a<14 || a==16;}
static void screen(float *x,float p,int y){
    for(int a=0;a<17;++a)if(input(a))
    for(int b=0;b<17;++b)if(input(b) && a!=b)
    for(int k=-2;k<=2;++k){
        if(!k && b!=(a?0:1))continue;
        if(abs(k)==2 && b<a)continue;
        float z=x[a]+.5f*k*x[b];
        float values[]={min(2.f,max(-2.f,z)),fabsf(z)*x[15],z/(1+fabsf(z))};
        for(int j=0;j<3;++j){
            auto &s=stat[a][b][k+2][j];
            double h=values[j];
            s.g+=h*(y-p);s.h+=h*h*p*(1-p);
        }
    }
}
#endif
int main(int argc,char **argv){
    assert(argc==3);
    FILE *f=fopen(argv[1],"rb"),*g=fopen(argv[2],"rb"),*out=fopen("forecast","wb");
    assert(f && g && out && fread(levels,2,N,g)==N);
    unsigned skips=0;
    int pred=-1;
    Expert model{};
    for(unsigned i=0;i<N;i++){
        if(i%4096==0){unsigned n=min(4096u,N-i);assert(fread(batch,32,n,f)==n);}
        auto &v=batch[i%4096];
        unsigned y=v[0]&1;v[0]^=y;fnu=v[6]>>8;order=v[6]&255;
        unsigned q=model.forecast(v);
        if(i>=first){
            unsigned j=(i-first)/8;
            if(i%8==0){
                pred=field(obj,j-245639);
                if(pred<0)pred=entry(obj,j);
            }
            if(pred>=0){assert(((pred>>(7-i%8))&1)==y);skips++;}
            obj[j]=obj[j]*2+y;
        }
#ifdef SCREEN
        if(pred<0 && (i*2654435769u>>27)==0)screen(model.features,(q+.5f)/32768.f,y);
#endif
        unsigned record=q|(fnu<<16)|(y<<24);
        assert(fwrite(&record,4,1,out)==1);
        model.learn(y);
    }
    assert(!fclose(out) && cursorPPM==N && skips==8064 && getc(f)==EOF);
#ifdef SCREEN
    for(int a=0;a<17;a++)for(int b=0;b<17;b++)for(int k=-2;k<=2;k++)
    for(int j=0;j<3;j++){
        auto s=stat[a][b][k+2][j];
        if(s.h)printf("%d %d %d %d %.17g %.17g\n",a,b,k,j,s.g,s.h);
    }
#endif
}
