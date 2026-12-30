// Reuse one fitted switching packet. Decode it once while writing each
// alternative arithmetic stream with the same transmitted switch schedule.
#include "../codec.h"
#define MINARC_SWITCH_ELF
#define CAUSAL_ENCODE
[[noreturn]] static void reject(){abort();}
#include "../outcome/main.cpp"
static array<B,LENGTH+pad> dataBuffer;

int main(){
    initialize();
    AC input;
    input.b.v.assign(istreambuf_iterator<char>(cin),{});
    cfg.g=input.b.get(8);
    cfg.g+=256*input.b.get(8);
    for(auto &v:cfg.delta){
        int lo=input.b.get(8);
        v=int16_t(lo+256*input.b.get(8));
    }
    for(auto &a:cfg.actions)a=input.b.get(2);
    input.b.pos=(input.b.pos+7)&~7ull;
    U grid=input.b.get(8);
    if(grid>=size(widths))return 2;
    reader.choice=4;
    reader.width=widths[grid];
    process<true>(dataBuffer,input);
    reader.finish(input);
    for(int j=CAUSAL==5?3:0;j<4;j++){
        auto &a=causal::streams[j];
        a.finish();
        ofstream file(to_string(j)+".stream",ios::binary);
        file.write((char*)a.b.v.data(),a.b.v.size());
        file.close();
        if(!file)return 3;
    }
}
