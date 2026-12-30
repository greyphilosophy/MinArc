#define PACK_FIELDS
#include <cstdio>
#include <vector>
#include <cstdlib>
#include "fields.h"
#include "raster.h"
#include "format.h"
int main(int argc,char**argv){
    if(argc!=3 && argc!=4)return 1;
    unsigned n=std::strtoul(argv[2],nullptr,10);
    if(!n || n>(1u<<26) || (argc==3 && argv[1][0]!='f' && n%4))return 1;
    std::vector<unsigned char> buf(n);
    if(fread(buf.data(),1,n,stdin)!=n)return 1;
    if(argv[1][0]=='f'){formatting::run(buf.data(),n,nullptr);return fflush(stdout)!=0;}
    if(argc==4){
        unsigned w=std::strtoul(argv[3],nullptr,10);
        if(w<8 || w>1024 || n%w)return 1;
        raster::run(buf.data(),n,w,nullptr);return fflush(stdout)!=0;
    }
    if(argv[1][0]=='d') fields::numeric<true>(buf.data(),n);
    else fields::numeric<false>(buf.data(),n);
    return fwrite(buf.data(),1,n,stdout)!=n;
}
