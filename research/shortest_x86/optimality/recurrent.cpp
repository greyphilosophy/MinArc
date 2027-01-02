// Isolated teacher-forced replay of the recurrent component, not the mixer.
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <vector>
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define POLICY 0
#define PPM_DEPTH 12
#define PPM_ESCAPE 1
#define PPM_UPDATE 1
// Skip observeWord: it writes separate vocabulary and context parameters.
static unsigned fnu=10, order;
#include "adaptive_expert.h"
static Expert model;
struct Event { uint16_t p; uint8_t file, y; };
static_assert(sizeof(Event)==4 && WIDTH==64);

// Predictions precede bits. Different predictions distinguish histories;
// for equal predictions retain one common outcome before recursing.
using Block=std::array<unsigned,8>;
using It=std::vector<Block>::const_iterator;
static size_t separated(It a,It end,unsigned j){
    if(a==end) return 0;
    if(j==8 || end-a==1) return 1;
    size_t sum=0;
    while(a!=end){
        unsigned p=(*a)[j]>>1;
        It b=a;
        while(b!=end && (*b)[j]==2*p) ++b;
        It c=b;
        while(c!=end && (*c)[j]==2*p+1) ++c;
        sum+=std::max(separated(a,b,j+1),separated(b,c,j+1));
        a=c;
    }
    return sum;
}

int main(){
    std::vector<uint64_t> keys;
    keys.reserve(2252812);
    std::vector<Block> blocks;
    blocks.reserve(2252812);
    unsigned prefix=1;
    for(unsigned i=1;i<=2252812;i++){
        Event t[8];
        if(std::fread(t,sizeof(Event),8,stdin)!=8) return 1;
        Block block{};
        unsigned j=0;
        for(auto e:t){
            block[j++]=2*e.p+e.y;
            if(e.y>1 || e.file>=12 || e.p>=32768) return 2;
            model.ppm.prefix=prefix;
            float z=model.inner(model.state,model.outputs[prefix]);
            float m=model.power(z);
            model.prediction=m/(1+m);
            model.observe(e.y);
            prefix=prefix*2+e.y;
        }
        blocks.push_back(block);
        prefix=1;
        uint64_t key;
        std::memcpy(&key,&model.state,sizeof key);
        keys.push_back(key);
        if(i<=64) std::fwrite(&model.state,sizeof model.state,1,stdout);
        if(i<=64 ||
           i==128 || i==256 || i==512 || i==1024 || i==2252812)
            std::fwrite(model.outputs,sizeof model.outputs,1,stdout);
    }
    if(std::getchar()!=EOF) return 3;
    std::sort(keys.begin(),keys.end());
    auto n=std::unique(keys.begin(),keys.end())-keys.begin();
    std::sort(blocks.begin(),blocks.end());
    std::printf("%td %zu\n",n,separated(blocks.begin(),blocks.end(),0));
    return std::ferror(stdout)!=0;
}
