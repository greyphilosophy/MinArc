#pragma once
// Temporal tree of byte alphabets. All rules are prefix codes.
// Branch flags are 1 for zero, 2 for one, 3 for either.
namespace alphabet {
constexpr U spanBytes=16384;
using Mask=array<B,256>;
#ifdef COMPACT_ALPHA
// A 16 KiB region can split into at most 256 leaves (minimum child 64).
template<class T> struct Buffer {
    T items[256];
    U count;
    void clear(){count=0;}
    void push_back(T x){if(count==256)reject();items[count++]=x;}
    T& at(U i){if(i>=count)reject();return items[i];}
    T& operator[](U i){return at(i);}
};
#else
inline void append(Bits& dst,const Bits& src){
    for(W i=0;i<src.pos;i++)dst.put((src.v[i/8]>>(7-i%8))&1);
}
#endif
inline Mask preset(U id){
    Mask m{};
    for(U c=0;c<256;c++){
        bool ws=c==9||c==10||c==13;
        bool ascii=c>=32&&c<=126;
        bool letters=(c|32)>=97&&(c|32)<=122;
        bool digit=c>=48&&c<=57;
        bool basic=letters||digit||c==32||(c&&c<128&&strchr("!\"'(),-.:;<>?",int(c)));
        bool ok[]={c<128,ascii||ws,ascii,basic||ws,c>=32&&c<=122,
                   (c>=32&&c<=122)||ws,c==0||c==255,c<16};
        if(ok[id])for(U k=256+c;k>1;k/=2)m[k/2]|=1<<(k&1);
    }
    return m;
}
#ifndef COMPACT_ALPHA
struct Stats {
    Mask used{};
    array<double,256> loss{};
    array<double,8> saved{};
    array<bool,8> excluded{};
    void merge(const Stats& b){
        for(int j=1;j<256;j++){used[j]|=b.used[j];loss[j]+=b.loss[j];}
        for(int j=0;j<8;j++){saved[j]+=b.saved[j];excluded[j]|=b.excluded[j];}
    }
};
struct Plan { Bits desc; double gain=0; };
inline Plan trie(const Stats& s,U node){
    if(node>=256)return {};
    Plan best;best.desc.put(0,2);best.gain=-2;
    U flag=s.used[node];
    if(!flag)return best;
    Plan alt;alt.desc.put(flag,2);
    alt.gain=(flag==3?0:s.loss[node])-2;
    for(U b=0;b<2;b++)if(flag&(1u<<b)){
        Plan child=trie(s,node*2+b);
        alt.gain+=child.gain;append(alt.desc,child.desc);
    }
    if(alt.gain>best.gain)return alt;
    return best;
}
inline const array<Mask,8>& library(){
    static const auto a=[](){array<Mask,8> x;for(U j=0;j<8;j++)x[j]=preset(j);return x;}();
    return a;
}
inline Plan search(const B* data,const U* probs,U n,Stats& s){
    Plan best;best.desc.put(0);best.gain=-1;
    if(n>=128){
        Stats right;
        Plan l=search(data,probs,n/2,s);
        Plan r=search(data+n/2,probs+8*(n/2),n-n/2,right);
        s.merge(right);
        if(l.gain+r.gain-2>best.gain){
            best.desc={};best.desc.put(2,2);
            append(best.desc,l.desc);append(best.desc,r.desc);
            best.gain=l.gain+r.gain-2;
        }
    }else{
        for(U i=0;i<n;i++){
            U node=1;
            for(int k=0;k<8;k++){
                U b=data[i]>>(7-k)&1,p=probs[i*8+k];
                s.used[node]|=1<<b;
                s.loss[node]+=30-log2(double(max(1u,b?p:(1u<<30)-p)));
                node=2*node+b;
            }
        }
        for(U node=1;node<256;node++)if(s.used[node])
            for(U j=0;j<8;j++){
                U flag=library()[j][node];
                if(s.used[node]&~flag)s.excluded[j]=true;
                if(flag!=3)s.saved[j]+=s.loss[node];
            }
    }
    for(U j=0;j<8;j++)if(!s.excluded[j]&&s.saved[j]-6>best.gain){
        best.gain=s.saved[j]-6;best.desc={};best.desc.put(6,3);best.desc.put(j,3);
    }
    Plan t=trie(s,1);
    if(t.gain-3>best.gain){
        best.gain=t.gain-3;best.desc={};best.desc.put(7,3);append(best.desc,t.desc);
    }
    return best;
}
#endif
inline void readTrie(Bits& in,Mask& m,U node){
    if(node>=256)return;
    U flag=in.get(2);
    if(!flag)return;
    m[node]=flag;
    for(U b=0;b<2;b++)if(flag&(1u<<b))readTrie(in,m,2*node+b);
}
struct Rules {
    struct Leaf { U end; Mask mask; };
#ifdef COMPACT_ALPHA
    Buffer<Leaf> leaves;
#else
    vector<Leaf> leaves;
#endif
    size_t at=0;
    void read(Bits& in,U pos,U n){
        Mask m;m.fill(3);
        if(in.get()){
            if(!in.get()){
                if(n<128){
#ifdef COMPACT_ALPHA
                    reject();
#else
                    throw runtime_error("short alphabet split");
#endif
                }
                read(in,pos,n/2);read(in,pos+n/2,n-n/2);return;
            }
            if(in.get())readTrie(in,m,1);
#ifdef COMPACT_ALPHA
            else m=preset(in.get(3));
#else
            else m=library()[in.get(3)];
#endif
        }
        leaves.push_back({pos+n,m});
    }
    void start(Bits& in,U pos,U n){
        leaves.clear();at=0;read(in,pos,n);
    }
    U restrictProb(U pos,U node,U p){
        while(pos>=leaves.at(at).end)++at;
        U f=leaves[at].mask[node];
        return f==3?p:f==1?0:1u<<30;
    }
};
static Rules decoder{};
#ifdef COMPACT_ALPHA
static constexpr bool enabled=true;
#else
static bool enabled=false;
#endif
static U remaining=0,offset=0;
static W implied=0;
#ifdef COMPACT_ALPHA
inline void begin(Bits& bits){decoder.start(bits,offset,remaining);}
#else
static const bool trace=getenv("MINARC_ALPHABET_TRACE")!=nullptr;
inline void begin(Bits& bits){
    W first=bits.pos;
    decoder.start(bits,offset,remaining);
    if(trace)cerr<<"rules "<<offset<<" "<<first<<" "<<bits.pos<<'\n';
}
#endif
}
