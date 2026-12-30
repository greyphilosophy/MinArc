#pragma once
// Encoder only. A Walsh transform scores every parity of the causal key
// by the directional derivative at zero. Select eight independent masks.
namespace fit {
using I=int64_t;
static Calibrator discover(const vector<Event>& events){
    vector<I> g(32768);
    for(auto e:events)g[e.key()]+=I(e.y())*65536-e.q();
    for(U d=1;d<32768;d*=2)for(U k=0;k<32768;k+=2*d)
        for(U j=k;j<k+d;j++){
            I a=g[j],b=g[j+d];g[j]=a+b;g[j+d]=a-b;
        }
    vector<U> span{0};
    vector<bool> seen(32768);seen[0]=true;
    Calibrator c;
    for(U &m:c.masks){
        for(U j=1;j<32768;j++)if(!seen[j] && (!m||abs(g[j])>abs(g[m])))m=j;
        U n=span.size();
        for(U j=0;j<n;j++){U k=m^span[j];seen[k]=true;span.push_back(k);}
        cerr<<"direction "<<m<<" "<<g[m]<<"\n";
    }
    return c;
}

// Forward sensitivity through an online learner. m' = m + eta*(y-p).
// Its state depends on its own past predictions, never the static fit.
struct Diff { double grad=0,information=0; };
static Diff differentiate(const vector<Event>& data,double eta){
    double u[256]{},s[256]{};
    Diff d;
    for(auto e:data){
        U j=e.key();double m=1+u[j],a=e.q()*m;
        double p=a/(a+65536-e.q()),z=s[j]/m,k=p*(1-p);
        d.grad+=(p-e.y())*z;
        d.information+=k*z*z;
        u[j]+=eta*(e.y()-p);
        s[j]+=e.y()-p-eta*k*z;
        if(u[j]<=-.5||u[j]>=1){u[j]=clamp(u[j],-.5,1.);s[j]=0;}
    }
    return d;
}
static U tune(const vector<Event>& data){
    double eta=16./4096;
    for(int it=0;it<4;it++){
        auto d=differentiate(data,eta);
        cerr<<"sensitivity "<<setprecision(12)<<eta<<" "<<d.grad<<" "<<d.information<<"\n";
        double next=clamp(eta-d.grad/(1+d.information),1./4096,255./4096);
        if(next==eta)break;
        eta=next;
    }
    return U(round(eta*4096));
}

struct CellFit {
    U lo=unit/2,hi=unit*2,mid=0,n=0,ones=0;
    I g0=0;
    W h0=0,sum=0;
    double gain[2]{};
    U value[2]{};
    bool prune=false;
};
constexpr W scale=1<<24;
static array<CellFit,256> solve(const vector<Event>& data,U rate){
    array<CellFit,256> rows{};
    for(auto e:data){
        auto &r=rows[e.key()];
        r.n++;r.ones+=e.y();r.g0+=I(e.q())-65536*I(e.y());
        r.h0+=W(e.q())*(65536-e.q());
    }
    // Gradient interval at the common odds multiplier m per cell.
    // floor(2^24 * p) <= 2^24 * p < floor(2^24 * p) + 1.
    // Monotone logistic score brackets the minimizer in log(m/unit).
    // If a score interval straddles zero, retain the whole bracket.
    array<bool,256> stop{};
    for(U pass=0;pass<22;pass++){
        for(U j=0;j<256;j++){
            auto &r=rows[j];r.sum=0;
            if(!stop[j])r.mid=(r.lo+r.hi)/2;
        }
        for(auto e:data){
            auto &r=rows[e.key()];
            W a=W(e.q())*r.mid;
            r.sum+=(a*scale)/(a+W(65536-e.q())*unit);
        }
        if(pass==21)break;
        for(U j=0;j<256;j++){
            auto &r=rows[j];
            if(stop[j])continue;
            W target=W(r.ones)*scale;
            if(r.sum>=target)r.hi=r.mid;
            else if(r.sum+r.n<=target)r.lo=r.mid;
            else stop[j]=true;
        }
    }
    // Any grid optimum is between the outward-rounded endpoints.
    // Bound the ideal improvement by the tangent and the minimum curvature
    // H(0)/2 on [log(1/2),log(2)]. At most 2*g0^2/h0 bits.
    U pruned=0,wide=0;
    double gap=0;
    for(U j=0;j<256;j++){
        auto &r=rows[j];
        I gl=I(r.sum)-I(r.ones)*scale,gu=gl+r.n;
        gap+=2.*max(max(I(0),gu)*(r.mid-r.lo),max(I(0),-gl)*(r.hi-r.mid))/(double(scale)*r.lo);
        r.prune=!r.n || __int128(r.g0)*r.g0<=__int128(4)*r.h0;
        pruned+=r.prune;
        constexpr U step=unit/128;
        r.value[0]=r.lo/step;r.value[1]=(r.hi+step-1)/step;
        if(r.value[1]-r.value[0]>1){
            // Uncertain score: these are proposals only. No exclusion of
            // interior weights is certified in such cells.
            wide++;
            r.value[0]=r.mid/step;r.value[1]=(r.mid+step-1)/step;
        }
        cerr<<"bound "<<rate<<" "<<j<<" "<<r.n<<" "<<r.lo<<" "<<r.mid<<" "<<r.hi
            <<" "<<gl<<" "<<gu<<" "<<r.g0<<" "<<r.h0<<" "<<r.prune<<"\n";
    }
    cerr<<"fit "<<rate<<" "<<setprecision(12)<<gap<<" "<<pruned<<" "<<wide<<"\n";
    // Compare the two neighboring odds multipliers against zero correction.
    for(auto e:data){
        auto &r=rows[e.key()];
        for(int k=0;k<2;k++){
            double m=r.value[k]/128.;
            r.gain[k]+=log2((e.y()?m:1.)/(1.+(m-1.)*e.q()/65536.));
        }
    }
    return rows;
}

template<class Submit> static void optimize(vector<Event> &data,Submit submit){
    require(!data.empty() && data.size()<=8u*(1<<23));
    Calibrator base=discover(data);
    for(auto &e:data)e.value=(e.value&0x8000ffffu)|(base.cell(e.key())<<16);
    U rate=tune(data);
    for(U eta:{0u,rate}){
        base.rate=eta;
        if(eta){
            Calibrator adaptive=base;AC ac;
            for(auto &e:data){
                adaptive.last=e.key();
                U q=adaptive.prior=odds(e.q(),adaptive.state[e.key()]);
                ac.code<false>(q<<14,e.y());
                adaptive.update(e.y());
                e.value=(e.value&0xffff0000u)|q;
            }
            submit(base,finish(ac));
        }
        auto rows=solve(data,eta);
        for(U kind:{1u,2u}){
            Calibrator c=base;c.kind=kind;
            for(U j=0;j<256;j++){
                auto &r=rows[j];int k=r.gain[1]>r.gain[0];
                if(kind==2 && (r.prune||r.gain[k]<=8))continue;
                if(r.gain[k]>0)c.multiplier[j]=r.value[k];
            }
            AC ac;
            for(auto e:data){
                U q=odds(e.q(),c.multiplier[e.key()]*(unit/128));
                ac.code<false>(q<<14,e.y());
            }
            submit(c,finish(ac));
        }
    }
}
}
