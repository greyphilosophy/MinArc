#include <cstdio>
#include <cassert>
#include "config.h"
int main(){
    unsigned row;
    for(unsigned i=0;i<18022496;i++){
        assert(fread(&row,4,1,stdin)==1);
        unsigned q=correctionHead.predict(row&32767);
        correctionHead.learn(row>>24);
        row=(row&0xffff0000u)|q;
        assert(fwrite(&row,4,1,stdout)==1);
    }
    assert(passage.n==2252812 && getchar()==EOF);
}
