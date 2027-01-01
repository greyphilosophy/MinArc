#include <cstdio>
#include <cassert>
#define TIER_STATS
#include "direct.h"
int main() {
    unsigned char row[4];
    for (unsigned i=0;i<18022496;i++) {
        assert(fread(row,4,1,stdin)==1);
        unsigned p=tierdirect::predict(row[0]+256u*row[1],row[2]);
        assert(p<32768);
        row[0]=p;
        row[1]=p>>8;
        assert(fwrite(row,4,1,stdout)==1);
        tierdirect::observe(row[3],row[2]);
    }
    assert(getchar()==EOF);
    using namespace tierdirect;
    fprintf(stderr,"%u %u %u %u %u %u %u %u\n",used,events[0],events[1],events[2],
            hits[0],hits[1],hits[2],changes);
}
