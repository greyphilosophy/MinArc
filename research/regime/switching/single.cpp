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
int action;
#include "single.h"
int main(int argc,char**argv){
    if(argc!=4)return 1;action=atoi(argv[3]);
    FILE *f=fopen(argv[1],"rb"),*g=fopen(argv[2],"rb");
    if(!f||!g||fread(signals,1,sizeof signals,f)!=sizeof signals||fread(levels,1,sizeof levels,g)!=sizeof levels)return 2;
    Expert e{};Coder ac;
    int file=-1; for(auto& v:signals){ if(file!=(v[6]>>8)){file=v[6]>>8;fprintf(stderr,"%zu ",ac.data.size());}
        unsigned y=v[0]&1;v[0]^=y;
        unsigned p=e.forecast(v);ac.add(p,y);
        putchar(p&255);putchar(p>>8);putchar(v[6]>>8);putchar(y);
        e.learn(y);
    }
    ac.finish("single-main");fprintf(stderr,"%zu ",ac.data.size());
    fprintf(stderr,"cpu %.5f\n",double(clock())/CLOCKS_PER_SEC);
}
