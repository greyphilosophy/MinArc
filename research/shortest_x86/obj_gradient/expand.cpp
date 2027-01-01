#include "../../dynamics_interval.h"
#include "fork.h"
#if PLAN>=32
#include "readout.h"
#else
#include "expand.h"
#endif
#include <cassert>
#include <ctime>

struct Row { uint16_t p; uint8_t file,y; };
static Row rows[18022496];
static unsigned char obj[246814];
static constexpr int first=18022496-sizeof(obj)*8;

int main(){
    assert(fread(rows,sizeof rows,1,stdin)==1 && getchar()==EOF);
    Coder ac;
    for(int t=0;t<first;t++) ac.add(rows[t].p,rows[t].y);
    auto start=clock();
    unsigned bits=0;
    for(unsigned j=0;j<sizeof obj;j++){
        int implied=field(obj,j-245639u);
        if(implied<0)implied=entry(obj,j);
        for(unsigned i=0;i<8;i++){
            auto &r=rows[first+8*j+i];
            assert(r.file==11 && r.y<2);
#if PLAN >= 0
            r.p=expansion::forecast(r.p);
            expansion::learn(r.y,r.p);
#endif
            if(implied<0){ ac.add(r.p,r.y); ++bits; }
            obj[j]=2*obj[j]+r.y;
        }
        assert(implied<0 || implied==obj[j]);
    }
    auto elapsed=clock()-start;
    assert(bits==1966448);
    ac.finish("main");
    Reader rd;
    uint8_t side[4];
    auto f=fopen("side","rb");
    assert(f && fread(side,1,4,f)==4);
    fclose(f);
    rd.init("main",side);
    for(int t=0;t<first;t++) assert(rd.read(rows[t].p)==rows[t].y);
    for(unsigned j=0;j<sizeof obj;j++){
        if(field(obj,j-245639u)>=0 || entry(obj,j)>=0) continue;
        for(unsigned i=0;i<8;i++){
            auto r=rows[first+8*j+i];
            assert(rd.read(r.p)==r.y);
        }
    }
    printf("%zu %.4f %zu\n",ac.data.size(),double(elapsed)/CLOCKS_PER_SEC,
#if PLAN<32
           sizeof(expansion::embedding)+sizeof(expansion::head)+sizeof(expansion::state)
           +sizeof(expansion::memory)+sizeof(expansion::derivative)
#endif
           +sizeof(expansion::bias));
}
