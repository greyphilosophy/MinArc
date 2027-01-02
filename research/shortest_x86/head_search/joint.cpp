// Cached side inputs only. The outcome is unavailable to predict().
#include "frozen.h"
#include <memory>
constexpr unsigned D=5, M=1<<D;
using Proposals=std::array<unsigned,D>;
using Offers=std::array<unsigned,M>;
struct Gate {
    int64_t score[D]={};
    void update(const Proposals &v,unsigned base,unsigned y){
        for(unsigned j=0;j<D;j++)
            score[j]+=int64_t(charge(base,y))-charge(v[j],y)-score[j]/256;
    }
};
struct Learner {
    Correction hist[65536],longer[1<<20],skip[65536],phase[65536];
    // Last bit after an exact 24-event context, with collision tags.
    unsigned next[1<<18]={};
    Gate gates[12][64];
    unsigned h=0, misses=0, idx[5], bucket=0;
    Proposals v{};
    Offers predict(unsigned base,unsigned file,unsigned spread,unsigned pos){
        unsigned cell=(base>>12)*2+(spread>=1024);
        bucket=4*cell+(misses&3);
        idx[0]=(h&4095)*16+cell;
        idx[1]=((h&0xfffff)^(cell*0x9e3779b9u))&0xfffff;
        idx[2]=(((h&63)<<6)|((h>>16)&63))*16+cell;
        idx[3]=((pos&15)*256+(h&255))*16+cell;
        idx[4]=((h&0xffffff)*2654435761u)>>14;
        v={hist[idx[0]].forecast(base),longer[idx[1]].forecast(base),
           skip[idx[2]].forecast(base),phase[idx[3]].forecast(base),base};
        unsigned tag=next[idx[4]];
        if((tag>>1)==((h&0xffffff)+1))
            v[4]=(63*base+((tag&1)?32767:0)+32)/64;
        // Best positive discounted past gain per subset. Stable low-index ties.
        const auto &g=gates[file][bucket];
        Offers q{};
        q[0]=base;
        for(unsigned mask=1;mask<M;mask++){
            int64_t best=0;
            q[mask]=base;
            for(unsigned bits=mask;bits;bits&=bits-1){
                unsigned j=__builtin_ctz(bits);
                if(g.score[j]>best){best=g.score[j];q[mask]=v[j];}
            }
        }
        return q;
    }
    void update(unsigned base,unsigned file,unsigned y,bool coded){
        if(coded){
            gates[file][bucket].update(v,base,y);
            hist[idx[0]].update(base,y);
            longer[idx[1]].update(base,y);
            skip[idx[2]].update(base,y);
            phase[idx[3]].update(base,y);
            next[idx[4]]=2*((h&0xffffff)+1)+y;
        }
        h=2*h+y;
        misses=2*misses+(y!=(base>=16384));
    }
};
struct Failures {
    U n=0,wrong=0,severe=0,costWrong=0;
    void add(unsigned p,unsigned y){
        n++;
        unsigned good=y?p:32767-p;
        if(good<16384){wrong++;costWrong+=loss[good];}
        severe+=good<2048;
    }
    void print() const {
        printf("[%llu,%llu,%llu,%llu]",(unsigned long long)n,(unsigned long long)wrong,
            (unsigned long long)severe,(unsigned long long)costWrong);
    }
};
template<size_t L> static void printArray(const U (&values)[L]){
    printf("[");
    for(unsigned i=0;i<L;i++)printf("%s%llu",i?",":"",(unsigned long long)values[i]);
    printf("]");
}
#ifndef JOINT_TEST
int main(int argc,char **argv){
    unsigned count=argc;
    assert(count==4 || count==12);
    loadBank(count,argv);
    constexpr unsigned plans=M+D;
    Coder ac[plans];
    Reader rd[plans];
    U q24[plans]={},shared[plans]={},used[plans]={},unique[K]={},extra[D]={};
    U baseline=0,expanded=0,codedCount=0;
    Failures groups[12][4][4];
    for(unsigned pass=0;pass<2;pass++){
        auto m=std::make_unique<Learner>();
        unsigned pos=0;
        for(unsigned i=0;i<N;i++){
            unsigned file=trace[i].file,base=inputs[0][i];
            assert(file<12);
            if(!i || file!=trace[i-1].file)pos=0;
            unsigned lo=base,hi=base;
            for(unsigned j=1;j<count;j++){
                lo=std::min(lo,unsigned(inputs[j][i]));
                hi=std::max(hi,unsigned(inputs[j][i]));
            }
            bool coded=i<first || !implied[(i-first)/8];
            Offers q=m->predict(base,file,hi-lo,pos++);
            unsigned y=(pass && coded)?rd[0].read(base):trace[i].y;
            assert(y==trace[i].y);
            if(coded){
                for(unsigned j=0;j<plans;j++){
                    unsigned p=j<M?q[j]:m->v[j-M];
                    if(pass){
                        if(j)assert(rd[j].read(p)==y);
                    }else{
                        ac[j].add(p,y);
                        used[j]+=p!=base;
                        q24[j]+=charge(p,y);
                        if((y?hi:32767-lo)<16384)shared[j]+=charge(p,y);
                    }
                }
                if(!pass){
                    codedCount++;
                    unsigned best=~0u,second=~0u,winner=0;
                    for(unsigned j=0;j<count;j++){
                        unsigned v=charge(inputs[j][i],y);
                        if(v<best){second=best;best=v;winner=j;}
                        else second=std::min(second,v);
                    }
                    // Removing a tied best has zero marginal cost.
                    unique[winner]+=second-best;
                    baseline+=best;
                    unsigned improved=best;
                    for(unsigned j=0;j<D;j++){
                        unsigned c=charge(m->v[j],y);
                        if(c<best)extra[j]+=best-c;
                        improved=std::min(improved,c);
                    }
                    expanded+=improved;
                    unsigned spread=hi-lo;
                    groups[file][(spread>=128)+(spread>=1024)+(spread>=4096)]
                          [m->misses&3].add(y?hi:lo,y);
                }
            }
            m->update(base,file,y,coded);
        }
        if(!pass)for(unsigned j=0;j<plans;j++){
            ac[j].finish("stream");
            const uint8_t tail[4]={};
            rd[j].init("stream",tail);
            assert(q24[j]<=(U(ac[j].data.size())<<27));
        }
    }
    assert(codedCount==18014432);
    printf("{\"oracle\":%llu,\"expanded\":%llu,\"removed\":",
           (unsigned long long)baseline,(unsigned long long)expanded);
    printArray(unique);
    printf(",\"extra\":");printArray(extra);
    printf(",\"plans\":[");
    for(unsigned j=0;j<plans;j++)
        printf("%s[%zu,%llu,%llu,%llu]",j?",":"",ac[j].data.size(),
          (unsigned long long)q24[j],(unsigned long long)shared[j],(unsigned long long)used[j]);
    printf("],\"groups\":[");
    unsigned k=0;
    for(auto &file:groups)for(auto &bin:file)for(auto &r:bin){
        if(k++)printf(",");
        r.print();
    }
    puts("]}");
}
#endif
