// Regression for compact descriptions, deterministic ties and real arithmetic replay.
#define FIT_REPLAY
#include "../core/joint.cpp"
using namespace calibration;
namespace geo=calibration::geometry;

int main(){
    tables();
    using gradient::Rates;
    Rates exact{1,2,3,3,6,9};
    auto d=geo::describe(exact);
    require(d.mode==64 && d.bytes.size()==4);
    for(U i=0;i<1024;i++){
        Rates r{};
        for(U k=0;k<6;k++)if((i>>k)&1)r[k]=hash32(6*i+k)%(i%3?256:12);
        auto desc=geo::describe(r);
        Bytes packet=desc.bytes;
        packet.resize(packet.size()+5,0);
        gradient::Learner learner;
        if(desc.mode==17)learner.parse(packet);
        else learner.rate=geo::unpack(packet);
        require(learner.rate==r && packet==Bytes(5));
    }
    Offer o{0,17,10,Bytes(5)};
    o.consider(0,64,10,Bytes(6));require(o.mode==17);
    o.consider(0,64,10,Bytes(5));require(o.mode==17);
    o.consider(0,64,10,Bytes(4));require(o.mode==64);
    Bytes raw;
    for(U i=0;i<2048;i++)raw.push_back(i%8?i%13:hash32(i));
    vector<Event> trace;
    price(raw,nullptr,&trace);
    gradient::Vec eta{};eta.fill(0.0005);
    auto info=gradient::sensitivity<true>(trace,eta);
    for(U i=0;i<6;i++){
        require(abs(info.f[i]-info.cross[i][i])<1.e-5);
        for(U j=0;j<6;j++)require(info.cross[i][j]==info.cross[j][i]);
    }
    require(info.cross[1][0]!=0);
    int count=0;
    geo::optimize(trace,exact,[&](U mode,Bytes packet){
        require(restore(move(packet),raw.size(),mode)==raw);
        count++;
    });
    require(count>=2);
}
