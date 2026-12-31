#include <cstdio>
#include <cmath>
#include <random>
#include <algorithm>
#define fwrite(...) ((void)0)
#include "composition.h"
#undef fwrite
using namespace geo;

static B raw[102400];
struct Choice {
    Span parts[4];
    int n;
    double bits;
};
static double score(Choice x, int offset) {
    for(int j=0;j<x.n;j++) working[j]=x.parts[j];
    segmentCount=x.n;
    price=0;
    // A header resets width and the next segment starts a fresh predictor.
    // run() reconstructs each word in place and checks representability.
    run(raw+offset*4,nullptr);
    return price;
}

int main(){
    if(fread(raw,1,sizeof raw,stdin)!=sizeof raw)return 1;
#ifdef REFINE
    std::mt19937 rng(571081);
    constexpr int steps=560;
#else
    std::mt19937 rng(571172);
    constexpr int steps=ORDER==28?900:450;
#endif
    int offset=0;
    for(int i=0;i<int(sizeof plan/sizeof *plan);){
        int head=plan[i++].length;
        offset-=head;
        Choice initial{};
        int length=0;
        while(i<int(sizeof plan/sizeof *plan)&&plan[i].length>0){
            if(initial.n>=4)return 2;
            length+=plan[i].length;
            initial.parts[initial.n++]=plan[i++];
        }
        initial.bits=score(initial,offset);
        printf("%d %.8f\n",head,initial.bits);
        for(int mode=0;mode<3;mode++){
            auto current=initial;
            auto best=initial;
#ifdef REFINE
            double rent=mode==0?28:mode==1?18:10;
#else
            double rent=mode==0?32:mode==1?18:10;
#endif
            auto cost=[&](Choice x){
                double total=x.bits+rent*x.n;
#ifdef REGULARIZE
                for(int j=0;j<x.n;j++){
                    Span s=x.parts[j];
                    total+=(2*mode+1)*((s.order%2!=0)+(s.length%16!=0)+
                        ((s.memory&(s.memory-1))!=0)+(s.memory%8!=0));
                }
#endif
                return total;
            };
            for(int step=0;step<steps;step++){
                auto next=current;
                int j=rng()%next.n;
                auto &s=next.parts[j];
                int action=rng()%8;
#ifdef REFINE
                if(action<2 && step>steps/2)action+=2;
                if(action>=4){
#ifdef REGULARIZE
                    if(rng()%5==0)s.memory=1<<(3+rng()%5);
                    else if(rng()%4==0)s.memory=8*(1+rng()%31);
                    else
#endif
                    if(action%2)s.order=std::clamp(s.order+int(rng()%7)-3,2,ORDER);
                    else s.memory=std::clamp(s.memory+int(rng()%49)-24,8,248);
                }else
#endif
                if(action==0 && next.n<4 && s.length>=64){
                    for(int k=next.n;k>j;k--)next.parts[k]=next.parts[k-1];
                    next.n++;
                    s.length=32+16*(rng()%(1+(s.length-64)/16));
                    next.parts[j+1].length-=s.length;
                }else if(action==1 && j+1<next.n){
                    s.length+=next.parts[j+1].length;
                    for(int k=j+1;k<next.n-1;k++)next.parts[k]=next.parts[k+1];
                    next.n--;
                }else if(action<=3 && j){
                    int d=(int(rng()%17)-8)*(mode==2?4:16);
#ifdef REFINE
                    d=(int(rng()%25)-12)*(step>steps/2?1:3);
#endif
                    if(s.length-d<32 || next.parts[j-1].length+d<32)continue;
                    s.length-=d;
                    next.parts[j-1].length+=d;
                }else if(action%2){
                    s.order=mode==2?2+rng()%(ORDER-1):2+2*(rng()%(ORDER/2));
                }else{
                    s.memory=mode==2?8+rng()%241:1<<(3+rng()%5);
                }
                next.bits=score(next,offset);
#ifdef REFINE
                double t=0.01+4*std::exp(-step/100.);
#else
                double t=0.04+15*std::exp(-step/(ORDER==28?180.:90.));
#endif
                if(cost(next)-cost(current)<-t*std::log((rng()+1.)/4294967297.))
                    current=next;
                if(cost(current)<cost(best))best=current;
            }
            printf("%.8f",best.bits);
            for(int j=0;j<best.n;j++){
                auto s=best.parts[j];
                printf(" %d %d %d",s.length,s.order,s.memory);
            }
            puts("");
        }
        offset+=length;
    }
    return offset!=25600;
}
