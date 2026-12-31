#include "events.h"
int main(int argc,char** argv) {
    assert(argc==4);
    load();
    unsigned mask=atoi(argv[1]), split=atoi(argv[2]), adapt=atoi(argv[3]);
    Coder ac[2];
    Reader rd[2];
    const char *paths[]={"first","second"};
    unsigned events[2]={};
    for(int pass=0;pass<2;pass++) {
        Routing routing{};
        for(int i=0;i<N;i++) {
            auto t=trace[i];
            if(i>=first && implied[(i-first)/8])continue;
            unsigned g=Routing::group(t.p,mask), lane=split?g:0;
            unsigned p=adapt?routing.forecast(t.p,g):t.p;
            if(!pass){ ac[lane].add(p,t.y); events[g]++; }
            else assert(rd[lane].read(p)==t.y);
            if(adapt)routing.observe(t.p,g,t.y);
        }
        if(!pass) {
            for(unsigned k=0;k<=split;k++)ac[k].finish(paths[k]);
            unsigned char side[4];
            auto f=fopen("side","rb");
            assert(f && fread(side,1,4,f)==4);
            fclose(f);
            // Mirror the native reader's arithmetic lookahead bytes.
            if(split) {
                assert(ac[1].data.size()>=4);
                rd[1].init(paths[1],side);
                rd[0].init(paths[0],ac[1].data.data());
            } else rd[0].init(paths[0],side);
        }
    }
    printf("%u %u\n",events[0],events[1]);
}
