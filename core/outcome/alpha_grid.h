// Buffer at most one region of forecasts. Search uses forecast 0 to estimate
// gains. Compare exact terminated lengths separately for all four forecasts.
struct AlphaGrid {
    Grid grid{alphabet::spanBytes};
    vector<Forecasts> predictions;
    vector<U> base;
    vector<array<U,4>> prices;
    void add(U i,int k,const Forecasts& f,const vector<B>& src,const Grid& prior,derived::DerivedGrid* extra){
        predictions.push_back(f);base.push_back(f[0]);
        if(k!=7||((i+1)%grid.width&&i+1!=src.size()))return;
        U n=base.size()/8;
        auto data=src.data()+i+1-n;
        alphabet::Stats stats;
        auto plan=alphabet::search(data,base.data(),n,stats);
        alphabet::Rules rules;
        grid.rows.emplace_back();
        auto& row=grid.rows.back();
        for(auto& a:row)alphabet::append(a.b,plan.desc);
        W price=plan.desc.pos;
        plan.desc.pos=0;
        rules.start(plan.desc,0,n);
        if(price!=plan.desc.pos)throw runtime_error("alphabet price mismatch");
        for(U j=0;j<n;j++){
            U node=1;
            for(U l=0;l<8;l++){
                int y=data[j]>>(7-l)&1;
                for(int z=0;z<4;z++){
                    U p=rules.restrictProb(j,node,predictions[8*j+l][z]);
                    if((p==0&&y)||(p==(1u<<30)&&!y))throw runtime_error("invalid rule");
                    row[z].code<false>(p,y);
                }
                node=2*node+y;
            }
        }
        prices.emplace_back();
        for(int z=0;z<4;z++){
            auto& a=row[z];auto& b=prior.rows.back()[z];
            prices.back()[z]=price;
            if(b.b.pos+b.pending+1<=a.b.pos+a.pending){
                a.lo=b.lo;a.hi=b.hi;a.pending=b.pending;
                a.b={};a.b.put(0);alphabet::append(a.b,b.b);
                prices.back()[z]=1;
            }
        }
        if(extra)extra->region(data,n,predictions,row,prices.back());
        predictions.clear();base.clear();
    }
};
