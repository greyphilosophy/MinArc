// Fixed champion forecasts. Each feature uses only the decoded prefix.
#include "../../dynamics_interval.h"
#include "fork.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstring>
#include <fstream>
#include <iostream>
#include <iomanip>
using namespace std;
struct Row { uint16_t p; uint8_t file,y; };
static Row trace[18022496];
static constexpr int N=246814, first=18022496-8*N;
static unsigned char obj[N];
static const char *names[]={"baseline","confidence","lane","region","high_nibble",
    "previous_byte","aligned_word","previous_lane","operand","opcode_pair",
    "branch","frame","copy","delta","lane_prefix","word_prefix","opcode_prefix",
    "match_length","match_offset","distance","word_repeat","low_field","word_class","word_high","low_byte","pair_prefix","short_prefix",
    "word_nibbles","register","previous_prefix","two_lane","cross_lane","run",
    "low_opcode","class_prefix","lane_conf","position","relative","long_copy",
    "recent_opcode","sibling","two_word","frequency","word_conf","lane_byte_conf","class_conf","nibble_conf",
    "nibble_pair_conf","pair_conf","previous_conf","two_high_conf",
    "opcode_sign","opcode_coarse","opcode_phase","opcode_bit","sign","sign_lane","sign_op","sign_op_bit",
    "sign_op_phase","sign_prev","sign_nibble","joint"};
constexpr int K=size(names);
struct Cell { int64_t grad=0,curv=0; };

static vector<int> coded;
static vector<int> keys[K];
static constexpr int S=65536;
static int inverse(int p){return S-p;}

// One outcome history per context. Levels are rounded to sixteenths of a logit.
static void build(){
    int last[65536]={}, seen[65536]={}, next[65536]={};
    for(int j=0;j<N;j++){
        int implied=field(obj,j-245639u);
        if(implied<0) implied=entry(obj,j);
        int a=j?obj[j-1]:0,b=j>=2?obj[j-2]:0,c=j>=3?obj[j-3]:0;
        int word=j%2?256*c+b:256*b+a;
        int op=word>>8;
        int region=j<39444?0:j<245484?1:2;
        int ref=last[256*b+a],len=0;
        if(ref) while(len<ref && len<32 && obj[ref-1-len]==obj[j-1-len]) ++len;
        if(j>=2) last[256*b+a]=j;
        int d=j>=4?obj[j-4]:0,e=j>=5?obj[j-5]:0;
        int prior=j%2?256*e+d:256*d+c;
        if(j>=4 && j%2==0) { next[prior]=word; seen[prior]++; }
        int prefix=1;
        for(int i=0;i<8;i++){
            int t=first+8*j+i;
            auto row=trace[t];
            assert(row.file==11 && row.y<2 && row.p<32768);
            if(implied<0){
                int p=row.p, lane=8*(j%2)+i;
                int conf=min(15, __builtin_clz(unsigned(min(p,32767-p)+1))-17);
                int sign=p>=16384;
                int bucket=2*conf+sign;
                int hit=ref?1+((obj[ref]>>(7-i))&1):0;
                int branch=(op>>4)==6 || op==0x4e;
                int frame=(word&63)==45 || (word&63)==46;
                int id[]={0,bucket,lane,region*16+lane,(op>>4)*16+lane,
                    a*16+lane,word*16+lane,b*16+lane,(word&63)*16+lane,
                    ((op<<4)|(word&15))*16+lane,branch*16+lane,frame*16+lane,
                    hit*32+bucket,((a-c)&255)*16+lane,(j%2)*256+prefix,
                    word*512+(j%2)*256+prefix,op*512+(j%2)*256+prefix,
                    (min(len,9)*3+hit)*32+bucket,(int(j%2)*3+hit)*32+bucket,
                    (ref?32-__builtin_clz(unsigned(j-ref)):0)*16+lane,
                    (b==a)*16+lane,(word&7)*16+lane,
                    (word>>4)*16+lane,op*16+lane,(word&255)*16+lane,
                    ((op<<4)|(word&15))*512+(j%2)*256+prefix,
                    (op>>4)*512+(j%2)*256+prefix,(word&0xf0f0)*16+lane,
                    (word&0xf1f8)*16+lane,a*512+(j%2)*256+prefix,
                    (b*256+d)*16+lane,(a*256+c)*16+lane,
                    (a==0?1:a==255?2:0)*16+lane,(word&4095)*16+lane,
                    (word>>4)*512+(j%2)*256+prefix,lane*32+bucket,
                    (j%16)*8+i,((word-j)&65535)*16+lane,
                    (len*3+hit)*32+bucket,(op*256+(prior>>8))*16+lane,
                    ((seen[word]?1+((next[word]>>(15-lane))&1):0)*16+lane)*32+bucket,
                    ((prior>>8)*256+(word&255))*16+lane,min(16,seen[word])*16+lane,
                    (op*16+lane)*32+bucket,
                    (b*16+lane)*32+bucket,((word>>4)*16+lane)*32+bucket,
                    ((op>>4)*16+lane)*32+bucket,
                    (((op>>4)*16+(prior>>12))*16+lane)*32+bucket,
                    (((op<<4)|(word&15))*16+lane)*32+bucket,
                    (a*16+lane)*32+bucket,
                    ((op*256+(prior>>8))*16+lane)*32+bucket,
                    (op*16+lane)*2+sign,(op*16+lane)*8+min(3,conf)*2+sign,
                    (op*2+j%2)*32+bucket,(op*8+i)*32+bucket,
                    sign,lane*2+sign,op*2+sign,(op*8+i)*2+sign,
                    (op*2+j%2)*2+sign,(a*16+lane)*2+sign,
                    ((op>>4)*16+lane)*2+sign,0};
                static_assert(size(id)==K);
                for(int k=1;k<K-1;k++)keys[k].push_back(id[k]);
                coded.push_back(t);
            }
            prefix=2*prefix+row.y;
        }
        obj[j]=prefix&255;
        assert(implied<0 || implied==obj[j]);
    }
    assert(coded.size()==8*N-8064);
}

