#include <cstdio>
#include <initializer_list>
#ifdef PICTURE
#ifdef ENCODE_REGION
#define PACK_FIELDS
#endif
#ifdef PATCH_ROWS
#include "patch.h"
#endif
#include "../../core/sfx/raster.h"
#else
#ifdef SEGMENT
#include "composition.h"
#else
#include "numeric.h"
#endif
#endif
static unsigned char buf[513216], stream[1048576];
int main(){
#ifdef PICTURE
    constexpr int N=513216;
#else
    constexpr int N=102400;
#endif
#ifdef ENCODE_REGION
    if(fread(buf,1,N,stdin)!=N||getchar()!=EOF)return 2;
#else
    if(fread(stream,1,sizeof stream,stdin)<4||getchar()!=EOF)return 2;
#endif
#ifdef PICTURE
    raster::run(buf,N,216,stream);
#else
    geo::run(buf,stream);
#endif
#ifndef ENCODE_REGION
    fwrite(buf,1,N,stdout);
#endif
}
