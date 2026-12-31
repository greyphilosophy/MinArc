#include<cstdio>
#include<algorithm>
#include<vector>
using namespace std;
struct E{unsigned f,l,p,c,d,y;};
struct V{int col,word,key,y;};
unsigned char bytes[3141622];
int main(){
 if(fread(bytes,1,sizeof bytes,stdin)!=sizeof bytes)return 1;
 FILE*f=fopen("events","rb");
 E e;
 int tab[128];
 FILE* table=fopen("widths","rb");
 if(!table||!f)return 2;
 for(auto &v:tab){v=fgetc(table);if(v<1||v>26)return 3;}
 for(int scale:{1,2,3}){
  vector<V> rows;
  auto size=[&](int c){return (tab[c]+scale/2)/scale;};
  rewind(f);
  while(fread(&e,sizeof e,1,f)&&!e.f){
   if(e.l==~0u)continue;
   int col=0,word=0;
   for(int i=e.d-1;i>=111261&&bytes[i]!=10;i--)col+=size(bytes[i]);
   for(int i=e.d+1;bytes[i]>32;i++)word+=size(bytes[i]);
   rows.push_back({col,word,int((e.p-97)/3*2+(e.c<97)),int(e.y)});
  }
  for(int step=max(3,9/scale);step<=30/scale;step+=2)
  for(int m:{2,3,4})for(int gain:{2,5,10}){
   int cnt[2048][2],cost=0;
   for(auto &r:cnt)r[0]=r[1]=1;
   unsigned r=~0u;
   for(auto v:rows){
    auto c=cnt[min(63,(v.col+v.word*m/4)/step)*32+v.key];
    r/=c[0]+c[1];r*=c[v.y];c[v.y]+=gain;
    while(r<(1u<<24)){cost++;r<<=8;}
   }
   printf("%d %d %d %d %d\n",cost,scale,step,m,gain);
  }
 }
}
