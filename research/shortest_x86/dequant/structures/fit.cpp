// Lag-6 continuation counts and the 20-bit residual spectrum on a prefix.
#include "arithmetic.h"
static constexpr unsigned P=1u<<20;
static uint16_t levels[P];
static unsigned cursorPPM;
#include "expert.h"

static int64_t coef[P];
static unsigned table[64][8];
int main() {
    FILE *level=fopen("levels","rb");
    if(!level || fread(levels,2,P,level)!=P || fclose(level))return 1;
    Expert m{};
    for(unsigned i=0;i<P;i++){
        uint16_t f[16];
        if(fread(f,2,16,stdin)!=16)return 2;
        unsigned bit=f[0]&1;
        f[0]&=~1u;
        unsigned bin=m.forecast(f);
        // These keys are functions of previously decoded bits only.
        unsigned a=((m.fails&255)<<12)|(m.hist&4095);
        coef[a]+=int64_t(bit)*65536-(2*bin+1);
        m.learn(bit);
        if(i>=8) table[(m.hist>>3)&63][m.hist&7]++;
    }
    for(unsigned step=1;step<P;step*=2)
        for(unsigned b=0;b<P;b+=step*2)
            for(unsigned j=b;j<b+step;j++){
                auto l=coef[j],r=coef[j+step];
                coef[j]=l+r;coef[j+step]=l-r;
            }
    if(cursorPPM!=P || fwrite(table,1,sizeof table,stdout)!=sizeof table ||
        fwrite(coef,1,sizeof coef,stdout)!=sizeof coef)return 3;
}
