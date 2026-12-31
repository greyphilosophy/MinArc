#include "post.h"
#define MINARC_CODER_ONLY
#include "pasqda/recode.cpp"
#include "pasqda/validate.cpp"

// One process per setting. Do not share learned tables between streams.
template<int mode> int run(bool verify, unsigned count) {
    Coder writer;
    Reader reader;
    if(verify) {
        unsigned char tail[4];
        if(fread(tail,1,4,stdin)!=4) return 2;
        reader.init("main.bin",tail);
    }
    Post<mode> model{};
    for(unsigned i=0;i<count;++i) {
        uint16_t item;
        if(fread(&item,2,1,stdin)!=1 || item>=8192)return 3;
        unsigned p=model.forecast(item>>1), y=item&1;
        if(verify) {
            if(reader.read(p)!=y)return 4;
        } else writer.add(p,y);
        model.learn(y);
    }
    if(getchar()!=EOF)return 5;
    if(!verify) writer.finish("main.bin");
    return 0;
}
int main(int argc,char**argv) {
    if(argc!=4)return 1;
    bool verify=atoi(argv[2]);
    unsigned count=atoi(argv[3]);
    switch(atoi(argv[1])) {
#define MODE(n) case n:return run<n>(verify,count)
        MODE(0);MODE(1);MODE(2);MODE(3);MODE(4);MODE(5);MODE(6);MODE(7);
    }
    return 6;
}
