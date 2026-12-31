#include "filter.h"
#include <cassert>
#include <initializer_list>

template<int N> void check(){
    for(int g:{1,4,16}) for(int b:{0,6,10}) for(int h:{0,1}) {
        Quant<N> a{};
        Quant<64> c{};
        for(int i=0;i<131072;i++){
            int p=(i*113)&32767, y=(i>>14)&1;
            int v=a.predict(p,b,g,0);
            assert(v>=0 && v<=32767 && v==c.predict(p,b,g,1,N-1));
            a.update(y,h,8192);
            c.update(y,h,8192);
            assert(a.key==c.key && a.w[a.key]==c.w[c.key]);
            assert(a.carry[a.key]==c.carry[c.key]);
        }
    }
}
int main(){check<1>();check<8>();check<64>();}
