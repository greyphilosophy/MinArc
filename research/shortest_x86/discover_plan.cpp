// Host only. Score all one-cut schedules per Calgary record. The price
// here is a proxy. Only the emitted decoder and real streams enter the race.
#include <cstdio>
#include <cmath>
#include <algorithm>
#define PHYSICAL 1
#define ORDER 28
#define ANS 1
#define SEGMENT 1
#define DIRECT 1
#define EMBED 1
#define ENCODE_REGION
#include "composition.h"
using namespace geo;
static int samples[25600];
struct Pick {double cost=1e100; int order=0, memory=0;};
static Pick fit(int start,int n){
    Pick best;
    for(int k:{6,12,20,28})for(int m:{16,32,64,128}){
        Predictor pred{};
        for(int j=0;j<k;j++)pred.P[j][j]=.01;
        double bits=0,width=1024;
        for(int j=start;j<start+n;j++){
            double p=pred.predict(k);
            if(!std::isfinite(p) || !std::isfinite(width)){bits=1e100;break;}
            int v=samples[j],x=expand(v);
            U a=cut(v,p,width),b=cut(v+1,p,width);
            if(b<=a){bits=1e100;break;}
            bits+=28-std::log2(double(b-a));
            double e=magnitude(x-p);
#if LAW
            width+=(std::min(e,width*5)-width)*.125;
#else
            width+=(std::min(e,width*6)-width)*.0625;
#endif
            width=std::max(width,1.);
            pred.train(x,p,k,1.-1./m);
        }
        if(bits<best.cost)best={bits,k,m};
    }
    return best;
}
int main(){
    B input[102400];
    if(fread(input,1,sizeof input,stdin)!=sizeof input || getchar()!=EOF)return 1;
    int offset=0;
    for(int rec=0;rec<25;rec++){
        int head=rec==23?28:48;
        int n=std::min(25600-offset,rec%3==2?320:1394)-head;
        offset+=head;
        for(int j=0;j<n;j++){
            U x=0;
            for(int l=0;l<4;l++)x=x*256+input[4*(offset+j)+l];
            samples[j]=compact(physical(rank(x)));
            if(word(quantize(expand(samples[j])))!=x)return 2;
        }
        Pick left=fit(0,n),right;
        int split=n;
        double best=left.cost;
        for(int i=64;i+64<=n;i+=128){
            Pick a=fit(0,i),b=fit(i,n-i);
            if(a.cost+b.cost+24<best){
                best=a.cost+b.cost+24;split=i;left=a;right=b;
            }
        }
        if(!left.order || (split<n && !right.order))return 3;
        printf("%d 0 0\n%d %d %d\n",-head,split,left.order,left.memory);
        if(split<n)printf("%d %d %d\n",n-split,right.order,right.memory);
        offset+=n;
    }
    return offset!=25600;
}
