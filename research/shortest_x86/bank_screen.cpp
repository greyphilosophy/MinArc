#include "interval.h"
#include <cstring>
static uint16_t levels[18022496];
static unsigned cursorPPM;
static int bank=-1,shift=0;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#include "bank_expert.h"
using H=uint16_t;
constexpr int N=18022496,cut=N-1974520;
static H expected[N],suffix[N-cut][16],batch[4096][16];
static float saved[24064][17];
int main(){
    uint8_t side[4],ignore[4];
    FILE *fp=fopen("levels","rb");
    if(!fp||fread(levels,2,N,fp)!=N||getc(fp)!=EOF||fclose(fp))return 1;
    if(fread(ignore,1,4,stdin)!=4||fread(side,1,4,fopen("wrap","rb"))!=4)return 2;
    Expert model{};
    Coder prefix;
    for(int i=0;i<cut;){
        int n=cut-i<4096?cut-i:4096;
        if(fread(batch,32,n,stdin)!=unsigned(n))return 3;
        for(int j=0;j<n;j++){
            unsigned y=batch[j][0]&1;
            batch[j][0]&=~1u;
            unsigned p=model.forecast(batch[j]);
            prefix.add(p,y);expected[i++]=p*2+y;
            model.learn(y);
        }
    }
    if(fread(suffix,32,N-cut,stdin)!=N-cut||getchar()!=EOF||cursorPPM!=cut)return 4;
    memcpy(saved,Expert::weights,sizeof saved);
    int trials[][2]={{-1,0},{8,0},{14,0},{9,0},{15,0},{8,24},{14,24},{9,24},{15,24}};
    for(auto &trial:trials){
        bank=trial[0];shift=trial[1];
        memcpy(Expert::weights,saved,sizeof saved);
        cursorPPM=cut;
        auto m=model;
        Coder ac=prefix;
        for(int i=cut;i<N;i++){
            H f[16];memcpy(f,suffix[i-cut],32);
            if((f[6]>>8)!=11)return 7;
            unsigned y=f[0]&1;f[0]&=~1u;
            unsigned p=m.forecast(f);
            ac.add(p,y);expected[i]=p*2+y;m.learn(y);
        }
        char name[32];sprintf(name,"bank%d_%d",bank,shift);
        ac.finish(name);
        Reader rd;rd.init(name,side);
        for(auto v:expected)if(rd.read(v>>1)!=(v&1))return 5;
        printf("%d %d %zu\n",bank,shift,ac.data.size());fflush(stdout);
    }
}
