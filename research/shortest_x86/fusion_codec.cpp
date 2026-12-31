// Cache only the frozen round-10 forecast and the file number, with the
// outcome in a separate bit. Never pass that bit into forecast().
#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include "expert.h"
#include "fusion.h"
constexpr unsigned N=18022496;
int main() {
    static unsigned short expected[N];
    unsigned char side[4];
    FILE *s=fopen("side.bin","rb");
    if(!s || fread(side,1,4,s)!=4 || fclose(s)) return 1;
    Coder ac;
    unsigned n=0, news=0, resource=0;
#if !FUSION
    Expert model{};
    FILE *out=fopen("predictions","wb");
    if(!out) return 2;
#else
    Fusion model{};
#endif
    for(unsigned i=0;i<N;i++) {
#if !FUSION
        unsigned short f[16];
        if(fread(f,2,16,stdin)!=16) return 3;
        unsigned y=f[0]&1, file=f[6]>>8;
        f[0]&=~1u;
        unsigned p=model.forecast(f);
        unsigned item=(file<<13)+(p<<1)+y;
        if(fwrite(&item,4,1,out)!=1) return 4;
#else
        unsigned item;
        if(fread(&item,4,1,stdin)!=1) return 5;
        unsigned file=item>>13, y=item&1;
        if(file>=12) return 6;
        unsigned p=model.forecast((item>>1)&4095,file);
        if(model.implied>=0) {
            if(unsigned(model.implied)!=y) return 7;
            if(file==4) ++news;
            else ++resource;
        } else
#endif
        {
            if(p>=4096) return 8;
            ac.add(p,y);
            expected[n++]=p*2+y;
        }
        model.learn(y);
    }
#if !FUSION
    if(fclose(out)) return 9;
#endif
    if(getchar()!=EOF || n+news+resource!=N || news!=241*20*(FUSION&1) || resource!=128*(FUSION&1)) return 10;
    ac.finish("trial.bin");
    Reader reader;
    reader.init("trial.bin",side);
    for(unsigned i=0;i<n;i++)
        if(reader.read(expected[i]>>1)!=(expected[i]&1)) return 11;
}
