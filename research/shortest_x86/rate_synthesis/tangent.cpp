// Independent forward tangent for a deterministic, non-separable direction.
// Consume the ordinary forecast's rows and features, recomputed with the real mixer.
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <cmath>
#include <ctime>
using U=unsigned;
using H=uint16_t;
constexpr int N=18022496;
static H levels[N],batch[4096][16];
static unsigned cursorPPM;
#include "expert.h"
struct Rec {float p; H u; uint8_t y,group;};
static double differential[24064][17];
static Rec records[4096];
int main(int argc,char **argv) {
   Expert m{};
   FILE *f=fopen(argv[1],"rb"), *t=fopen("raw15","rb");
   if(!f||!t||fread(levels,2,N,f)!=N)return 1;
   double dl=0;
   constexpr double eta=18./(16*8192);
   for(int i=0;i<N;){
       int n=N-i>4096?4096:N-i;
       if(fread(batch,32,n,stdin)!=n || fread(records,8,n,t)!=n)return 2;
       for(int j=0;j<n;j++){
           unsigned y=batch[j][0]&1;
           batch[j][0]&=~1u;
           unsigned base=batch[j][0]/2;
           unsigned p=m.forecast(batch[j]);
           if(p!=records[j].u||m.prob!=records[j].p||y!=records[j].y)return 3;
           double dz=0,pr=m.prob;
           double *u[16];
           for(int r=0;r<16;r++){
               auto id=(reinterpret_cast<uintptr_t>(m.rows[r])-reinterpret_cast<uintptr_t>(m.weights))/sizeof(m.weights[0]);
               if(id>=24064)return 4;
               u[r]=differential[id];
               for(int k=0;k<17;k++)dz+=u[r][k]*m.features[k];
           }
           double ratio=pr*(8191-2*base)/((1-pr)*(2*base+1));
           int exponent=0;
           double frac=std::frexp(ratio,&exponent);
           double dlog=(ratio>1./256 && ratio<256)?dz/(2*frac):0.;
           double dp=pr*(1-pr)*dlog;
           dl+=(pr-y)*dlog/std::log(2.);
           for(int r=0;r<16;r++)
             for(int k=0;k<17;k++) {
                int delta=(r*19+k*23+r*k)%13-6;
                u[r][k]+=eta*(delta*(y-pr)-dp)*m.features[k];
             }
           m.learn(y);
       }
       i+=n;
   }
   printf("%.16g\n",dl);
}
