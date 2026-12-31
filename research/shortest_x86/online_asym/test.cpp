#include "online.h"
#include <cstdio>

template<unsigned rate, unsigned bank, bool separate, bool relative> void check() {
    OnlineAsym<bank,12,rate,separate,relative> f{};
    constexpr unsigned inputs[] = {0,32767,16383,16384,4095,28672,5000,27767,8000};
    for(unsigned i=0; i<128; ++i) {
        unsigned p=inputs[i%9], q=f.forecast(p);
        printf("%u %u\n",f.cell,q);
        f.learn(i%7<3);
        auto next=f;
        next.forecast(p);
        printf("%d\n",f.state[next.cell]);
    }
}
template<unsigned rate, unsigned bank> void test() {
    check<rate,bank,false,false>(); check<rate,bank,false,true>();
    check<rate,bank,true,false>(); check<rate,bank,true,true>();
}
template<unsigned rate> void all() {
    test<rate,0>(); test<rate,1>(); test<rate,2>(); test<rate,3>(); test<rate,4>();
}
int main() { all<22>(); all<31>(); }
