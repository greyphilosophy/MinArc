#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#if PPM_DEPTH && (defined(LOG_PPM) || defined(CACHED_PPM))
static uint16_t levels[18022496];
static unsigned cursorPPM;
#endif
#include "expert.h"
int main(){
    constexpr int n=18022496;
    static uint16_t expected[n],batch[4096][16];
    uint8_t side[4];
    FILE *f=fopen("side.bin","rb");
    if(!f || fread(side,1,4,f)!=4 || fclose(f))return 1;
#if PPM_DEPTH && defined(CACHED_PPM)
    f=fopen("levels","rb");
    if(!f || fread(levels,2,n,f)!=n || getc(f)!=EOF || fclose(f))return 6;
#endif
    Coder ac;
    Expert m{};
    for(int i=0;i<n;){
        int count=(n-i<4096?n-i:4096);
        if(fread(batch,32,count,stdin)!=size_t(count))return 2;
        for(int j=0;j<count;j++){
            unsigned y=batch[j][0]&1;
            batch[j][0]&=~1u;
            unsigned p=m.forecast(batch[j]);
            if(p>=4096)return 3;
            ac.add(p,y);
            m.learn(y);
            expected[i++]=p*2+y;
        }
    }
    if(getchar()!=EOF)return 4;
#if PPM_DEPTH && (defined(LOG_PPM) || defined(CACHED_PPM))
    if(cursorPPM!=n)return 7;
#ifdef LOG_PPM
    f=fopen("levels","wb");
    if(!f || fwrite(levels,2,n,f)!=n || fclose(f))return 8;
#endif
#endif
    ac.finish("trial.bin");
    Reader reader;
    reader.init("trial.bin",side);
    for(auto v:expected)if(reader.read(v>>1)!=(v&1))return 5;
}
