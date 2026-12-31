#pragma once
// Causal support for the next child of a byte trie. A zero mask means
// no observations. Both zero and three abstain. Observations are one-based.
namespace derived {
constexpr U ONE=1u<<30;
struct Seen {
    U last[2]={};
    U mask(U now,U window) const {
        return (last[0]&&now-last[0]<=window) | ((last[1]&&now-last[1]<=window)<<1);
    }
};
struct Estimate {
    U predicted=0, observed=0;
    // Smoothed ratio of observed to predicted odds of leaving the support.
    // Bound the correction to [1/8,8]. Aging keeps the fixed-point sums small.
    U ratio() const {
        return clamp<U>(W(observed+65536)*4096/(predicted+65536),512,32768);
    }
    void update(U q,bool exception){
        predicted+=q>>14;observed+=exception?65536:0;
        if(predicted+observed>1u<<24){predicted/=2;observed/=2;}
    }
};
struct Hint {
    B masks=0,preferred=2;
    U ratio=4096;
    U branch(U id) const {return (masks>>(id*2))&3;}
    U adjust(U p) const {
        if(preferred==2 || p==0 || p==ONE)return p;
        U q=preferred?p:ONE-p; // probability of the supported child
        W a=W(q)*4096,b=W(ONE-q)*ratio;
        // Divide after factoring out 2^12, keeping the numerator within uint64.
        U v=clamp<U>((W(q)*ONE)/((a+b+2048)>>12),1,ONE-1);
        return preferred?v:ONE-v;
    }
};
struct Model {
#ifdef COMPACT_ALPHA
    Seen history[256+65536+65536*256];
#else
    vector<Seen> history;
#endif
    Estimate bins[4][8][32]{};
    U context=0;
    Seen* row[3]{};
    Estimate* bin=nullptr;
    U unseen=0;
    void start(U node){
#ifndef COMPACT_ALPHA
        if(history.empty())history.resize(256+65536+65536*256);
#endif
        row[0]=&history[node];
        row[1]=&history[256+((context&255)<<8)+node];
        row[2]=&history[256+65536+(context<<8)+node];
    }
    Hint predict(U pos,U node,int k,U reference){
        start(node);
        U now=pos+1;
        Hint h;
        U masks[]={row[0]->mask(now,4096), row[0]->mask(now,65536),
                   pos?row[1]->mask(now,65536):0, pos>=2?row[2]->mask(now,1u<<20):0};
        bin=nullptr;
        for(U i=0;i<4;i++){
            h.masks|=masks[i]<<(2*i);
            if(masks[i]!=1&&masks[i]!=2)continue;
            h.preferred=masks[i]-1;
            unseen=h.preferred?ONE-reference:reference;
            U bucket=min(15,30-int(31-__builtin_clz(max(1u,min(unseen,ONE-unseen)))));
            bin=&bins[i][k][bucket+16*(unseen>ONE/2)];
            h.ratio=bin->ratio();
        }
        return h;
    }
    void observe(U pos,U node,int k,const Hint& h,U bit){
        if(bin)bin->update(unseen,bit!=h.preferred);
        for(U j=0;j<3 && j<=pos;j++)row[j]->last[bit]=pos+1;
        if(k==7)context=((context<<8)|(2*node+bit-256))&65535;
    }
};
struct Overlay {
    struct Span {U end,id;};
#ifdef COMPACT_ALPHA
    alphabet::Buffer<Span> spans;
#else
    vector<Span> spans;
#endif
    size_t at=0;
    bool soft=false;
    void read(Bits& in,U pos,U n){
        if(!in.get()){spans.push_back({pos+n,4});return;}
        if(in.get()){spans.push_back({pos+n,in.get(2)});return;}
        if(n<128){
#ifdef COMPACT_ALPHA
            reject();
#else
            throw runtime_error("invalid history split");
#endif
        }
        read(in,pos,n/2);read(in,pos+n/2,n-n/2);
    }
    void begin(Bits& in,U pos,U n){
        spans.clear();at=0;soft=in.get();read(in,pos,n);
    }
    U apply(U pos,const Hint& h,U p){
        while(pos>=spans.at(at).end)++at;
        U id=spans[at].id;
        U mask=id<4?h.branch(id):0;
        if(mask==1)return 0;
        if(mask==2)return ONE;
        return soft?h.adjust(p):p;
    }
};
#ifdef COMPACT_ALPHA
static constexpr bool enabled=COMPACT_ALPHA==2;
#else
static bool enabled=false;
#endif
static Model model{};
static Overlay overlay{};
#ifdef COMPACT_ALPHA
static Hint current{0,0,0};
#else
static Hint current;
#endif
static W hard=0,changed=0;
}
