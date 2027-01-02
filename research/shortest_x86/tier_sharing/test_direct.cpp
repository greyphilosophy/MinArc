#include <initializer_list>
#include <cassert>
#define TIER_STATS
#include "direct.h"

static void feed(unsigned c) {
    for (int j=7;j>=0;--j) {
        const auto p=tierdirect::predict(15762,0);
        assert(p<32768);
        tierdirect::observe((c>>j)&1,0);
    }
}

int main() {
    using namespace tierdirect;
    // 1200 distinct three-letter tokens.
    for (int i=0;i<1200;i++) {
        feed('a'+i/676);
        feed('a'+i/26%26);
        feed('a'+i%26);
        feed(' ');
    }
    assert(used==1200);
    for (unsigned i:{0u,127u,128u,1151u,1152u,1199u}) {
        auto word=*recent[i];
        for (unsigned k=0;k<word.n;k++) feed(word.text[k]);
        const auto t=(i>=128)+(i>=1152);
        const auto count=events[t];
        // No tier or rank has been observed before the delimiter.
        assert(pending.n==3);
        feed(' ');
        assert(events[t]==count+1);
        assert(previous[t]==i-(t==0?0:t==1?128:1152));
    }
    for (int i=0;i<25;i++) feed('z');
    feed(' ');
    assert(used==1200 && events[0]==2 && events[1]==2 && events[2]==2);
    for (unsigned p=0;p<32768;p++) {
        assert(predict(p,10)==p);
        observe(p&1,10);
    }
    assert(prefix==1 && used==1200 && changes>0);
}
