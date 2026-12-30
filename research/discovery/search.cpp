#include "../../core/codec.h"
#include "switch_error.h"

struct Event { U q, tag; };
using Plan = array<U,4>; // three parity masks and depth
constexpr U one=1u<<30;
constexpr U window=8192*8;

static void init(Correction& c, Plan m) {
    c.a=m[0]; c.b=m[1]; c.c=m[2]; c.depth=m[3];
}

// Score a sampled set of two-window pairs. The second window measures
// the cost of retaining state from the preceding window vs cold restart.
static double loss(U p, U bit) {
    return 30-log2(double(bit?p:one-p));
}
struct Impact { double bits=0, tail=0; W sampled=0, suffix=0; };
static Impact evaluate(const vector<Event>& events,Plan m,U stride) {
    Impact v;
    for(size_t start=0;start<events.size();start+=2*window*stride){
        Correction warm{}, cold{};
        init(warm,m);init(cold,m);
        for(size_t i=start;i<min(events.size(),start+2*window);i++){
            auto [q,tag]=events[i];
            U b=tag&1;
            double cost=loss(warm.predict(q),b);
            warm.learn(b);
            v.bits+=cost-loss(q,b); ++v.sampled;
            if(i>=start+window){
                v.tail+=cost-loss(cold.predict(q),b);
                cold.learn(b); ++v.suffix;
            }
        }
    }
    return v;
}

// Search GF(2) annihilators of orders 3 and 4 on a fixed lag alphabet.
// A parity vanishes where the selected prediction errors cancel.
static vector<Plan> search(const vector<Event>& events) {
    vector<U> lags{0,1,2,3,4,7,8,15,16,23,24,31};
    vector<pair<double,U>> ranked;
    for(U s=1;s<(1u<<lags.size());s+=2){
        int terms=__builtin_popcount(s);
        if(terms<3 || terms>4) continue;
        U mask=0;
        for(U j=0;j<lags.size();j++) if(s>>j&1)mask|=1u<<lags[j];
        // Sample every 32nd byte. History is built from the true raw
        // forecast errors at the original lags, including skipped bits.
        double errors[2]={}, variance[2]={};
        for(size_t i=0;i<events.size();i+=256){
            U h=0;
            for(U k=1;k<=32 && k<=i;k++){
                auto e=events[i-k];
                h|=((e.tag&1)^(e.q>one/2))<<(k-1);
            }
            for(U k=0;k<8;k++){
                auto e=events[i+k];
                U id=__builtin_parity(h&mask), miss=(e.tag&1)^(e.q>one/2);
                double p=double(min(e.q,one-e.q))/one;
                errors[id]+=miss-p; variance[id]+=p*(1-p);
                h=2*h+miss;
            }
        }
        double score=0;
        for(int j=0;j<2;j++)score+=errors[j]*errors[j]/(16+variance[j]);
        ranked.emplace_back(-score,mask);
    }
    sort(ranked.begin(),ranked.end());
    ofstream log("masks");
    for(auto [cost,mask]:ranked) log<<mask<<" "<<setprecision(16)<<-cost<<"\n";
    U a=ranked[0].second,b=ranked[1].second,c=ranked[2].second;
    return {{0,0,0,0},{129,0,0,1},{a,0,0,1},{a,b,c,1},{a,0,0,2},{a,b,c,2}};
}

static void encode(const vector<Event>& events,Plan m,U width,string name){
    Correction c{};init(c,m);
    AC ac;
    int prev=4;
    U tags=0;
    for(U i=0;i<events.size();i++){
        auto [q,tag]=events[i];
        int choice=tag>>1;
        if(i%(8*width)==0){
            if(prev!=4){
                ++ac.pending; ac.emit(ac.lo>>30);
                ac.lo=0; ac.hi=~0u;
                ac.b.put(choice!=prev);++tags;
            }
            if(choice!=prev){ ac.b.put(choice,2);tags+=2; }
            prev=choice;
        }
        if(choice!=prev)throw runtime_error("schedule");
        ac.code<false>(c.predict(q),tag&1);
        c.learn(tag&1);
    }
    ac.finish();
    ofstream file(name,ios::binary);
    file.write((char*)ac.b.v.data(),ac.b.v.size());
    if(!file)throw runtime_error("output");
    cout<<tags<<" "<<ac.b.pos<<" ";
}

int main(int argc,char**argv) {
    if(argc!=2) return 2;
    ifstream in("decisions",ios::binary|ios::ate);
    if(!in || in.tellg()<=0 || size_t(in.tellg())%64) return 2;
    vector<Event> events(size_t(in.tellg())/8);
    in.seekg(0);
    if(!in.read((char*)events.data(),events.size()*8))return 3;
#ifdef SEARCH_CALIBRATION
    ifstream masks("masks");
    U a,b,c;
    double rank;
    if(!(masks>>a>>rank>>b>>rank>>c>>rank))return 3;
    int idx=0;
    ofstream tuned("calibration");
    for(auto plan:vector<Plan>{{a,0,0,1},{a,b,c,1}}){
        for(U limit:{4096,16384,32768}){
            for(U prior:{4,8,16,32,64}){
                if(limit==4096 && prior==16)continue;
                discoveryPrior=prior;
                discoveryLimit=limit;
                auto t=clock();
                encode(events,plan,stoul(argv[1]),"tuned"+to_string(idx++));
                for(U m:plan)tuned<<m<<" ";
                tuned<<prior<<" "<<limit<<" "<<double(clock()-t)/CLOCKS_PER_SEC<<endl;
            }
        }
    }
#else
    auto plans=search(events);
    ofstream result("routes");
    result<<setprecision(16);
    for(U j=0;j<plans.size();j++){
        auto m=plans[j];
        for(U x:m)result<<x<<" ";
        auto start=clock();
        auto sample=evaluate(events,m,8);
        auto mid=clock();
        auto exact=evaluate(events,m,1);
        auto end=clock();
        encode(events,m,stoul(argv[1]),"stream"+to_string(j));
        auto done=clock();
        result<<sample.bits<<" "<<sample.tail<<" "<<sample.sampled<<" "<<sample.suffix<<" "
              <<exact.bits<<" "<<exact.tail<<" "<<exact.sampled<<" "<<exact.suffix<<" "
              <<double(mid-start)/CLOCKS_PER_SEC<<" "<<double(end-mid)/CLOCKS_PER_SEC
              <<" "<<double(done-end)/CLOCKS_PER_SEC<<endl;
    }
#endif
}
