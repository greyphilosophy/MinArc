#pragma once
// Short descriptions of the six mode-17 rates. No change to the learner.
namespace geometry {
using gradient::Rates;
constexpr U mode=jx::geometry;
constexpr B grid[]={0,1,2,3,4,5,6,7,8,9,10,12,16,24,32,64};

// 0..63: a bit per full-byte rate, otherwise a four-bit grid index.
// 64..127: two row factors and three column factors. 128..191: sparse.
static Rates unpack(Bytes &packet){
    require(packet.size()>=6 && packet[0]<192);
    U tag=packet[0],pos=1;
    Rates r{};
    auto take=[&](){require(pos+5<packet.size());return U(packet[pos++]);};
    if(tag<64){
        U pool=0,bits=0;
        for(U i=0;i<6;i++){
            U n=(tag>>i&1)?8:4;
            if(bits<n){pool|=take()<<bits;bits+=8;}
            r[i]=n==4?grid[pool&15]:B(pool);
            pool>>=n;bits-=n;
        }
        require(!pool);
    }else if(tag<128){
        U a=(tag>>3)&7,b=1+(tag&7);
        for(U i=0;i<3;i++){
            U x=take();
            require(max(a,b)*x<=255);
            r[i]=a*x;r[i+3]=b*x;
        }
    }else{
        for(U i=0;i<6;i++)if(tag>>i&1){
            r[i]=take();require(r[i]);
        }
    }
    packet.erase(packet.begin(),packet.begin()+pos);
    return r;
}

#ifndef JX_READ
using gradient::Vec;
struct Description {U mode;Bytes bytes;};
static Description describe(const Rates &r){
    Description best{gradient::mode,Bytes(r.begin(),r.end())};
    auto offer=[&](const Bytes &v){if(v.size()<best.bytes.size())best={mode,v};};
    Bytes sparse{128};
    for(U i=0;i<6;i++)if(r[i]){sparse[0]|=1<<i;sparse.push_back(r[i]);}
    offer(sparse);
    for(U a=0;a<8;a++)for(U b=1;b<=8;b++){
        Bytes v{B(64+8*a+b-1)};
        for(U i=0;i<3;i++){
            U x=r[i+3]/b;
            if(a*x!=r[i] || b*x!=r[i+3])break;
            v.push_back(x);
        }
        if(v.size()==4)offer(v);
    }
    Bytes v{0}; U pool=0,bits=0;
    for(U i=0;i<6;i++){
        auto p=find(begin(grid),end(grid),r[i]);
        bool wide=p==end(grid);
        if(wide)v[0]|=1<<i;
        pool|=U(wide?r[i]:p-begin(grid))<<bits;
        bits+=wide?8:4;
        if(bits>=8){v.push_back(B(pool));bits-=8;pool>>=8;}
    }
    if(bits)v.push_back(B(pool));
    offer(v);
    return best;
}

// Damped full empirical Fisher of the smooth recurrence, in rate-byte
// coordinates. This is a local proposal model, never a coder price.
struct Quadratic {
    Vec at,g;
    array<Vec,6> h;
    Quadratic(const vector<Event>& data,Vec x):at(x){
        for(double &v:x)v/=16384;
        auto s=gradient::sensitivity<true>(data,x);
        for(U i=0;i<6;i++){
            g[i]=s.g[i]/16384;
            for(U j=0;j<6;j++)h[i][j]=s.cross[i][j]/(16384.*16384.);
            h[i][i]+=0.05*(1+h[i][i]);
        }
    }
    double slope(const Vec &x,U i)const{
        double d=g[i];
        for(U j=0;j<6;j++)d+=h[i][j]*(x[j]-at[j]);
        return d;
    }
    double bits(const Rates &r)const{
        Vec x;copy(r.begin(),r.end(),x.begin());
        double s=0;
        for(U i=0;i<6;i++)s+=(x[i]-at[i])*(g[i]+slope(x,i));
        return s/(2*log(2.));
    }
    // Box-constrained coordinate minimization with masked coordinates fixed at zero.
    Vec solve(U mask)const{
        Vec x=at;
        for(U i=0;i<6;i++)if(!(mask>>i&1))x[i]=0;
        for(U t=0;t<16;t++)for(U i=0;i<6;i++)if(mask>>i&1)
            x[i]=clamp(x[i]-slope(x,i)/h[i][i],0.,255.);
        return x;
    }
    // Minimize along each shared column of the 2 x 3 rank-one rate tensor.
    Rates tensor(U a,U b)const{
        Vec x{};
        for(U t=0;t<16;t++)for(U i=0;i<3;i++){
            U j=i+3;
            double d=a*slope(x,i)+b*slope(x,j);
            double k=a*a*h[i][i]+2*a*b*h[i][j]+b*b*h[j][j];
            double u=clamp(round(x[j]/b-d/k),0.,double(255/max(a,b)));
            x[i]=a*u;x[j]=b*u;
        }
        Rates r;copy(x.begin(),x.end(),r.begin());return r;
    }
};
static Rates rounded(const Vec &x){
    Rates r;
    for(U i=0;i<6;i++)r[i]=B(round(x[i]));
    return r;
}

template<class Submit> static void optimize(const vector<Event>& data,Rates seed,Submit submit){
    // Multiple descriptions of one vector always yield the same stream.
    set<Rates> seen;
    auto price=[&](const char *family,Rates r){
        if(!seen.insert(r).second)return;
        auto d=describe(r);
        gradient::Learner l;l.rate=r;
        AC ac;
        for(auto e:data){
            ac.code<false>(l.predict(e.q(),e.key())<<14,e.y());
            l.learn(e.y());
        }
        auto body=finish(ac);
        cerr<<"geometry "<<family<<" "<<d.mode<<" "<<d.bytes.size()<<" "<<body.size();
        for(B v:r)cerr<<" "<<U(v);
        cerr<<"\n";
        d.bytes.insert(d.bytes.end(),body.begin(),body.end());
        submit(d.mode,move(d.bytes));
    };
    price("seed",seed);
    Vec x;copy(seed.begin(),seed.end(),x.begin());
    for(U pass=0;pass<3;pass++){
        Quadratic q(data,x);
        x=q.solve(63);
        price("fisher",rounded(x));
        if(pass!=2)continue;
        // For each descriptor length keep the best predicted fits. Use
        // full cross terms even for single-bank rounding choices.
        using Score=pair<double,Rates>;
        map<Rates,double> candidates;
        auto record=[&](Rates r){return candidates.emplace(r,q.bits(r)).first->second;};
        Score sparse{INFINITY,{}},tensor=sparse,mixed=sparse;
        for(U mask=0;mask<64;mask++){
            Rates r=rounded(q.solve(mask));
            double loss=record(r);
            if(mask!=63 && r!=rounded(x))sparse=min(sparse,Score{loss,r});
            r=q.tensor(mask/8,1+mask%8);
            tensor=min(tensor,Score{record(r),r});
            // For every width mask enumerate both neighbors on each grid.
            Rates lo{},hi{};
            for(U i=0;i<6;i++){
                if(mask>>i&1){lo[i]=floor(x[i]);hi[i]=ceil(x[i]);}
                else{
                    auto p=lower_bound(begin(grid),end(grid),x[i]);
                    hi[i]=p==end(grid)?grid[15]:*p;
                    lo[i]=p==begin(grid)||x[i]==hi[i]?hi[i]:p[-1];
                }
            }
            for(U side=0;side<64;side++){
                for(U i=0;i<6;i++)r[i]=(side>>i&1)?hi[i]:lo[i];
                loss=record(r);
                if(mask!=63 && r!=rounded(x))
                    mixed=min(mixed,Score{loss+8*describe(r).bytes.size(),r});
            }
        }
        if(isfinite(sparse.first))price("support",sparse.second);
        price("tensor",tensor.second);
        if(isfinite(mixed.first))price("precision",mixed.second);
        vector<Score> frontier;
        double floorLoss=INFINITY;
        for(auto &[r,loss]:candidates){
            floorLoss=min(floorLoss,loss);
            frontier.emplace_back(loss+8*describe(r).bytes.size(),r);
        }
        // Within one predicted byte of the best fit, find the shortest
        // description, then the least loss. Also price four MDL neighbors.
        sort(frontier.begin(),frontier.end());
        tuple<size_t,double,Rates> near{7,INFINITY,{}};
        for(auto &[r,loss]:candidates)if(loss<=floorLoss+8)
            near=min(near,make_tuple(describe(r).bytes.size(),loss,r));
        price("near",get<2>(near));
        for(U i=0;i<min<size_t>(4,frontier.size());i++)price("mdl",frontier[i].second);
        cerr<<"geometry_pool "<<candidates.size()<<" "<<floorLoss<<" "<<get<1>(near)<<"\n";
    }
}
#endif
}
