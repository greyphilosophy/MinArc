#include "interval.h"
#include "obj_lanes.h"
struct Item {uint16_t base;uint8_t file,label;};
static Item rows[18022496];
static uint8_t side[4];

template<int N,int Prior> void verify(const char *path){
    Reader rd;
    rd.init(path,side);
    Lanes<N,Prior> model{};
    for(auto item:rows){
        unsigned p=item.base;
        if(item.file==11)p=model.forecast(p);
        unsigned bit=rd.read(p);
        if(bit!=item.label)std::abort();
        if(item.file==11)model.learn(bit);
    }
    printf("%s matched\n",path);
}
int main(){
    FILE*f=fopen("a/wrap","rb");
    if(!f||fread(side,1,4,f)!=4||fread(rows,4,18022496,stdin)!=18022496||getchar()!=EOF)return 1;
    verify<4,64>("m4_64");
    verify<1,16>("m1_16");
}
