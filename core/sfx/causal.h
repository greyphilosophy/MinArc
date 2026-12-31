// Additional forecasts use decoded history only. The base model and switch
// choices stay synchronized even when a correction changes the coded bit cost.
#ifdef MINARC_PORTFOLIO
#include "portfolio.h"
#endif
namespace causal {
struct Graph {
    struct Node { U edge[2],count[2]; };
    Node nodes[1<<20];
    U at,used;
    int vote(){
        auto &n=nodes[at];
        return log64(1+4*n.count[1])-log64(1+4*n.count[0]);
    }
    void observe(int b){
        auto &n=nodes[at];
        U &edge=n.edge[b],flow=++n.count[b];
        if(!edge)edge=1+(((at?at-1:0)*2+b)&65535);
        auto &dest=nodes[edge];
        U total=dest.count[0]+dest.count[1];
        // Leave observations on both sides. Never split a self-loop.
        if(at!=edge && flow>=4 && total>=flow+8 && used+65537<size(nodes)){
            edge=65537+used++;
            auto &copy=nodes[edge];
            copy=dest;
            for(int j=0;j<2;j++){
                copy.count[j]=W(flow)*dest.count[j]/total;
                dest.count[j]-=copy.count[j];
            }
        }
        at=edge;
    }
};

struct Periods {
    U seen[256],gap[256],streak[256],candidate,hits,width;
    Cell rows[1<<20],*selected[4];
    U keys[4];
    void begin(const B* p,U pos){
        U a=p[-1],d=pos-seen[a];
        if(d>=2 && d<=65535 && d==gap[a]){
            if(++streak[a]>=2){
                if(candidate==d)++hits;
                else if(!hits)candidate=d,hits=1;
                else --hits;
                if(hits>=8)width=d,hits=0;
            }
        }else streak[a]=0;
        seen[a]=pos;gap[a]=d;
        U w=width && pos>=2*width?width:0;
        U top=w?p[-int(w)]:0,above=w?p[-2*int(w)]:0,col=w?pos%w:0;
        keys[0]=w*65537+top*256+above;
        keys[1]=w*257+top*256+a;
        keys[2]=col*256+a;
        keys[3]=col*65536+top*256+above;
    }
    void votes(int *x,U pre){
        for(int j=0;j<4;j++){
            U id=hash32(keys[j]+pre*2718281+j*0x9e3779b9u);
            auto &r=rows[id>>12];
            if(r.tag!=uint16_t(id))r={uint16_t(id),{0,0}};
            selected[j]=&r;
            x[j]=logs[r.count[1]]-logs[r.count[0]];
        }
    }
};

static Graph graph;
static Periods records;
static Hierarchy groups{};
static int history[2],cal[2][32768],mix[512][6];
#ifdef CAUSAL_ENCODE
static AC streams[4];
static int prior=4;
static void closeRow(AC& stream){
    ++stream.pending;
    stream.emit(stream.lo>>30);
    stream.lo=0;stream.hi=~0u;
}
#endif

static int step(AC &ac,const Model &layer,int qp,int *x,int k,U pre,
                int depth,bool active,bool spatial,const B *p,U pos){
    const int choice=reader.choice;
    int z=layer.index-4096;
    if(choice==1){
        // Preserve the guided forecast without inverting its rounded logit.
        z=4*(log64(1+2*qp)-log64(1+2*(65536-qp)));
    }else if(choice==2)z=z*15/16;
    else if(choice==3)z=z*17/16;
    int sign=z<0?-1:1,bin=min(15,__builtin_abs(z)>>7);
    int &u=cal[0][(history[0]*8+k)*16+bin];
    int &v=cal[1][(history[1]*8+k)*16+bin];
    int base=clipScore(z+sign*((u+v)>>13));
    int scores[4]={base},votes[6]={};
    int *weights=mix[depth+8*active+16*k+128*spatial];
#ifdef MINARC_PORTFOLIO
    portfolio::extra.predict(scores,pre,k,p,pos);
#else
    if constexpr(CAUSAL>=2){
        votes[0]=clamp(groups.forecast(x,k,depth,active,spatial)>>4,-160,160);
        if constexpr(CAUSAL>=3)votes[1]=clamp(graph.vote()/4,-160,160);
        if constexpr(CAUSAL>=4){
            if(!k)records.begin(p,pos);
            records.votes(votes+2,pre);
        }
        int sum=0;
        for(int j=0;j<6;j++){
            sum+=weights[j]*votes[j];
            scores[min(j+1,3)]=clipScore(base+(sum>>12));
        }
    }
#endif
    auto probability=[&](int j){return fine[layer.depth][4096+scores[j]];};
#ifdef CAUSAL_ENCODE
    int bit=ac.code<true>(forecasts(qp,layer)[choice]);
    for(int j=CAUSAL==5?3:0;j<4;j++){
        auto &a=streams[j];
        if(!k && pos%reader.width==0){
            if(prior!=4){closeRow(a);a.b.put(prior!=choice);}
            if(prior!=choice)a.b.put(choice,2);
        }
        a.code<false>(probability(j),bit);
    }
    prior=choice;
#else
    int bit=ac.code<true>(probability(min(CAUSAL,4)-1));
#endif
    int target=bit*65536,loss=(bit?65536-prob[4096+clipScore(z)]:prob[4096+clipScore(z)])>>4;
    history[0]=(2*history[0]+(loss>1819))&255;
    history[1]=(2*history[1]+(loss>847))&255;
    int err=target-prob[4096+base];
    for(int *r:{&u,&v})*r=clamp(*r+((err*sign)>>5),-2097152,2097152);
#ifdef MINARC_PORTFOLIO
    portfolio::extra.learn(scores,bit);
#else
    if constexpr(CAUSAL>=2){
        groups.learn(x,k,target,err);
        // Each stage learns against its own residual, so adding a stage
        // never changes the forecasts of an earlier candidate.
        for(int j=0;j<6;j++){
            int e=target-prob[4096+scores[min(j+1,3)]];
            moveWeight(weights[j],scaled(e*votes[j],15));
        }
    }
    if constexpr(CAUSAL>=3)graph.observe(bit);
    if constexpr(CAUSAL>=4)for(auto r:records.selected)r->update(bit);
#endif
    return bit;
}
}
