#include "../../dynamics_interval.h"
#include "routing.h"
#include <cassert>
using B = unsigned char;
#include "lane.h"

int main(){
    Routing ctx{};
    for(int i=0;i<32;++i) ctx.observe(4096,Routing::group(4096,10),1);
    assert(ctx.forecast(12288,Routing::group(12288,10))==12289);
    assert(ctx.forecast(12288,0)==12288);
    for(unsigned mask=2;mask<16;mask+=2){
        Routing train{}, test{};
        Coder enc[2];
        Lane dec[2]{};
        unsigned random=123;
        for(int pass=0;pass<2;pass++){
            random=123;
            for(unsigned i=0;i<32768;i++){
                unsigned p=(i*8999)&32767, g=Routing::group(p,mask);
                random=random*1664525+1013904223;
                unsigned y=random>>31;
                if(!pass){
                    enc[g].add(train.forecast(p,g),y);
                    train.observe(p,g,y);
                } else {
                    unsigned bit=dec[g].read(test.forecast(p,g));
                    assert(bit==y);
                    test.observe(p,g,bit);
                }
            }
            if(!pass)for(unsigned g=0;g<2;g++){
                enc[g].finish(g?"a":"b");
                auto &bytes=enc[g].data;
                bytes.resize(bytes.size()+4,0xa5);
                dec[g].init(bytes.data());
            }
        }
    }
}
