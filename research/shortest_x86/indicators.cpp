#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "indicators.h"
int main(int argc,char **argv){
    if(argc!=3)return 1;
    unsigned mask=atoi(argv[1]);
    unsigned char side[4];
    constexpr unsigned N=18022496;
    static unsigned trace[N];
    if(mask>31||fread(side,1,4,stdin)!=4||fread(trace,4,N,stdin)!=N||getchar()!=EOF)return 2;
    Coder ac;
    Indicators enc{},dec{};
    for(auto v:trace){
        unsigned f=v>>13;
        if(f>=12)return 3;
        unsigned q=enc.forecast(v/2&4095,f,mask);
        ac.add(q,v&1);
        enc.learn(v&1,mask);
    }
    ac.finish(argv[2]);
    Reader rd;
    rd.init(argv[2],side);
    // The second learner is fed only decoded decisions. Even the teacher
    // label is hidden until after forecasting and interval decoding.
    for(auto v:trace){
        unsigned q=dec.forecast(v/2&4095,v>>13,mask);
        unsigned bit=rd.read(q);
        dec.learn(bit,mask);
        if(bit!=(v&1))return 4;
    }
}
