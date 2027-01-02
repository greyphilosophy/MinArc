// Freestanding large-stack initialization can lower to a libc call.
#ifndef ENCODE
extern "C" void *memset(void *p,int c,__SIZE_TYPE__ n){
    auto d=static_cast<volatile unsigned char *>(p);
    while(n--) *d++=c;
    return p;
}
#endif
#include "dual.cpp"
