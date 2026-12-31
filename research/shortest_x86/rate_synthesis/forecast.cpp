#include <cstdint>
#include <cstdio>
#include <ctime>
#include <cmath>
constexpr int N=18022496;
static uint16_t levels[N], batch[4096][16];
static unsigned cursorPPM;
#include "expert.h"
struct Rec {float p; uint16_t u; uint8_t y,group;};
int main(int argc,char**argv) {
  FILE *l=fopen(argv[1],"rb");
  if(!l||fread(levels,2,N,l)!=N||getc(l)!=EOF)return 1;
  Expert m{};
  Rec out[4096];
  for(int i=0;i<N;){
    int n=N-i<4096?N-i:4096;
    if(fread(batch,32,n,stdin)!=n)return 2;
    for(int j=0;j<n;++j){
        int y=batch[j][0]&1;batch[j][0]&=~1u;
        unsigned p=m.forecast(batch[j]);
        if(!(m.prob>=0 && m.prob<=1 && p<32768))return 3;
        out[j]={m.prob,uint16_t(p),uint8_t(y),uint8_t(batch[j][6]>>8)};
        m.learn(y);
    }
    if(fwrite(out,sizeof(Rec),n,stdout)!=n)return 4;
    i+=n;
  }
  if(cursorPPM!=N || getchar()!=EOF)return 5;
  fprintf(stderr,"forecast_cpu=%.6f\n",double(clock())/CLOCKS_PER_SEC);
}
