#include "arithmetic.h"
static uint16_t levels[18022496];
static unsigned cursorPPM;
#include "expert.h"
struct Law {unsigned bits, cap, shift;};
static constexpr Law laws[]={LAWS_HERE};
static constexpr int K=sizeof laws/sizeof *laws;
static constexpr int N=18022496;
static float probs[N];
static uint8_t labels[N];
static unsigned quantize(float p, Law l) {
    unsigned limit=1u<<l.bits;
    unsigned v=unsigned(p*limit);
    if (v>=limit) v=limit-1;
    unsigned mask=-(v>>(l.bits-1))&(limit-1), low=v^mask;
    if(low<l.cap)low+=low>>l.shift;
    return low^mask;
}
int main(){
    static uint16_t batch[4096][16];
    uint8_t side[4];
    FILE *f=fopen("side.bin","rb");
    if(!f || fread(side,1,4,f)!=4 || fclose(f))return 1;
    f=fopen("levels","rb");
    if(!f || fread(levels,2,N,f)!=N || getc(f)!=EOF || fclose(f))return 6;
    Expert m{};
    Coder ac[K];
    for(int i=0;i<N;){
        int count=(N-i<4096?N-i:4096);
        if(fread(batch,32,count,stdin)!=size_t(count))return 2;
        for(int j=0;j<count;j++){
            unsigned y=batch[j][0]&1;
            batch[j][0]&=~1u;
            unsigned check=m.forecast(batch[j]);
            if(check!=quantize(m.prob,laws[0]))return 3;
            probs[i]=m.prob;
            labels[i++]=y;
            for(int k=0;k<K;k++)
                ac[k].add(quantize(m.prob,laws[k]),y,laws[k].bits);
            m.learn(y);
        }
    }
    if(getchar()!=EOF || cursorPPM!=N)return 4;
    for(int k=0;k<K;k++){
        char name[32];snprintf(name,sizeof name,"stream%d",k);
        ac[k].finish(name);
        Reader reader;
        reader.init(name,side);
        for(int i=0;i<N;i++)
            if(reader.read(quantize(probs[i],laws[k]),laws[k].bits)!=labels[i])return 5;
    }
}
