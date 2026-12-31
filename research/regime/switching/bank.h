#pragma once
// A bytewise Bayesian mixture. Reweight the possible policies after every
// bit and redistribute a fixed share only after complete bytes.
#include "../learner.h"
using namespace study;
using Rules=array<Rule,3>;
struct Bank {
    Model models[3];
    Gate gates[3];
    double weight[3]={1./3,1./3,1./3};
    Bank(const Rules& rules){
        for(int j=0;j<3;++j)gates[j].r=rules[j];
    }
    template<bool decode>
    U byte(AC &ac,U c,double share){
        U prefix=1;
        double like[3]={1,1,1};
        for(int bit=7;bit>=0;--bit){
            U p[3];
            double mean=0;
            for(int j=0;j<3;++j){
                auto &m=models[j];
                auto &v=m.at(256*m.prior+prefix);
                p[j]=((2ULL*v[1]+1)<<29)/(v[0]+v[1]+1);
                mean+=weight[j]*p[j];
            }
            U q=clamp(U(mean+.5),1u,(1u<<30)-1);
            U y=(c>>bit)&1;
            if constexpr(decode)y=ac.code<true>(q);
            else ac.code<false>(q,y);
            double total=0;
            for(int j=0;j<3;++j){
                auto &m=models[j];
                ++m.rows[256*m.prior+prefix][y];
                double l=double(y?p[j]:(1u<<30)-p[j])/(1u<<30);
                like[j]*=l;
                weight[j]*=l;
                total+=weight[j];
            }
            for(auto &w:weight)w/=total;
            prefix=2*prefix+y;
        }
        for(int j=0;j<3;++j){
            auto &m=models[j];m.prior=prefix-256;
            if(gates[j].observe(-log2(like[j])))++m.epoch;
            weight[j]=weight[j]*(1-share)+share/3;
        }
        return prefix-256;
    }
};
static_assert(sizeof(double)==8 && numeric_limits<double>::is_iec559);
void check(bool b){if(!b)throw runtime_error("invalid data");}
