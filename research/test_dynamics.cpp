#define FIT_REPLAY
#include "../core/joint.cpp"
#include <cassert>
using namespace calibration;
int main(){
    tables();
    using namespace dynamics;
    vector<Event> events;
    for(U t=0;t<3000;t++)
        events.push_back({U(20000+t%20000)|((t%8)<<24)|((t%3==1?1u:0u)<<31)});
    Params theta{.003,.001,.002};
    for(U k=0;k<8;k++){
        auto s=dynamics::fit(events,k,theta);
        for(int i=0;i<3;i++){
            auto a=theta,b=theta;
            a[i]+=1e-7;b[i]-=1e-7;
            double fd=(dynamics::fit(events,k,a).loss-dynamics::fit(events,k,b).loss)/2e-7;
            assert(abs(fd-s.g[i])<.0001*(1+abs(fd)));
        }
    }
    // The new model must be usable even when existing modes would win.
    Bytes raw(32768);
    for(U i=0;i<raw.size();i++)raw[i]=B(i*i/17);
    vector<Event> trace;
    price(raw,nullptr,&trace);
    U trials=0;
    optimize(trace,[&](U m,Bytes packet){
        assert(m==dynamics::mode && restore(packet,raw.size(),m)==raw);
        trials++;
    });
    assert(trials>0);
}
