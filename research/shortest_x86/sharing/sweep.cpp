// One frozen expert, one omission graph, independent interval states.
#include "../../dynamics_interval.h"
#include "fork.h"
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <set>
using namespace std;
struct Row { uint16_t p; uint8_t file, y; };
constexpr unsigned N=18022496, first=N-8*246814, radius=4096;
static Row rows[N];
static uint8_t obj[246814], skip[246814];
int main(int argc,char** argv){
    if(argc!=2 || fread(rows,sizeof(Row),N,stdin)!=N || getchar()!=EOF)return 1;
    const unsigned cap=stoul(argv[1]);
    unsigned omitted=0;
    for(unsigned j=0;j<sizeof obj;j++){
        int p=field(obj,j-245639u);
        if(p<0)p=entry(obj,j);
        for(unsigned b=0;b<8;b++){
            auto t=rows[first+j*8+b];
            if(t.file!=11)return 2;
            obj[j]=2*obj[j]+t.y;
        }
        if(p>=0){
            if(p!=obj[j])return 3;
            skip[j]=1;
            omitted+=8;
        }
    }
    if(omitted!=8064)return 4;
    // Compact away inferred events once. Twice the residual accounts for
    // the arithmetic coder's midpoint half-count.
    long long sum=0, count=0;
    unsigned n=0;
    for(unsigned i=0;i<N;i++){
        auto r=rows[i];
        if(r.p>32767 || r.y>1)return 5;
        if(i>=first && skip[(i-first)/8])continue;
        r.file=unsigned(r.p)-radius < 32768-2*radius;
        if(r.file){
            sum+=2*r.p+1-65536*int(r.y);
            ++count;
        }
        rows[n++]=r;
    }
    if(!count)return 6;
    // Exact quadratic change divided by four. Prefer zero on ties.
    int best=0;
    auto change=[&](int d){return d*(sum+count*d);};
    for(int d=-4096;d<=4096;d++)if(change(d)<change(best))best=d;
    printf("%lld %lld %d\n",sum,count,best);
    set<int> seen;
    for(int d:{0,best,-1,1,-4096,4096}){
        if(!seen.insert(d).second)continue;
        Coder ac;
        unsigned i=0;
        for(;i<n;i++){
            const auto r=rows[i];
            ac.add(int(r.p)+d*r.file,r.y);
            if((i&4095)==4095 && ac.data.size()>cap){++i;break;}
        }
        if(i==n)ac.finish(("stream"+to_string(d)).c_str());
        printf("%d %u %zu\n",d,i,ac.data.size());
    }
}
