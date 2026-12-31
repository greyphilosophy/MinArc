#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include "../final_loss/residual.h"

int main(int argc,char **argv){
    assert(argc==3);
    FILE *base=fopen(argv[1],"rb");
    assert(base);
    Residual r{};
    unsigned policy=std::atoi(argv[2]);
    assert(policy==79 || policy==140);
    for(unsigned i=0;i<18022496;++i){
        uint32_t old,actual;
        assert(fread(&old,4,1,base)==1 && fread(&actual,4,1,stdin)==1);
        uint32_t expected=old;
        if(((old>>16)&255)<10){
            expected=(old&0xffff0000u)|r.forecast(old&65535,policy);
            r.update(old>>24);
        }
        assert(expected==actual);
    }
    assert(getc(base)==EOF && getc(stdin)==EOF);
}
