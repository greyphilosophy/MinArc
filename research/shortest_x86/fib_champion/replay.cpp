#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#include "../joint_windows/router.h"
#include "vote.h"

template<int shift,bool soft,bool product>
void run(){
    Coder ac;
    Reader rd;
    unsigned switched=0;
    for(unsigned pass=0;pass<2;pass++){
        FibVote<shift,soft,product> vote{};
        for(unsigned i=0;i<N;i++){
            bool skip=i>=first && implied[(i-first)/8];
            unsigned p=vote.predict(trace[i].p),y=trace[i].y;
            assert(p<32768);
            if(!skip){
                if(pass) assert(rd.read(p)==y);
                else { ac.add(p,y); switched+=p!=trace[i].p; }
            }
            vote.learn(y,skip);
        }
        if(!pass){
            ac.finish("main");
            unsigned char side[4];
            FILE *f=fopen("side","rb");
            assert(f && fread(side,1,4,f)==4);
            fclose(f);
            rd.init("main",side);
        }
    }
    printf("%u\n",switched);
}
int main(int argc,char **argv){
    assert(argc==2);
    load();
    for(unsigned p=0;p<32768;p++) assert(clocks::price(p)==cost(2*p+1));
    switch(std::stoi(argv[1])){
#include "plans.inc"
        default: return 2;
    }
}
