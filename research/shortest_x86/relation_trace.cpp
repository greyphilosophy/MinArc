// Cache the incumbent's forecasts once. Labels are masked before forecast.
#include <cstdio>
#include <cstdlib>
#include "expert.h"
int main(int argc,char **argv) {
    if(argc!=2)return 1;
    unsigned n=std::atoi(argv[1]);
    Expert m{};
    unsigned short f[16];
    for(unsigned i=0;i<n;i++){
        if(fread(f,2,16,stdin)!=16)return 2;
        unsigned y=f[0]&1;
        f[0]&=~1u;
        unsigned p=m.forecast(f);
        m.learn(y);
        if(p>=4096 || putchar(2*p+y & 255)==EOF || putchar(p>>7)==EOF)return 3;
    }
    return ferror(stdout);
}
