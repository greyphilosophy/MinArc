#pragma once
namespace gradient {
constexpr U mode=jx::gradient,N=6;
using Keys=array<U,N>;
using Rates=array<B,N>;
// Disjoint banks. Share evidence between contexts at different resolutions.
static Keys indices(U key,U q){
    U bit=(key>>8)&7,prev=(key>>11)&7,depth=(key>>4)&15,bin=q>>11;
    return {bit,8+bin,40+depth*32+bin,552+prev*8+bit,
            616+((key&255)*8+bit),2664+prev*256+bit*32+bin};
}
constexpr U slots=4712;
struct Learner {
    Rates rate{};
    int w[slots]{};
    Keys keys{};
    U prediction=0;
    U predict(U q,U key){
        keys=indices(key,q);
        int v=unit;
        for(U j:keys)v+=w[j];
        return prediction=odds(q,clamp(v,int(unit/2),int(unit*2)));
    }
    void learn(int y){
        constexpr int lim=3*unit/8;
        int err=y*65536-int(prediction);
        for(U i=0;i<N;i++){
            int &a=w[keys[i]];
            a=clamp(a+rate[i]*err/1024,-lim,lim);
        }
    }
    void parse(Bytes &packet){
        require(packet.size()>=N+5);
        copy_n(packet.begin(),N,rate.begin());
        packet.erase(packet.begin(),packet.begin()+N);
    }
};
#ifndef JX_READ
using Vec=array<double,N>;
struct State {double w=0;Vec d{};};
struct Result {Vec g{},f{};array<Vec,N> cross{};};
// Forward Jacobian of *all* active weights with respect to every rate.
template<bool full=false> static Result sensitivity(const vector<Event> &data,const Vec &eta){
    vector<State> bank(slots);
    Result res;
    for(auto e:data){
        auto keys=indices(e.key(),e.q());
        Vec z{};
        double m=1;
        for(U j:keys){
            m+=bank[j].w;
            for(U k=0;k<N;k++)z[k]+=bank[j].d[k];
        }
        if(m<=.5||m>=2){z.fill(0);m=clamp(m,.5,2.);}
        double a=e.q()*m,p=a/(a+65536-e.q()),err=e.y()-p,h=p*(1-p);
        if constexpr(full){
            for(U i=0;i<N;i++)for(U j=0;j<=i;j++)
                res.cross[i][j]+=h*(z[i]/m)*(z[j]/m);
        }
        for(U k=0;k<N;k++){
            double t=z[k]/m;
            res.g[k]-=err*t;
            res.f[k]+=h*t*t;
            z[k]=h*t;
        }
        for(U i=0;i<N;i++){
            auto &s=bank[keys[i]];
            s.w+=eta[i]*err;
            if(s.w<=-.375||s.w>=.375){
                s.w=clamp(s.w,-.375,.375);s.d.fill(0);
            }else{
                for(U k=0;k<N;k++)s.d[k]-=eta[i]*z[k];
                s.d[i]+=err;
            }
        }
    }
    if constexpr(full)
        for(U i=0;i<N;i++)for(U j=0;j<i;j++)res.cross[j][i]=res.cross[i][j];
    return res;
}
template<class Submit> static Rates optimize(const vector<Event> &data,Submit submit){
    Vec eta;eta.fill(8./16384);
    vector<Rates> seen;
    Rates seed{};size_t shortest=SIZE_MAX;
    for(int pass=0;pass<5;pass++){
        auto s=sensitivity(data,eta);
        Rates r{};
        for(U i=0;i<N;i++){
            cerr<<"jacobian "<<pass<<" "<<i<<" "<<setprecision(12)<<eta[i]<<" "<<s.g[i]<<" "<<s.f[i]<<"\n";
            eta[i]=clamp(eta[i]-.65*s.g[i]/(1+s.f[i]),0.,255./16384);
            r[i]=B(round(eta[i]*16384));
        }
        if(find(seen.begin(),seen.end(),r)!=seen.end())continue;
        seen.push_back(r);
        Learner model;model.rate=r;
        AC ac;
        for(auto e:data){
            ac.code<false>(model.predict(e.q(),e.key())<<14,e.y());
            model.learn(e.y());
        }
        auto stream=finish(ac);
        cerr<<"learned "<<pass;
        for(B b:r)cerr<<" "<<int(b);
        cerr<<" "<<stream.size()<<"\n";
        Bytes packet(r.begin(),r.end());
        packet.insert(packet.end(),stream.begin(),stream.end());
        if(packet.size()<shortest){shortest=packet.size();seed=r;}
        submit(move(packet));
    }
    return seed;
}
#endif
}
