#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <cstdint>
#include <algorithm>
#include <cstring>
using namespace std;
constexpr unsigned N=18022496;
static uint16_t levels[N],signals[N][16];
static unsigned cursorPPM;
#define CACHED_PPM
#define INPUTS 16
#define LAYERS 16
#define BANKS 7
#define PPM_DEPTH 12
#define RATE 13
float multiplier=1;
#include "model.h"
struct Row {uint16_t p;uint8_t f,y;};
static Row teacher[N],student[N];
template<class T>void readall(const char*file,T &a){
    auto f=fopen(file,"rb");
    if(!f||fread(&a,1,sizeof a,f)!=sizeof a||getc(f)!=EOF)abort();
    fclose(f);
}
void inputs(){
    readall("/tmp/m15/signals",signals);readall("/tmp/m15/levels",levels);
    readall("student",student);readall("teacher",teacher);
    for(unsigned i=0;i<N;i++){
        auto &s=student[i];auto &v=teacher[i];
        if(s.y!=v.y||v.f!=s.f||s.y!=(signals[i][0]&1)||s.f!=signals[i][6]>>8)abort();
        signals[i][0]&=~1;
    }
}
enum {DIMS=18};
struct Predicates {
    unsigned x[DIMS];
    Predicates(Expert &m,unsigned i,unsigned p){
        auto f=signals[i];
        unsigned v=min(p,32767-p),base=f[0]>>1;
        unsigned votes=0;
        for(int j=8;j<16;j++)votes+=f[j]>=2048;
        float norm=0;
        for(float a:m.features)norm+=a*a;
        unsigned ppm=levels[i];
        unsigned values[DIMS]={m.file,m.ord,i&7,i&15,
          31u-__builtin_clz(v+1),m.fails&31,m.hist&31,(m.hist>>8)&31,
          votes,(m.fails&1)^student[i].y,student[i].y^m.guess,
          unsigned((ppm>=2048)!=m.guess),31u-__builtin_clz(1+unsigned(abs(int(base)-int(ppm)))),
          unsigned(norm/16),unsigned(f[7]>>4u), unsigned((p>=16384)!=m.guess),
          unsigned(__builtin_popcount(m.fails)),unsigned(m.file>=10)*16+(i&15)};
        for(int j=0;j<DIMS;j++)x[j]=min(255u,values[j]);
    }
};
