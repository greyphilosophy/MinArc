#include "../core/joint_src/routes.h"
#include "../core/joint_src/weights.h"
using namespace calibration;
// Compare the smooth recurrence tangent to an independent central difference.
static double loss(const vector<Event> &data,double eta){
    double m[256];fill(m,m+256,1.);
    double total=0;
    for(auto e:data){
        double &v=m[e.key()];
        double oddsRatio=(double(e.q())/(65536-e.q()))*v;
        double p=oddsRatio/(1+oddsRatio);
        total-=log(e.y()?p:1-p);
        v=clamp(v+eta*(e.y()-p),.5,2.);
    }
    return total;
}

int main(int argc,char **argv){
    require(argc==2);tables();
    vector<Event> observations;
    for(U j=0;j<1000;j++){
        U h=hash32(j+12);
        observations.push_back({(1000+h%63000)|((j%6)<<16)|(h&0x80000000u)});
    }
    double rate=.006,eps=1e-6;
    double difference=(loss(observations,rate+eps)-loss(observations,rate-eps))/(2*eps);
    require(abs(fit::differentiate(observations,rate).grad-difference)<1e-4);
    Bytes raw;
    for(U j=0;j<4096;j++)raw.push_back(j%17==0?hash32(j):j%11);
    ofstream src(string(argv[1])+"/raw",ios::binary);
    src.write((char*)raw.data(),raw.size());
    vector<Event> events;
    auto streams=price(raw,nullptr,&events);
    require(events.size()==8*raw.size());
    AC check;
    for(auto e:events)check.code<false>(e.q()<<14,e.y());
    require(finish(check)==streams[4]);
    auto masks=fit::discover(events).masks;
    for(U k=1;k<256;k++){
        U h=0;
        for(U j=0;j<8;j++)if(k>>j&1)h^=masks[j];
        require(h!=0);
    }
    U count=0;
    fit::optimize(events,[&](const Calibrator &c,Bytes body){
        auto packet=c.save();packet.insert(packet.end(),body.begin(),body.end());
        require(packet.size()<=raw.size());
        ofstream f(string(argv[1])+"/"+to_string(count++),ios::binary);
        f.write("JX01",4);wr(f,raw.size());wr(f,crc32(0,raw.data(),raw.size()));
        f.put(1);wr(f,raw.size());wr(f,0);
        f.put(0);f.put(fittedMode);wr(f,raw.size());wr(f,packet.size());
        f.write((char*)packet.data(),packet.size());
    });
    require(count==5);
}
