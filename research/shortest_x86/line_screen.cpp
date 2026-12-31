#include <cstdio>
#include <algorithm>
#include <vector>
#include <cstdlib>
#include <cstdint>
using namespace std;
struct Event { unsigned file,l,prev,next,pos,y; };
struct Item {int col,word,prev,upper,y;};
static unsigned char corpus[3141622];
static vector<Item> rows[5];
int main(){
 if(fread(corpus,1,sizeof corpus,stdin)!=sizeof corpus)return 1;
 FILE* f=fopen("events","rb");
 Event e;
 int start[]={111261,880032,2238715,2291876,1593288};
 while(fread(&e,sizeof e,1,f)){
    if(e.l==~0u){if(!e.y)return 2;continue;}
    int i=e.pos, b=i;
    while(b>start[e.file] && corpus[b-1]!=10)b--;
    int w=0;
    while(i+w+1<int(sizeof corpus) && corpus[i+w+1]>32)w++;
    if(corpus[i]!=(e.y?10:32))return 3;
    rows[e.file].push_back({i-b,w,int(e.prev)-97,e.next<97,int(e.y)});
 }
 for(int j=0;j<5;j++){
   for(int length=0;length<=4;length++)for(int step: {1,2,3,5,8})
   for(int ctx=0;ctx<6;ctx++)for(int gain: {2,5,10,20}){
     unsigned r=~0u;
     int cost=0;
     int c[4096][2];
     for(auto& a:c)a[0]=a[1]=1;
     for(auto v:rows[j]){
        int key=ctx==0?0:ctx==1?v.prev/3:ctx==2?v.upper:ctx==3?v.prev/3*2+v.upper:ctx==4?v.prev>=25:(v.prev>=25)*2+v.upper;
        int *cnt=c[min(v.col+(v.word*length)/4,100)/step*32+key];
        r/=cnt[0]+cnt[1];r*=cnt[v.y];
        if(!r)return 5;
        while(r<(1u<<24)){r<<=8;cost++;}
        cnt[v.y]+=gain;
     }
     printf("%d %d %d %d %d %d\n",j,length,step,ctx,gain,cost);
   }
 }
}
