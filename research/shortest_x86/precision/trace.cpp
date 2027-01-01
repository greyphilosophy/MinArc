#include "../../dynamics_interval.h"
#include "fork.h"
#include "window.h"
#include <cassert>
#include <algorithm>
#include <array>
#include <cmath>
#include "runs.h"
struct Row {uint16_t p;uint8_t file,y;};
static Row trace[18022496];
static unsigned char obj[246814];
static unsigned char implied[sizeof obj];
static constexpr int first=18022496-8*sizeof obj;
static unsigned hist[2][33];
int main(int argc,char** argv){
    assert(argc==3 && fread(trace,4,18022496,stdin)==18022496 && getchar()==EOF);
    unsigned mask=atoi(argv[1]),n=atoi(argv[2]),bits=0;
    for(unsigned j=0;j<sizeof obj;j++){
        int p=field(obj,j-245639u);
        if(p<0)p=entry(obj,j);
        for(int b=0;b<8;b++){
            auto t=trace[first+8*j+b];
            assert(t.file==11);
            obj[j]=obj[j]*2+t.y;
        }
        if(p>=0){assert(p==obj[j]);implied[j]=1;bits+=8;}
    }
    assert(bits==8064);
    Runs stat[2];
    if(n==0){
        for(auto t:trace)stat[t.file>=10].add(t.y);
        printf("[");stat[0].report();printf(",");stat[1].report();puts("]");
    }
    Coder ac;
    Reader rd;
#ifdef FILE_LOSS
    double fileLoss[12]={};
#endif
    double loss[2]={};
    unsigned counts[2]={};
    for(int pass=0;pass<2;pass++){
        unsigned last[2]={};
        Bias state[2]={};
        if(pass){
            unsigned char side[4];
            auto f=fopen("side","rb");
            assert(f && fread(side,1,4,f)==4);
            fclose(f);
            rd.init("main",side);
        }
        for(int i=0;i<18022496;i++){
            auto t=trace[i];
            unsigned g=t.file>=10;
            unsigned p=t.p;
            bool enabled=mask&(1u<<g);
            unsigned flip=enabled && !n ? last[g] : 0;
            if(enabled && n)p=state[g].forecast(p,n);
            if(flip)p=32767-p;
            bool skip=i>=first && implied[(i-first)/8];
            unsigned y=t.y;
            if(!skip){
                if(!pass){
                    ac.add(p,y^flip);
                    loss[g]-=log2(((y^flip)?p+.5:32767.5-p)/32768)/8;
#ifdef FILE_LOSS
                    assert(t.file<12);
                    fileLoss[t.file]-=log2(((y^flip)?p+.5:32767.5-p)/32768)/8;
#endif
                    counts[g]++;
                }else assert((rd.read(p)^flip)==y);
            }
            last[g]=y;
            if(enabled && n){
                if(!pass)hist[g][state[g].cell-state[g].weight]++;
                state[g].update(y);
            }
        }
        if(!pass)ac.finish("main");
    }
#ifdef FILE_LOSS
    for(double x:fileLoss)fprintf(stderr,"%.9f ",x);
#endif
    printf("[");
    for(int g=0;g<2;g++){
        printf("%s{\"coded\":%u,\"ideal_bytes\":%.5f,\"grid_counts\":[",g?",":"",counts[g],loss[g]);
        for(unsigned d=1;d<=n;d++)printf("%s%u",d==1?"":",",hist[g][d]);
        printf("]}");
    }
    puts("]");
}
