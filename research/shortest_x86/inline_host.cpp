#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "recipe.h"
#define INLINE_MATCH
#define CACHED_PPM
static int MATCH_NEXT,MATCH_MIN,MATCH_GAIN;
static uint16_t levels[18022496];
static unsigned cursorPPM;
#include "match_host.h"
#include "expert.h"
int main(int argc,char **argv){
    if(argc!=6)return 1;
    int n=atoi(argv[1]),decode=atoi(argv[2]);
    MATCH_NEXT=atoi(argv[3]); MATCH_MIN=atoi(argv[4]); MATCH_GAIN=atoi(argv[5]);
    FILE *f=fopen("levels","rb");
    if(n<=0 || n>18022496 || !f || fread(levels,2,n,f)!=size_t(n) || fclose(f))return 2;
    Coder ac;
    Reader reader;
    if(decode){
        uint8_t side[4];
        f=fopen("side.bin","rb");
        if(!f || fread(side,1,4,f)!=4 || fclose(f))return 3;
        reader.init("main",side);
    }
    Expert m{};
    double loss=0,price[4096];
    for(int i=0;i<4096;i++)price[i]=-log2((2*i+1)/8192.);
    int votes=0,hits=0;
    uint16_t row[16];
    for(int i=0;i<n;i++){
        if(fread(row,32,1,stdin)!=1 || row[7]!=c0)return 4;
        unsigned label=row[0]&1;
        row[0]&=~1u;
        unsigned p=m.forecast(row);
        if(p>=4096)return 5;
        unsigned y=decode?reader.read(p):label;
        if(y!=label)return 6;
        if(!decode)ac.add(p,y);
        loss+=price[y?p:4095-p];
        if(res>>16){votes++;hits+=((res>0)==y);}
        m.learn(y);
        advance(y);
    }
    if(!decode)ac.finish("main");
    printf("%d %d %.12f\n",votes,hits,loss);
}
