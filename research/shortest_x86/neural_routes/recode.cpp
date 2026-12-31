#include <cstdio>
#include "route.h"
int main() {
    NeuralRoute route{};
    unsigned row;
    while (std::fread(&row,4,1,stdin)==1) {
        unsigned p=row&65535, y=row>>24;
        if (p>=32768 || y>1 || route.pos>=2252812) return 1;
        row=(row&0xffff0000u)|route.forecast(p);
        route.learn(y);
        if (std::fwrite(&row,4,1,stdout)!=1) return 2;
    }
    return std::ferror(stdin) || std::fflush(stdout);
}
