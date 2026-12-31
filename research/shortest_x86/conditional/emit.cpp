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
static uint16_t levels[N],signals[1][16];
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
    Expert e{};Coder ac;
    for(unsigned i=0;i<N;i++){auto &v=signals[0];if(fread(v,1,sizeof v,f)!=sizeof v)return 3;
        unsigned y=v[0]&1;v[0]^=y;
        fnu=v[6]>>8;order=v[6]&255;c0=v[7];unsigned p=e.forecast(v);ac.add(p,y);
        putchar(p&255);putchar(p>>8);putchar(v[6]>>8);putchar(y);
        e.learn(y);
    }
    ac.finish("combined-control");
    fprintf(stderr,"cpu %.5f\n",double(clock())/CLOCKS_PER_SEC);
}
