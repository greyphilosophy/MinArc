// One pass over frozen forecasts. Histogram cells are sufficient statistics
// for this finite family because no transformed forecast feeds the mixer.
#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"
#include <cmath>
#include <algorithm>
using U=unsigned;
constexpr int N=18022496;
static uint16_t trace[N];
struct Cell {U zero,one;};
struct Gate {U mode,a,b; Cell bins[2048];};
struct Model {
    U mode,a,b,cut,shift,bias;
    double gain;
    U apply(U p,U t,U last)const{
        U mask=-(p>>11)&4095,q=p^mask;
        U h=mode==2?t%8:mode==3?last%2048:last;
        if(mode && a<=h && h<b && q<cut)q+=bias+(q>>shift);
        return q^mask;
    }
};
struct State {
    U last=0;
    void learn(U p,U y){last=(p^(-(p>>11)&4095))+2048*((p>>11)^y);}
};
int main(){
    if(fread(trace,2,N,stdin)!=N||getchar()!=EOF)return 1;
    unsigned char side[4];
    FILE *f=fopen("side.bin","rb");
    if(!f||fread(side,1,4,f)!=4||fclose(f))return 2;
    std::vector<Gate> gates;
    gates.push_back({1,0,4096,{}});
    for(U stop:{2,4,6,8})for(U start=0;start<stop;start+=2)gates.push_back({2,start,stop,{}});
    for(U a:{128,256,512,768,1024,1280,1536}) {
        gates.push_back({3,a,2048,{}});
        gates.push_back({4,a,2048,{}});
        gates.push_back({4,a+2048,4096,{}});
    }
    // Aggregate by intersections once; never incorporate y in a feature
    // until the following decision.
    static Cell base[2][8][2048], bit[8][2048];
    U edges[]={0,128,256,512,768,1024,1280,1536,2048};
    unsigned char cat[2048]={};
    for(int j=0;j<8;j++)for(U q=edges[j];q<edges[j+1];q++)cat[q]=j;
    State s;
    for(U t=0;t<N;t++){
        U v=trace[t],p=v/2,y=v&1,e=(p>>11)^y,q=p^(-(p>>11)&4095);
        if(v>8191)return 3;
        Cell &h=base[s.last/2048][cat[s.last%2048]][q], &g=bit[t%8][q];
        if(e)h.one++,g.one++;else h.zero++,g.zero++;
        s.learn(p,y);
    }
    Model best[5]={}; double price[4096];
    for(int p=0;p<4096;p++)price[p]=log2(p+.5);
    U tried[5]={};
    for(auto &g:gates){
        for(U q=0;q<2048;q++){
            auto add=[&](Cell c){g.bins[q].zero+=c.zero;g.bins[q].one+=c.one;};
            if(g.mode==2){for(U j=g.a;j<g.b;j++)add(bit[j][q]);}
            else for(U e=0;e<2;e++)for(U j=0;j<8;j++){
                U h=edges[j]+(g.mode==3?0:e*2048);
                if(g.a<=h && h<g.b)add(base[e][j][q]);
            }
        }
        for(U shift=1;shift<=8;shift++)for(U bias=0;bias<=2;bias++){
            double gain=0;
            for(U q=0;q<2048;q++){
                U z=q+bias+(q>>shift);
                gain+=g.bins[q].one*(price[z]-price[q])+g.bins[q].zero*(price[4095-z]-price[4095-q]);
                if((q&(q+1))==0){
                    tried[g.mode]++;
                    if(gain>best[g.mode].gain)best[g.mode]={g.mode,g.a,g.b,q+1,shift,bias,gain};
                }
            }
        }
    }
    for(U m=0;m<5;m++){
        auto &k=best[m];
        if(m!=k.mode)return 4;
        Coder ac; State en,de;
        for(U i=0;i<N;i++){
            U p=trace[i]>>1, y=trace[i]&1;
            ac.add(k.apply(p,i,en.last),y);en.learn(p,y);
        }
        char path[64];
        snprintf(path,sizeof path,"%u/trial.bin",m);
        ac.finish(path);
        Reader reader;
        reader.init(path,side);
        for(U i=0;i<N;i++){
            U p=trace[i]>>1, y=reader.read(k.apply(p,i,de.last));
            if(y!=(trace[i]&1))return 5;
            de.learn(p,y);
        }
        printf("%u %u %u %u %u %u %u %.12f\n",m,k.a,k.b,k.cut,k.shift,k.bias,tried[m],k.gain);
        fflush(stdout);
    }
}
