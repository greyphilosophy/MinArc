#include "../../dynamics_interval.h"
#include "fork.h"
#include "generated.h"
#include <cassert>
#include <cmath>
#include <ctime>
#include <algorithm>
#include <vector>

// Bound every subset of the specified cardinality, including the unavailable
// twelve-way intersection. Outward rounding is relative to computed gains.
struct Envelope {
    std::vector<double> v;
    void report(unsigned k){
        assert(k<=v.size());
        std::sort(v.begin(),v.end());
        long long lo=0,hi=0;
        for(unsigned i=0;i<k;i++){
            lo+=floor(v[i]*1e6);
            hi+=ceil(v[v.size()-1-i]*1e6);
        }
        printf(" %lld %lld",lo,hi);
    }
};
struct Row {uint16_t p; uint8_t file,y;};
constexpr int n=18022496, first=n-8*246814;
static Row rows[n], other[n-first];
static unsigned char obj[246814], shared[n-first], severe[n-first];
static double odds(int p){return log((2.*p+1)/(65535.-2*p));}

int main(int argc,char **argv){
    assert(argc>=2 && fread(rows,sizeof rows,1,stdin)==1 && getchar()==EOF);
    for(int a=1;a<argc;a++){
        auto f=fopen(argv[a],"rb");
        assert(f && fseek(f,first*4,SEEK_SET)==0 && fread(other,sizeof other,1,f)==1);
        fclose(f);
        for(int i=0;i<n-first;i++){
            auto r=other[i];
            assert(r.file==11 && r.y==rows[first+i].y && r.p<32768);
            unsigned m=r.y?r.p:32767-r.p;
            shared[i]+=m<16384;
            severe[i]+=m<2048;
        }
    }
    // The eight mode bits are included in the upstream counts.
    // Check they cannot contribute to either intersection.
    auto mode=fopen(argv[1],"rb");
    Row prefix[8];
    assert(mode && !fseek(mode,(first-8)*4,SEEK_SET) && fread(prefix,sizeof prefix,1,mode)==1);
    fclose(mode);
    for(auto r:prefix)assert((r.p>=16384)==r.y);
    Envelope all,tail;
    Coder ac;
    for(int t=0;t<first;t++)ac.add(rows[t].p,rows[t].y);
    auto begin=clock();
    int bits=0,miss=0,bad=0;
    double gains[4]={},lower=0;
    for(unsigned j=0;j<sizeof obj;j++){
        int hint=field(obj,j-245639u);
        if(hint<0)hint=entry(obj,j);
        for(int b=0;b<8;b++){
            int i=j*8+b;
            auto &r=rows[first+i];
            unsigned p=r.p;
            assert(r.file==11 && p<32768 && r.y<2);
#ifndef CONTROL_ONLY
            r.p=expansion::forecast(p);
            expansion::learn(r.y,r.p);
#endif
            if(hint<0){
                ac.add(r.p,r.y);
                bool wrong=shared[i]==argc-1,hard=severe[i]==argc-1;
                miss+=wrong; bad+=hard; bits++;
                double delta=odds(r.p)-odds(p);
                double gain=log2((r.y?2.*r.p+1:65535.-2*r.p)/(r.y?2.*p+1:65535.-2*p))/8;
                if(wrong)all.v.push_back(gain);
                if(hard)tail.v.push_back(gain);
                gains[0]+=gain;
                gains[1]+=wrong?gain:0;
                gains[2]+=hard?gain:0;
                gains[3]+=j>=sizeof(obj)/2?gain:0;
                lower+=((r.y-(2.*p+1)/65536)*delta-delta*delta/8)/(8*log(2.));
            }
            obj[j]=obj[j]*2+r.y;
        }
        assert(hint<0 || obj[j]==hint);
    }
    auto end=clock();
    assert(bits==1966448);
    ac.finish("main");
    auto f=fopen("side","rb");
    uint8_t side[4];
    assert(f && fread(side,1,4,f)==4);
    fclose(f);
    Reader rd;
    rd.init("main",side);
    for(int t=0;t<first;t++)assert(rd.read(rows[t].p)==rows[t].y);
    for(unsigned j=0;j<sizeof obj;j++){
        if(field(obj,j-245639u)>=0 || entry(obj,j)>=0)continue;
        for(int b=0;b<8;b++){
            auto r=rows[first+8*j+b];
            assert(rd.read(r.p)==r.y);
        }
    }
    printf("%d %d %.7f %.7f %.7f %.7f %.7f %.6f",miss,bad,gains[0],gains[1],
           gains[2],gains[3],lower,double(end-begin)/CLOCKS_PER_SEC);
    all.report(96550);
    tail.report(9241);
    puts("");
}
