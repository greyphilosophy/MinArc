#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "residue.h"

// Recreate all 18,022,496 teacher decisions with the candidate prices.
// An independent interval reader uses the actual side bytes as lookahead.
int main(){
    constexpr int N=18022496;
    static uint16_t labels[N],prices[N];
    uint8_t side[4];
    if(fread(side,1,4,stdin)!=4 || fread(labels,2,N,stdin)!=N || getchar()!=EOF)return 1;
    Refit m{};
    Coder coder;
    for(int i=0;i<N;i++){
        unsigned p=m.forecast(labels[i]>>1),y=labels[i]&1;
        if(p>=4096)return 2;
        prices[i]=p;
        coder.add(p,y);
        m.learn(y);
    }
    coder.finish("trial.bin");
    Reader verify;
    verify.init("trial.bin",side);
    for(int i=0;i<N;i++)if(verify.read(prices[i])!=(labels[i]&1))return 3;
}
