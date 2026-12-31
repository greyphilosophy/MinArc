#pragma once
#include "../codec.h"
#include "../online_model.h"
#include "../general_experts.h"

// Sparse order-8 byte trie. Exclude symbols already offered by longer
// suffixes. Stop increasing counts below the first matching suffix.
struct BytePPM {
    struct Node { U child=0,next=0; uint16_t count=0; B symbol=0; };
    static constexpr U depth=8, limit=1<<22;
    vector<Node> nodes;
    U path[depth+2]{}, live=0, mass[512]{}, support=0;
    explicit BytePPM(U n) {
        nodes.reserve(min(limit,1+n*(depth+1)));
        nodes.emplace_back();
    }
    void predict(){
        fill(mass+256,mass+512,0u);
        U left=1<<24, unknown=256;
        support=0;
        for(int k=live;k>=0 && unknown && left;k--){
            U head=nodes[path[k]].child, fresh=0,total=0, ids[256];
            for(U j=head;j;j=nodes[j].next){
                const Node &v=nodes[j];
                if(!mass[256+v.symbol]){
                    ids[fresh++]=j;
                    total+=2*v.count-1;
                }
            }
            if(!fresh)continue;
            if(!support)support=k+1;
            unknown-=fresh;
            U den=total+(unknown?fresh:0);
            for(U t=0;t<fresh;t++){
                auto &v=nodes[ids[t]];
                mass[256+v.symbol]=max(1u,U(W(left)*(2*v.count-1)/den));
            }
            left=U(W(left)*fresh/den);
        }
        U floorMass=unknown?max(1u,left/unknown):1;
        for(U j=256;j<512;j++)if(!mass[j])mass[j]=floorMass;
        for(int j=255;j;j--)mass[j]=mass[2*j]+mass[2*j+1];
    }
    int probability(U prefix)const{
        return clamp(int((W(mass[2*prefix+1])*65536+mass[prefix]/2)/mass[prefix]),1,65535);
    }
    void add(B value){
        if(nodes.size()+depth+1>limit){
            nodes.resize(1);nodes[0]={};live=0;
        }
        bool update=true;
        for(int k=live;k>=0;k--){
            U parent=path[k],head=nodes[parent].child,j=head;
            while(j && nodes[j].symbol!=value)j=nodes[j].next;
            if(!j){
                j=nodes.size();nodes.push_back({0,head,1,value});
                nodes[parent].child=j;
            }else if(update){
                if(nodes[j].count<65535)++nodes[j].count;
                update=false;
            }
            path[k+1]=j;
        }
        live=min(live+1,depth);
    }
};

static int stretch(int q){
    auto log16=[](U x){int k=31-__builtin_clz(x);return 16*k+int((x<<4)>>k)-16;};
    q=clamp(q,1,65535);
    return log16(q)-log16(65536-q);
}

// Five OCX1 banks plus thirteen conditional residual banks. The original
// OCX1 mixer learns from its own error even when the correction wins.
struct JointExpert : Experts {
    struct Gate {int w[8]{};};
    Gate gates[13][512]{};
    Gate *used[13];
    BytePPM ppm;
    U byte=0,errors=0,history=0,cls=0,token=0;
    int features[8]{},native=0,pp=0,mixed=0;
    AC *plain=nullptr,*base=nullptr;
    explicit JointExpert(U n):ppm(n){}
    void start(const B *p,U i,U h,U word,U prev,U classes){
        Experts::start(p,i,h,word,prev,classes);
        ppm.predict();cls=classes;token=word;
    }
    int forecast(int z,int q,const int *teacher,U pre,int depth,int k,bool active){
        native=Experts::forecast(z,q,teacher,pre,depth,k,active);
        pp=ppm.probability(pre);
        int a=stretch(native),b=stretch(pp);
        U confidence=abs(a)>>4,order=ppm.support,disagree=(native>=32768)!=(pp>=32768);
        U ix[]={0,pre,U(k),order*16+U(depth),errors,history,cls,token,
                confidence*16+order,disagree*256+pre,disagree*128+(errors&127),
                left+256*active,(history>>8)^pre};
        int f[]={b-a,a,stretch(q)-a,teacher[23],teacher[depth],16,
                 a>=0?16:-16,disagree?b:0};
        copy(f,f+8,features);
        int sum=0;
        for(int i=0;i<13;i++){
            auto &g=gates[i][ix[i]&511];used[i]=&g;
            for(int j=0;j<8;j++)sum+=g.w[j]*f[j];
        }
        // Start with a small fixed PPM contribution before training.
        mixed=prob[4096+clamp(14*a+2*b+(sum>>12),-4096,4096)];
        return mixed;
    }
    void update(int bit,int,int teacher){
        if(plain)plain->code<false>(U(pp)<<14,bit);
        if(base)base->code<false>(U(native)<<14,bit);
        for(int j=0;j<8;j++){
            int change=((bit*65536-mixed)*features[j]+262144)>>19;
            for(auto g:used)g->w[j]=clamp(g->w[j]+change,-8192,8192);
        }
        Experts::update(bit,native,teacher);
        errors=2*errors+(bit!=(native>=32768));
        history=2*history+bit;
        byte=2*byte+bit;
        if(byte>=256){ppm.add(B(byte));byte=1;}
    }
};

using Bytes=vector<B>;
static void require(bool ok){if(!ok)throw runtime_error("invalid joint packet");}
static Bytes finish(AC &ac){ac.finish();return move(ac.b.v);}
static void init(AC &ac,Bytes input){
    ac.b.v=move(input);ac.x=ac.b.get(32);
}
static Bytes ppmCodec(Bytes input,U n,bool decode){
    BytePPM model(n);AC ac;
    if(decode){init(ac,move(input));input.assign(n,0);}
    for(B &value:input){
        model.predict();U prefix=1;
        for(int k=7;k>=0;k--){
            U q=U(model.probability(prefix))<<14;
            U bit=decode?ac.code<true>(q):ac.code<false>(q,(value>>k)&1);
            prefix=2*prefix+bit;
        }
        value=B(prefix);model.add(value);
    }
    if(decode){ac.check_end();return input;}
    return finish(ac);
}

// A single pass over a representation produces all three complete streams.
static array<Bytes,3> predictAll(const Bytes &raw){
    memset(weights,0,sizeof(weights));
    Bytes data(pad);data.insert(data.end(),raw.begin(),raw.end());
    vector<Cell> cells(1<<25);vector<U> last(1<<21);
    auto expert=make_unique<JointExpert>(raw.size());
    expert->byte=1;
    AC teacher,mix,base,plain;
    expert->plain=&plain;expert->base=&base;
    online_model<false>(data,teacher,cells,last,expert.get(),&mix);
    return {finish(base),finish(plain),finish(mix)};
}

static Bytes decodeStream(Bytes packet,U n,U mode){
    if(mode==1)return ppmCodec(move(packet),n,true);
    require(mode==0||mode==2);
    memset(weights,0,sizeof(weights));
    Bytes data(pad+n);
    vector<Cell> cells(1<<25);vector<U> last(1<<21);
    AC ac;init(ac,move(packet));
    if(mode==0){
        auto expert=make_unique<Experts>();
        online_model<true>(data,ac,cells,last,expert.get());
    }else{
        auto expert=make_unique<JointExpert>(n);expert->byte=1;
        online_model<true>(data,ac,cells,last,expert.get());
    }
    ac.check_end();data.erase(data.begin(),data.begin()+pad);return data;
}
