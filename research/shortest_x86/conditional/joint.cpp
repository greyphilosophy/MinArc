#include "dynamics_interval.h"
#include <cassert>
#include <algorithm>
#include <cstring>
constexpr int N=18022496;
struct Row {uint16_t p;uint8_t f,y;} t[N];
unsigned char omit[N],side[4];
int fix(int p,int mode){
 int u=std::min(p,32767-p);
 int d=mode==1?(u<128?u/8:0):mode==2?(u<256?u/16:0):mode==3?(u<5&&u>0?-1:0):0;
 return p<16384?p+d:p-d;
}
int main(){
 FILE*f=fopen("tape","rb"),*o=fopen("omit","rb"),*s=fopen("wrap","rb");
 assert(f&&o&&s&&fread(t,4,N,f)==N&&fread(omit,1,N,o)==N&&fread(side,1,4,s)==4);
 unsigned char actions[1024];
 assert(fread(actions,1,1024,fopen("actions","rb"))==1024);
 for(int m=0;m<2;m++){
 int prefix=1,skip=0;
 Coder c;for(int i=0;i<N;i++){
   int key=t[i].f*256+prefix;
   unsigned a=actions[key>>2]>>(2*(key&3))&3;
   if(!omit[i]){
     if(a<2){assert(a==t[i].y);++skip;}
     else c.add(fix(t[i].p,m),t[i].y);
   }
   prefix=(i%8==7)?1:prefix*2+t[i].y;
 }
 assert(skip==526797);prefix=1;
 char name[10];sprintf(name,"main%d",m+4);c.finish(name);
 Reader rd;rd.init(name,side);
 for(int i=0;i<N;i++){
   int key=t[i].f*256+prefix;
   unsigned a=actions[key>>2]>>(2*(key&3))&3;
   unsigned y=omit[i]?t[i].y:a<2?a:rd.read(fix(t[i].p,m));
   assert(y==t[i].y);
   prefix=(i%8==7)?1:prefix*2+y;
 }
 printf("%d %zu\n",m,c.data.size());
 }
}
