#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include "online.h"

struct Row { uint16_t p; uint8_t file, y; };
constexpr unsigned N = 18022496;
static Row input[N], output[N];
static unsigned char skip[N];
static double bits[32768];

template<class Filter>
void evaluate(int id, int selected) {
    if (selected >= 0 && id != selected) return;
    Filter f{};
    double saved = 0;
    for (unsigned i=0;i<N;++i) {
        Row t = input[i];
        unsigned q = f.forecast(t.p);
        assert(q<32768);
        if (!skip[i]) saved += bits[t.y ? t.p : 32767-t.p]-bits[t.y ? q : 32767-q];
        f.learn(t.y);
        if (selected>=0) output[i]={uint16_t(q),t.file,t.y};
    }
    if (selected>=0) assert(fwrite(output,sizeof output,1,stdout)==1);
    else printf("%d %.10f %zu\n",id,saved,sizeof f);
}
int main(int argc,char **argv) {
    static_assert(sizeof(Row)==4 && sizeof(int)==4);
    assert(argc==4);
    FILE *in=fopen(argv[1],"rb"), *mask=fopen(argv[2],"rb");
    assert(in && mask && fread(input,sizeof input,1,in)==1 && fgetc(in)==EOF);
    assert(fread(skip,sizeof skip,1,mask)==1 && fgetc(mask)==EOF);
    unsigned count=0;
    for(unsigned i=0;i<N;++i) {
        assert(input[i].p<32768 && input[i].y<2 && skip[i]<2);
        count+=skip[i];
    }
    assert(count==8064);
    for(int i=0;i<32768;++i) bits[i]=-log2((i+.5)/32768.);
    int selected;
    assert(sscanf(argv[3],"%d",&selected)==1);
#include "menu.inc"
}
