// The label is stripped before forecasting. During the independent
// second pass, only the reader's own decoded bit enters learn().
#include "arithmetic.h"
#include <cmath>
#include <cstring>
static constexpr unsigned P=1u<<20, N=18022496;
static uint16_t levels[N];
static unsigned cursorPPM;
#include "expert.h"
static Expert m{};
static uint16_t batch[4096][16];
int main(int argc,char**argv){
    if(argc!=3)return 1;
    const bool full=argv[1][0]=='f', base=argv[2][0]=='b';
    const unsigned n=full?N:P;
    uint8_t side[4];
    FILE *f=fopen("side.bin","rb");
    if(!f||fread(side,1,4,f)!=4||fclose(f))return 2;
    f=fopen("levels","rb");
    if(!f||fread(levels,2,n,f)!=n||(full&&getc(f)!=EOF)||fclose(f))return 3;
    int64_t checks[3]={};
    const unsigned masks[]={MASK0,MASK1,MASK2};
    Coder coder;
    Reader reader;
    for(int pass=0;pass<2;pass++){
        if(pass){
            if(fseek(stdin,0,SEEK_SET))return 4;
            std::memset(Expert::weights,0,sizeof Expert::weights);
            std::memset(&m,0,sizeof m);
            cursorPPM=0;
            reader.init("main",side);
        }
        for(unsigned i=0;i<n;){
            unsigned count=n-i<4096?n-i:4096;
            if(fread(batch,32,count,stdin)!=count)return 5;
            for(unsigned j=0;j<count;j++,i++){
                unsigned expected=batch[j][0]&1;
                batch[j][0]&=~1u;
                unsigned p=m.forecast(batch[j]);
                if(!std::isfinite(m.prob)||m.prob<0||m.prob>1||p>=32768)return 6;
                if(!pass&&base&&i<P){
                    auto x=((m.fails&255)<<12)|(m.hist&4095);
                    for(int k=0;k<3;k++){
                        int64_t err=int64_t(expected)*65536-(2*p+1);
                        checks[k]+=__builtin_parity(masks[k]&x)?-err:err;
                    }
                }
                if(pass){
                    unsigned decoded=reader.read(p,15);
                    if(decoded!=expected)return 7;
                    m.learn(decoded);
                }else{
                    coder.add(p,expected,15);
                    m.learn(expected);
                }
            }
        }
        if(cursorPPM!=n||(full&&getchar()!=EOF))return 8;
        if(!pass)coder.finish("main");
    }
    printf("%lld %lld %lld\n",(long long)checks[0],(long long)checks[1],(long long)checks[2]);
}
