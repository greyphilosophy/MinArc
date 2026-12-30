#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "parsons.h"
template<unsigned M> int trial(unsigned mask,const char *out) {
    if(mask!=M) {
        if constexpr(M>0)return trial<M-1>(mask,out);
        return 1;
    }
    static Parsons<M> model{};
    unsigned char side[4];
    if(fread(side,1,4,stdin)!=4)return 2;
    Coder ac;
    constexpr unsigned N=18022496;
    static unsigned short check[N];
    for(unsigned j=0;j<N;j++){
        unsigned v;
        if(fread(&v,4,1,stdin)!=1 || v>>13>=12)return 3;
        unsigned p=model.forecast((v>>1)&4095,v>>13);
        ac.add(p,v&1);
        check[j]=p*2+(v&1);
        model.learn(v&1);
    }
    if(getchar()!=EOF)return 4;
    ac.finish(out);
    Reader rd;
    rd.init(out,side);
    for(auto v:check)if(rd.read(v>>1)!=(v&1))return 5;
    return 0;
}
int main(int argc,char **argv){return argc==3?trial<31>(atoi(argv[1]),argv[2]):6;}
