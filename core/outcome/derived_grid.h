#pragma once
namespace derived {
struct Costs {
    double loss[4]={};
    bool bad[4]={};
};
inline alphabet::Plan search(const B* data,const Hint* hints,const U* probabilities,U n,Costs& c){
    alphabet::Plan best;
    best.desc.put(0);best.gain=-1;
    if(n>=128){
        Costs right;
        auto l=search(data,hints,probabilities,n/2,c);
        auto r=search(data+n/2,hints+8*(n/2),probabilities+8*(n/2),n-n/2,right);
        for(int j=0;j<4;j++){c.bad[j]|=right.bad[j];c.loss[j]+=right.loss[j];}
        if(l.gain+r.gain-2>best.gain){
            best.desc={};best.desc.put(2,2);
            alphabet::append(best.desc,l.desc);alphabet::append(best.desc,r.desc);
            best.gain=l.gain+r.gain-2;
        }
    }else{
        for(U i=0;i<8*n;i++){
            U b=data[i/8]>>(7-i%8)&1;
            U q=b?probabilities[i]:ONE-probabilities[i];
            double saved=30-log2(double(max(1u,q)));
            for(U j=0;j<4;j++){
                U m=hints[i].branch(j);
                if(m==1||m==2){
                    if(m!=1+b)c.bad[j]=true;
                    c.loss[j]+=saved;
                }
            }
        }
    }
    for(U j=0;j<4;j++)if(!c.bad[j]&&c.loss[j]-4>best.gain){
        best.gain=c.loss[j]-4;best.desc={};best.desc.put(3,2);best.desc.put(j,2);
    }
    return best;
}
struct DerivedGrid {
    Grid grid{alphabet::spanBytes};
    vector<Hint> hints;
    vector<array<U,4>> prices;
    // The existing alphabet mask has priority. Estimate
    // forced decisions. Retain a zero-overlay candidate at every region.
    void region(const B* data,U n,const vector<Forecasts>& predictions,
                const Grid::Row& old,const array<U,4>& oldPrices){
        grid.rows.emplace_back();
        auto& chosen=grid.rows.back();
        prices.emplace_back();
        vector<U> probs;
        probs.reserve(8*n);
        for(auto& f:predictions)probs.push_back(f[0]);
        Costs c;
        auto plan=search(data,hints.data(),probs.data(),n,c);
        for(int z=0;z<4;z++){
            auto& prior=old[z];U len=oldPrices[z];
            auto& winner=chosen[z];
            winner.lo=prior.lo;winner.hi=prior.hi;winner.pending=prior.pending;
            winner.b.put(0,2);alphabet::append(winner.b,prior.b);
            prices.back()[z]=len+2;
            Bits original;
            for(U i=0;i<len;i++)original.put((prior.b.v[i/8]>>(7-i%8))&1);
            for(int hardMode=0;hardMode<=int(plan.desc.pos>1);hardMode++){
                for(int soft=1-hardMode;soft<=1;soft++){
                    AC a;
                    a.b.put(soft);
                    if(hardMode)alphabet::append(a.b,plan.desc);
                    else a.b.put(0);
                    alphabet::append(a.b,original);
                    W rate=a.b.pos;
                    Bits parser=a.b;parser.pos=0;
                    Overlay rules;rules.begin(parser,0,n);
                    alphabet::Rules priorRules;priorRules.start(parser,0,n);
                    if(parser.pos!=rate)throw runtime_error("history syntax mismatch");
                    for(U j=0;j<n;j++){
                        U node=1;
                        for(U k=0;k<8;k++){
                            U at=8*j+k, y=(data[j]>>(7-k))&1;
                            U p=rules.apply(j,hints[at],predictions[at][z]);
                            p=priorRules.restrictProb(j,node,p);
                            if((p==0&&y)||(p==ONE&&!y))throw runtime_error("invalid history");
                            a.code<false>(p,y);
                            node=2*node+y;
                        }
                    }
                    if(a.b.pos+a.pending<winner.b.pos+winner.pending){
                        winner=move(a);prices.back()[z]=rate;
                    }
                }
            }
        }
        hints.clear();
    }
};
}
