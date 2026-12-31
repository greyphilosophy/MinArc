// Optimize the integer type widths against actual renormalized byte counts.
#include <cstdio>
#include <cstdlib>
#include <array>
#include <vector>
#include <algorithm>
#include <ctime>
using namespace std;
using U=unsigned;
struct Row {U f,l,p,c,d,y;};
struct Space {int left,right,key,y;};
unsigned char text[3141622];
vector<Space> events;
vector<pair<int,int>> incidence[128];
array<int,128> w;
int step=13,bias=0,coef=12;
int cost(){
    int counts[2048][2];
    for(auto &c:counts)c[0]=c[1]=1;
    U r=~0u;
    int n=0;
    for(auto e:events){
        int bin=min(63,(e.left+e.right*coef/16+bias)/step);
        auto c=counts[bin*32+e.key];
        r/=c[0]+c[1];r*=c[e.y];c[e.y]+=5;
        if(!r)abort();
        while(r<16777216){r*=256;++n;}
    }
    return n;
}
void setWidth(int letter,int value){
    for(auto [idx,d]:incidence[letter]){
        auto &e=events[idx];
        if(d>0)e.left+=(value-w[letter])*d;
        else e.right-=(value-w[letter])*d;
    }
    w[letter]=value;
}
int main(){
    FILE *f=fopen("raw","rb");
    if(!f||fread(text,1,sizeof text,f)!=sizeof text)return 1;
    fclose(f);
    f=fopen("widths","rb");
    if(!f)return 1;
    array<int,128> seed;
    for(auto &x:seed)if((x=fgetc(f))<0)return 1;
    fclose(f);
    f=fopen("events","rb");
    if(!f)return 1;
    Row v;
    while(fread(&v,sizeof v,1,f)&&!v.f){
        if(v.l==~0u)continue;
        if(v.d<111261||v.d>=sizeof text-1||v.p<97||v.p>125||v.y>1)return 1;
        int left[128]{},right[128]{};
        for(int i=v.d-1;i>=111261 && text[i]!=10;i--){if(text[i]>127)return 1;left[text[i]]++;}
        for(int i=v.d+1;i<int(sizeof text)&&text[i]>32;i++){if(text[i]>127)return 1;right[text[i]]++;}
        for(int i=0;i<128;i++){
            if(left[i])incidence[i].emplace_back(events.size(),left[i]);
            if(right[i])incidence[i].emplace_back(events.size(),-right[i]);
        }
        events.push_back({0,0,int((v.p-97)/3*2+(v.c<97)),int(v.y)});
    }
    fclose(f);
    for(int sc:{1,3,6}){
        step=sc*13;coef=12;bias=0;
        for(int i=0;i<128;i++)setWidth(i,seed[i]*sc);
        int best=cost();
        if(best!=1870)return 2;
        for(int round=0;round<5;round++){
            for(int i=32;i<=126;i++){
                if(incidence[i].size()<25)continue;
                int old=w[i],arg=old;
                for(int d:{-2,-1,1,2}){
                    int a=old+d*(round==0?sc:1);
                    if(a<1||a>254)continue;
                    setWidth(i,a);int n=cost();
                    if(n<best){arg=a;best=n;}
                }
                setWidth(i,arg);
            }
            int m=coef;
            for(coef=6;coef<=18;coef++)if(int n=cost();n<best){m=coef;best=n;}
            coef=m;
            int a=bias;
            for(bias=0;bias<step;bias+=sc)if(int n=cost();n<best){a=bias;best=n;}
            bias=a;
            if(cost()!=best)abort();
            printf("%d %d %d %d %.5f",best,step,coef,bias,double(clock())/CLOCKS_PER_SEC);
            for(int x:w)printf(" %d",x);
            puts("");fflush(stdout);
        }
    }
}
