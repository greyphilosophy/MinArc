#include "../../dynamics_interval.h"
#include "fork.h"
#include "routing.h"
#include <cassert>
#include <algorithm>
struct Row { uint16_t p; uint8_t file,y; };
constexpr int N=18022496, first=N-8*246814;
static Row trace[N];
static uint8_t obj[246814], implied[246814];

static void load(){
    assert(fread(trace,4,N,stdin)==N && getchar()==EOF);
    unsigned bits=0;
    for(unsigned j=0;j<sizeof obj;j++) {
        int p=field(obj,j-245639u);
        if(p<0)p=entry(obj,j);
        for(int b=0;b<8;b++) {
            Row t=trace[first+8*j+b];
            assert(t.file==11);
            obj[j]=obj[j]*2+t.y;
        }
        if(p>=0){assert(p==obj[j]);implied[j]=1;bits+=8;}
    }
    assert(bits==8064);
}
