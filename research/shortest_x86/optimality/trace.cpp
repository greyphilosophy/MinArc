// Replay long20 on the pinned forecast. Ignore obj2's implicit bytes.
#include <cassert>
#include <cstdio>
#include <cmath>
#include <algorithm>
#include "fork.h"

struct Event { unsigned short p; unsigned char file,y; };
struct Stats {
    long long count, residual, afterMiss, afterHit;
    double loss, adjust[2];
    void add(int p, int y, bool miss) {
        ++count;
        int r=65536*y-(2*p+1);
        residual+=r;
        (miss?afterMiss:afterHit)+=r;
        double q=(2*p+1)/65536.;
        loss-=std::log2(y?q:1-q);
        // Common logit intercept, both signs, step 1/256.
        for (int i=0;i<2;++i) {
            double h=(2*i-1)/256.;
            adjust[i]+=(std::log1p(q*std::expm1(h))-y*h)/std::log(2.);
        }
    }
};
static Stats stats[13];
static int errors[1<<20];
static unsigned char obj[246814];

int main(){
    unsigned hist=0, bits=0, skipped=0, prefix=8;
    bool miss=false;
    int pred=-1;
    Event t;
    while(std::fread(&t,4,1,stdin)==1){
        assert(t.file<12 && t.p<32768 && t.y<2);
        if(t.file==11){
            if(prefix) --prefix;
            else {
                unsigned j=bits/8;
                assert(j<sizeof obj);
                if(bits%8==0){
                    pred=field(obj,j-245639u);
                    if(pred<0) pred=entry(obj,j);
                }
                obj[j]=obj[j]*2+t.y;
                ++bits;
                if(pred>=0 && bits%8==0) assert(pred==obj[j]);
            }
        }
        if(pred<0){
            int &e=errors[(hist^((t.p>>12)*0xef372u))&0xfffff];
            int d=e/64;
            int p=t.p+d*std::min<int>(t.p,32767-t.p)/65536;
            assert(p>=0 && p<32768);
            e+=t.y*32768-t.p-d;
            stats[t.file].add(p,t.y,miss);
            stats[12].add(p,t.y,miss);
            miss=(p>=16384)!=t.y;
        } else ++skipped;
        hist=2*hist+t.y;
    }
    assert(skipped==8064 && bits==8*sizeof obj && stats[12].count==18022496-8064);
    for(auto s:stats)
        std::printf("%lld %lld %lld %lld %.4f %.4f %.4f\n",s.count,s.residual,
            s.afterMiss,s.afterHit,s.loss/8,s.adjust[0]/8,s.adjust[1]/8);
}
