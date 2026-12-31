#include "dynamics_interval.h"
#include "fork_fields.h"
#include "fork_short.h"
#include <algorithm>
#include <cmath>
#include <cassert>
using namespace std;
constexpr unsigned N=18022496,start=N-8*246814;
unsigned char obj[246814],omit[N];
struct Row{uint16_t p;uint8_t f,y;} t[N];
int h[17][16384][2];
int main(){
 FILE*f=fopen("tape","rb");assert(f&&fread(t,4,N,f)==N&&getc(f)==EOF);
 unsigned skips=0;
 for(unsigned i=0;i<N;i++){
 auto [p,file,y]=t[i];assert(p<32768&&y<2&&file<16);
 if(i>=start){
 unsigned j=(i-start)/8;
 if(i%8==0){
 int v=entry(obj,j);if(v<0)v=field(obj,j-245639);
 if(v>=0)for(int k=0;k<8;k++){assert(((v>>(7-k))&1)==t[i+k].y);omit[i+k]=1;skips++;}
 }
 obj[j]=2*obj[j]+y;
 }
 if(omit[i])continue;
 int u=min(int(p),32767-p),z=y^(p>=16384);
 h[16][u][z]++;h[file][u][z]++;
 }
 assert(skips==8064);
 auto g=fopen("hist","wb");fwrite(h,1,sizeof h,g);fclose(g);
 auto o=fopen("omit","wb");fwrite(omit,1,N,o);fclose(o);
}
