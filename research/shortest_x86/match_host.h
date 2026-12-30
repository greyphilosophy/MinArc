// Recompile the decoder's actual match routine. Only side effects of
// the mixer and of the unrelated context map are stubbed out here.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
using std::min;
using U8=unsigned char;
using U3=unsigned;
#define MEM 0x800000
template<class T> struct Array {
    int n;
    T *data;
    Array(int size):n(size),data(new T[size]()){}
    T& operator[](int i){return data[i];}
};
struct Mixer {void add(int){}} mixer;
struct CMap {CMap(int,int){} void set(int){} void mix(Mixer&){}};
static int ilog(int){return 0;}
static int pos,bpos,b1,c0=1;
#include "match.inc"
#ifndef INLINE_MATCH
#include "approximate.h"
#endif
static void advance(int y){
    c0+=c0+y;
    bpos=(bpos+1)&7;
    if(!bpos){b1=buf[pos++]=U8(c0);c0=1;}
    matchm(mixer);
}
