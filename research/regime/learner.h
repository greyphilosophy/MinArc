#pragma once
#include "../../core/codec.h"
namespace study {
using Bytes=vector<B>;
using Counts=array<U,2>;
struct Model {
    vector<Counts> rows=vector<Counts>(65536);
    vector<U> last=vector<U>(65536);
    U epoch=0,prior=0;
    Counts& at(U ix){
        auto &v=rows[ix];
        U d=min(30u,2*(epoch-last[ix]));
        v[0]>>=d;v[1]>>=d;last[ix]=epoch;
        return v;
    }
    // Coding loss in bits. Counts are indexed before observing each bit.
    template<int mode> double byte(U &symbol, AC *ac=nullptr, double *benefit=nullptr){
        U prefix=1;
        double likelihood=1,alt=1;
        for(int j=7;j>=0;j--){
            auto &v=at(256*prior+prefix);
            U p=((2ULL*v[1]+1)<<29)/(v[0]+v[1]+1);
            U y=(symbol>>j)&1;
            if constexpr(mode==1)ac->code<false>(p,y);
            if constexpr(mode==2)y=ac->code<true>(p);
            likelihood*=double(y?p:(1u<<30)-p)/(1u<<30);
            if(benefit)alt*=(2.*(v[y]>>2)+1)/(2.*((v[0]>>2)+(v[1]>>2)+1));
            v[y]++;prefix=2*prefix+y;
        }
        symbol=prior=prefix-256;
        if(benefit)*benefit=log2(alt/likelihood);
        return -log2(likelihood);
    }
};
inline Bytes readfile(const char *s){
    ifstream f(s,ios::binary);
    if(!f)throw runtime_error("missing input");
    return Bytes(istreambuf_iterator<char>(f),{});
}
struct Rule {
    int a=0,b=0,sign=0;
    double threshold=0;
    U pause=0;
};
struct Gate {
    Rule r;
    double x=0,y=0;
    unsigned age=0,count=0;
    bool observe(double z){
        x+=(z-x)/r.a;
        if(r.b)y+=(z-y)/r.b;
        if(age){--age;return false;}
        if(x+r.sign*y<=r.threshold)return false;
        age=r.pause;++count;return true;
    }
};
template<int mode,class Detector> double run(const Bytes&input,Detector &gate,AC *ac=nullptr){
    Model model;
    double cost=0;
    for(U c:input){
        U symbol=c;
        double z=model.byte<mode>(symbol,ac);
        if constexpr(mode==2)if(symbol!=c)throw runtime_error("reconstruction failed");
        if(gate.observe(z))model.epoch++;
        cost+=z;
    }
    return cost;
}
template<class D> void verify(const Bytes &data,D gate,string name,size_t meta){
    AC ac;D decode=gate;
    run<1>(data,gate,&ac);ac.finish();
    AC rd;rd.b.v=ac.b.v;rd.x=rd.b.get(32);
    run<2>(data,decode,&rd);rd.check_end();
    if(gate.count!=decode.count)abort();
    cout<<name<<" "<<ac.b.v.size()<<" "<<meta<<" "<<gate.count<<" "<<ac.b.v.size()+meta<<" "<<double(clock())/CLOCKS_PER_SEC<<endl;
}
}