static vector<int8_t> feature(int k){
    vector<int8_t> x(coded.size());
    if(k==0) return x;
    // Map sparse context IDs into a bounded direct-mapped table.
    struct Slot { int tag=-1; Cell cell; };
    vector<Slot> table(1<<17);
    for(size_t i=0;i<x.size();i++){
        int key=keys[k][i];
        auto &slot=table[unsigned(key)*2654435761u>>15];
        if(slot.tag!=key) slot={key,{}};
        auto &h=slot.cell;
        auto row=trace[coded[i]];
        int p=2*row.p+1;
        x[i]=clamp(lround(-16.0*S*h.grad/(h.curv+2LL*S*S)),-16L,16L);
        h.grad+=p-S*row.y;
        h.curv+=int64_t(p)*inverse(p);
    }
    return x;
}
struct Stats { int64_t g=0,h=0; };
static Stats score(const vector<int8_t>&x,size_t end){
    Stats s;
    for(size_t i=0;i<end;i++){
        auto r=trace[coded[i]];
        int p=2*r.p+1;
        s.g+=(p-S*r.y)*x[i];
        s.h+=int64_t(p)*inverse(p)*x[i]*x[i];
    }
    return s;
}
static Coder start;
// First-half sums are bounded by 10^12 and 3*10^17, respectively.
// Round the scaled Newton coordinate with integer arithmetic.
static int coordinate(int64_t g, int64_t h){
    if(!h)return 0;
    __int128 v=__int128(256)*S*abs(g);
    return (g>0?-1:1)*int(min<__int128>(32,(v+h/2)/h));
}
static int prob(int t,int x,int step){
    int p=2*trace[t].p+1;
    double odds=exp(x*step/256.0);
    return clamp(int(32768*(p*odds)/(inverse(p)+p*odds)),0,32767);
}
static int test(const vector<int8_t>&x,int step){
    Coder ac=start;
    for(size_t i=0;i<x.size();i++){
        int t=coded[i];
        ac.add(prob(t,x[i],step),trace[t].y);
    }
    ac.finish("candidate");
    Reader rd;
    uint8_t side[4];
    ifstream extra("side",ios::binary);
    assert(extra.read(reinterpret_cast<char*>(side),4));
    rd.init("candidate",side);
    // The common prefix is unchanged. Verify the whole stream on each row.
    for(int t=0;t<first;t++)assert(rd.read(trace[t].p)==trace[t].y);
    for(size_t i=0;i<x.size();i++){
        int t=coded[i];
        assert(rd.read(prob(t,x[i],step))==trace[t].y);
    }
    return ac.data.size();
}
int main(){
    assert(fread(trace,sizeof trace,1,stdin)==1 && getchar()==EOF);
    build();
    ofstream("recovered",ios::binary).write(reinterpret_cast<char*>(obj),N);
    for(int t=0;t<first;t++)start.add(trace[t].p,trace[t].y);
    vector<int> sum(coded.size());
    cout<<"feature,g,h,step,main,tail_microbytes\n";
    for(int k=0;k<K;k++){
        vector<int8_t> x;
        if(k==K-1){
            for(int v:sum)x.push_back(clamp(v,-16,16));
        }else x=feature(k);
        // Freeze selection at the first half of coded decisions.
        auto n=x.size()/2;
        auto [g,h]=score(x,n);
        int step=coordinate(g,h);
        // Leave the seven ablations out of the previously selected ensemble.
        if(k<K-8 && h && step && __int128(g)*g>32*__int128(h))
            for(size_t i=0;i<x.size();i++) sum[i]+=lround(x[i]*step/16.0);
        int bytes=test(x,step);
        if(!k)assert(rename("candidate","control")==0);
        double tail=0;
        for(size_t i=n;i<x.size();i++){
            int t=coded[i]; auto r=trace[t];
            int p=2*r.p+1,q=2*prob(t,x[i],step)+1;
            tail+=log2(double(r.y?q:S-q)/(r.y?p:S-p))/8;
        }
        cout<<names[k]<<','<<g<<','<<h<<','<<step<<','<<bytes<<','<<llround(tail*1e6)<<endl;
    }
}
