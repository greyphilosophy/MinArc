#define MINARC_CODER_ONLY
#include "interval.h"
static uint16_t levels[18022496];
static unsigned cursorPPM;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#include "adaptive_expert.h"
int main(){
    constexpr int N=18022496;
    static uint16_t expected[N],batch[4096][16];
    uint8_t side[4];
    FILE *fp=fopen("levels","rb");
    if(!fp||fread(levels,2,N,fp)!=N||getc(fp)!=EOF||fclose(fp))return 1;
    if(fread(side,1,4,stdin)!=4)return 2;
    Expert model{};
    Coder ac;
    for(int i=0;i<N;){
        int n=(N-i<4096?N-i:4096);
        if(fread(batch,32,n,stdin)!=unsigned(n))return 3;
        for(int j=0;j<n;j++){
            unsigned y=batch[j][0]&1;
            batch[j][0]&=~1u;
            unsigned p=model.forecast(batch[j]);
            ac.add(p,y);
            expected[i++]=p*2+y;
            model.learn(y);
        }
    }
    if(getchar()!=EOF||cursorPPM!=N)return 4;
    ac.finish("main");
    Reader rd;
    rd.init("main",side);
    for(auto v:expected)if(rd.read(v>>1)!=(v&1))return 5;
}
