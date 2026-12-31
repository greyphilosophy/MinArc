#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "relation.h"
static Relation encoder, decoder;
int main(int argc,char **argv){
    if(argc!=4)return 1;
    unsigned mode=atoi(argv[1]),rate=atoi(argv[2]),n=atoi(argv[3]);
    if(n>18022496 || mode>5 || rate>20)return 2;
    std::vector<uint16_t> input(n);
    if(fread(input.data(),2,n,stdin)!=n || getchar()!=EOF)return 3;
    Coder ac;
    for(auto v:input){
        unsigned p=mode?encoder.forecast(v>>1,mode,rate):v>>1;
        ac.add(p,v&1);
        if(mode)encoder.learn(p,v&1,mode);
    }
    ac.finish("main");
    Reader reader;
    uint8_t side[4]={};
    if(n==18022496){
        FILE *fp=fopen("side.bin","rb");
        if(!fp || fread(side,1,4,fp)!=4 || fclose(fp))return 4;
    }
    reader.init("main",side);
    for(auto v:input){
        unsigned p=mode?decoder.forecast(v>>1,mode,rate):v>>1;
        unsigned y=reader.read(p);
        if(y!=(v&1))return 5;
        if(mode)decoder.learn(p,y,mode);
    }
}
