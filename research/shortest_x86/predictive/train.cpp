#include "../neural_groups/events.h"
#include "context.h"
#include <cmath>
#include <cstring>
// Prices are integer microbits. Evaluate only observable coding decisions.
constexpr int K=24;
constexpr int steps[]={0,-1,1,-2,2,-4,4,-8,8,-16,16,-32,32,-64,64,-96,96,-128,128};
constexpr int D=sizeof(steps)/sizeof(int);
static long long losses[2][K][256][D];
static int gain[32768][2][D];

static void screen(bool folded) {
    for(unsigned p=0;p<32768;p++)for(int j=0;j<D;j++){
        unsigned q=Context::adjust(p,steps[j],folded);
        assert(q<32768);
        for(int y=0;y<2;y++)
            gain[p][y][j]=llround(1e6*log2((y?q+.5:32767.5-q)/(y?p+.5:32767.5-p)));
    }
    Context ctx{};
    memset(losses,0,sizeof losses);
    for(int i=0;i<N;i++){
        Row t=trace[i];
        if(i<first || !implied[(i-first)/8]){
            for(int k=0;k<K;k++){
                auto key=ctx.key(k,t.p,t.file,i&7);
                assert(key<256);
                auto &price=losses[((i>>15)&7)==7][k][key];
                for(int j=0;j<D;j++) price[j]+=gain[t.p][t.y][j];
            }
        }
        ctx.update(t.p,t.y);
    }
    assert(fwrite(losses,sizeof losses,1,stdout)==1);
}

int main(int argc,char** argv){
    load();
    if(argc==1){screen(false);screen(true);return 0;}
    assert(argc>=5 && argc%2==1);
    unsigned k=atoi(argv[1]), folded=atoi(argv[2]);
    int shifts[256], end=0;
    for(int arg=3;arg<argc;arg+=2){
        int next=atoi(argv[arg]);
        assert(next>end && next<=256 && abs(atoi(argv[arg+1]))<=128);
        while(end<next)shifts[end++]=atoi(argv[arg+1]);
    }
    assert(k<K && folded<=1 && end==256);
    Coder ac;
    Reader rd;
    for(int pass=0;pass<2;pass++){
        Context ctx{};
        if(pass){
            unsigned char side[4];
            FILE *f=fopen("side","rb");
            assert(f && fread(side,1,4,f)==4);
            fclose(f);
            rd.init("main",side);
        }
        for(int i=0;i<N;i++){
            Row t=trace[i];
            if(i<first || !implied[(i-first)/8]){
                auto key=ctx.key(k,t.p,t.file,i&7);
                auto p=Context::adjust(t.p,shifts[key],folded);
                if(!pass)ac.add(p,t.y);else assert(rd.read(p)==t.y);
            }
            ctx.update(t.p,t.y);
        }
        if(!pass)ac.finish("main");
    }
}
