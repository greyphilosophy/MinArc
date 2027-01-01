// One process per member resets all adaptive state, including training.
#include <cstdio>
#include <cstdlib>
#include <vector>

static unsigned mode;
#define MINARC_HURWITZ mode
namespace encoder {
#define ENCODE
#include "sfx/model.h"
#undef ENCODE
}
namespace decoder {
static const unsigned char *end;
static unsigned take(const unsigned char *&cursor) {
    if (cursor==end) std::exit(2);
    return *cursor++;
}
#define MINARC_BOUNDED
#include "sfx/model.h"
}

int main(int argc,char **argv) {
    if (argc!=4) return 2;
    unsigned long size=std::strtoul(argv[3],nullptr,10);
    mode=std::strtoul(argv[2],nullptr,10);
    if (!size || size>(8u<<20) || !mode || mode>15) return 2;
    std::vector<unsigned char> raw(size);
    if (*argv[1]=='c') {
        if (fread(raw.data(),1,size,stdin)!=size || getchar()!=EOF) return 2;
        encoder::model(raw.data(),size,nullptr,65535,0);
    } else if (*argv[1]=='d') {
        std::vector<unsigned char> packet(4*size+1024);
        size_t n=fread(packet.data(),1,packet.size(),stdin);
        if (n<4 || getchar()!=EOF) return 2;
        decoder::end=packet.data()+n;
        decoder::model(raw.data(),size,packet.data(),65535,0);
        if (fwrite(raw.data(),1,size,stdout)!=size) return 2;
    } else return 2;
    return ferror(stdin) || fflush(stdout)!=0;
}
