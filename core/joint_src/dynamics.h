#pragma once
namespace dynamics {
constexpr U mode=jx::dynamics, kinds=8, limit=4;
// Each prefix is formed only from bits already decoded.
static U address(U k,U history,U key,U q){
    U bit=(key>>8)&7,bin=q>>11;
    switch(k){
    case 0:return (history&255)*8+bit;
    case 1:return (history&4095)*8+bit;
    case 2:return (history&255)*32+bin;
    case 3:return (history&65535);
    case 4:return ((key>>4)&1023)*32+bin;
    case 5:return ((key>>4)&15)*4096+(history&4095);
    case 6:return (key&16383);
    default:return (history&31)*256+((key>>4)&15)*8+bit;
    }
}
struct Rule {
    B k,a,b,d; // endpoint learning rates and decay in units of 1/4096
    U index=0,rate=0;
    vector<int> state;
    Rule(B kind,B lo,B hi,B decay):k(kind),a(lo),b(hi),d(decay),
        state(1+address(kind,~0u,32767,65535)){}
    int get(U history,U key,U q){
        index=address(k,history,key,q);
        U confidence=abs(int(q)-32768);
        rate=(a*(32768-confidence)+b*confidence+16384)>>15;
        return state[index];
    }
    void update(int err){
        int &w=state[index];
        w=clamp(w+(int(rate)*err/256)-(int(d)*w/4096),-524288,524288);
    }
};
struct Model {
    vector<Rule> rules;
    U history=0,p=0;
    U predict(U q,U key){
        int sum=unit;
        for(auto &r:rules)sum+=r.get(history,key,q);
        return p=odds(q,clamp(sum,int(unit/2),int(2*unit)));
    }
    void learn(int bit){
        for(auto &r:rules)r.update(bit*65536-int(p));
        history=history*2+bit;
    }
    void parse(Bytes &packet){
        require(!packet.empty() && packet[0] && packet[0]<=limit);
        U end=1+4*packet[0];
        require(packet.size()>=end+5);
        for(U i=1;i<end;i+=4){
            require(packet[i]<kinds);
            rules.emplace_back(packet[i],packet[i+1],packet[i+2],packet[i+3]);
        }
        packet.erase(packet.begin(),packet.begin()+end);
    }
};
#ifndef JX_READ
using Params=array<double,3>;
struct Score {double loss=0;Params g{},f{};};
static Score fit(const vector<Event> &data,U k,Params x){
    struct Cell {double w=0;Params j{};};
    vector<Cell> bank(1+address(k,~0u,32767,65535));
    U history=0;
    Score s;
    for(auto e:data){
        auto &c=bank[address(k,history,e.key(),e.q())];
        double u=abs(int(e.q())-32768)/32768.,rate=x[0]*(1-u)+x[1]*u;
        double m=1+c.w,a=e.q()*m,p=a/(65536-e.q()+a),err=e.y()-p;
        s.loss+=log((65536-e.q()+a)/65536.)-e.y()*log(m);
        Params direct{(1-u)*err,u*err,-c.w};
        for(int i=0;i<3;i++){
            double z=c.j[i]/m;
            s.g[i]-=err*z;s.f[i]+=p*(1-p)*z*z;
            c.j[i]=(1-x[2])*c.j[i]+direct[i]-rate*p*(1-p)*z;
        }
        c.w+=(rate*err-x[2]*c.w);
        if(abs(c.w)>=.5){c.w=clamp(c.w,-.5,.5);c.j.fill(0);}
        history=2*history+e.y();
    }
    return s;
}
using Term=array<B,4>;
static Bytes encode(const vector<Event>& data,const vector<Term>& program){
    Bytes desc{B(program.size())};
    Model model;
    for(auto t:program){
        desc.insert(desc.end(),t.begin(),t.end());
        model.rules.emplace_back(t[0],t[1],t[2],t[3]);
    }
    AC ac;
    for(auto e:data){
        ac.code<false>(model.predict(e.q(),e.key())<<14,e.y());
        model.learn(e.y());
    }
    auto body=finish(ac);desc.insert(desc.end(),body.begin(),body.end());
    return desc;
}
// The smooth model proposes coefficients. Only integer replay sets prices.
static pair<double,Term> propose(const vector<Event>& data,B k,int passes){
    Params x{.005,.012,.0005};
    pair<double,Term> best{INFINITY,{}};
    for(int pass=0;pass<passes;pass++){
        auto s=fit(data,k,x);
        Term term{k};
        for(int i=0;i<3;i++){
            term[i+1]=B(round(x[i]*4096));
            x[i]=clamp(x[i]-.45*s.g[i]/(10000+s.f[i]),0.,255./4096);
        }
        best=min(best,make_pair(s.loss,term));
    }
    return best;
}
template<class Submit>
static void optimize(const vector<Event>& data,Submit submit,bool full=true){
    vector<Event> sample(data.begin(),data.begin()+min<size_t>(data.size(),1<<20));
    vector<pair<double,Term>> ranked;
    for(B k=0;k<kinds;k++)ranked.push_back(propose(sample,k,6));
    sort(ranked.begin(),ranked.end());
    vector<Term> program;
    for(auto [loss,t]:ranked){
        if(program.size()==limit)break;
        if(!program.empty() && loss>=0)break;
        program.push_back(t);
        submit(mode,encode(data,program));
    }
    // Refit the strongest single context to avoid prefix selection bias.
    if(full && data.size()>sample.size()){
        auto tuned=propose(data,program.front()[0],5).second;
        if(tuned!=program.front())submit(mode,encode(data,{tuned}));
    }
}
#endif
}
