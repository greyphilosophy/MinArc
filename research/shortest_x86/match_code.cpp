#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "match_host.h"

// Run as separate processes for an independent, zero-state decoder pass.
int main(int argc,char **argv){
    if(argc!=5)return 1;
    int decode=atoi(argv[1]),policy=atoi(argv[2]),threshold=atoi(argv[3]),shift=atoi(argv[4]);
    if(policy<0 || policy>6 || threshold<0 || threshold>8 || shift<0 || shift>11)return 2;
    Coder ac;
    Reader reader;
    if(decode){
        uint8_t side[4];
        FILE *file=fopen("side.bin","rb");
        if(!file || fread(side,1,4,file)!=4 || fclose(file))return 3;
        reader.init("main",side);
    }
    double loss[2][4096],gain=0;
    for(int i=0;i<4096;i++){
        loss[1][i]=-log2((2*i+1)/8192.);
        loss[0][i]=-log2((8191-2*i)/8192.);
    }
    unsigned changed=0;
    for(unsigned t=0;t<18022496;t++){
        uint16_t v;
        if(fread(&v,2,1,stdin)!=1 || v>8191)return 4;
        unsigned p=v>>1;
        unsigned q=policy?adjustMatch(p,matchVote(policy,threshold),shift):p;
        unsigned y=decode?reader.read(q):v&1;
        if(y!=(v&1))return 5;
        if(!decode)ac.add(q,y);
        changed+=q!=p;
        gain+=loss[y][p]-loss[y][q];
        advance(y);
    }
    if(getchar()!=EOF)return 6;
    if(!decode)ac.finish("main");
    printf("%u %.15g\n",changed,gain);
}
