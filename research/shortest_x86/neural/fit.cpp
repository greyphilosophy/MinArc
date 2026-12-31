#include "../../dynamics_interval.h"
#include "fork.h"
#include <cassert>
#include <cmath>
#include <cstring>
static unsigned CONTEXTS=12;
static signed char weights[16];
#include "unit.h"
struct Sample{uint16_t p; uint8_t file,y;};
constexpr int N=18022496, first=N-8*246814;
static Sample rows[N];
static unsigned char obj[246814],skip[246814];
static double grad[16],curv[16][16];

int main(int argc,char**argv){
    assert(argc==2);
    auto f=fopen("forecast","rb");
    assert(f && fread(rows,4,N,f)==N && getc(f)==EOF);
    unsigned omitted=0;
    for(unsigned j=0;j<sizeof obj;j++){
        int z=entry(obj,j);
        if(z<0)z=field(obj,j-245639);
        for(int i=0;i<8;i++)obj[j]=obj[j]*2+rows[first+8*j+i].y;
        if(z>=0){assert(obj[j]==z);skip[j]=1;omitted+=8;}
    }
    assert(omitted==8064);
    if(!strcmp(argv[1],"fit")){
        for(int i=0;i<N;i++){
            auto s=rows[i];neuron.features(s.p);
            if(i<first||!skip[(i-first)/8]){
                for(int j=0;j<16;j++){
                    double h=neuron.h[j];
                    grad[j]+=h*(s.y-neuron.p);
                    double a=h*neuron.v;
                    for(int k=0;k<=j;k++)curv[j][k]+=a*neuron.h[k];
                }
            }
            neuron.learn(s.y);
        }
        for(int j=0;j<16;j++){
            printf("%.17g",grad[j]);
            for(int k=0;k<16;k++)printf(" %.17g",curv[j>k?j:k][j>k?k:j]);
            puts("");
        }
        return 0;
    }
    for(auto &q:weights){int t;assert(scanf("%d",&t)==1 && abs(t)<=127);q=t;}
    CONTEXTS=std::atoi(argv[1]);
    assert(CONTEXTS==12||CONTEXTS==4||CONTEXTS==0);
    Coder ac;
    Reader rd;
    for(int pass=0;pass<2;pass++){
        memset(&neuron,0,sizeof neuron);
        if(pass){
            unsigned char b[4];FILE *side=fopen("side","rb");
            assert(side && fread(b,1,4,side)==4);
            rd.init("main",b);
        }
        for(int i=0;i<N;i++){
            auto s=rows[i];unsigned p=neuron.predict(s.p);
            if(i<first||!skip[(i-first)/8]){
                if(pass)assert(rd.read(p)==s.y);
                else ac.add(p,s.y);
            }
            neuron.learn(s.y);
        }
        if(!pass)ac.finish("main");
    }
}
