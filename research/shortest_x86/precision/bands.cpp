#include <string>
// Reuse the decoded line start, visible next word and existing letter class.
// Sweep one domain at a time, with all other domain rules fixed.
#include <cstdio>
#include <cassert>
#include <vector>
#include <algorithm>
#include <array>
using namespace std;
using U=unsigned;
using B=unsigned char;
struct Row{U f,left,right,key,y;};
struct Event{U f,l,p,c,d,y;};
static vector<Row> rows;
static B raw[3141622],widths[128];
static U starts[]={111261,880032,2238715,2291876,1593288};
struct Rule{U scale,bias,step,cap;};
using Plan=array<Rule,3>;
static const Plan original={{{10,5,13,63},{8,0,5,20},{16,0,3,33}}};
vector<B> encode(Plan plan){
    vector<B> out(1);
    unsigned long long low=0;
    U range=~0u,prev=~0u,counts[2048][2];
    for(auto e:rows){
        if(prev!=e.f){
            for(auto& a:counts)a[0]=a[1]=1;
            prev=e.f;
        }
        auto rule=plan[min(2u,e.f)];
        U level=min(rule.cap,(e.left+e.right*rule.scale/16+rule.bias)/rule.step);
        U *a=counts[level*32+e.key];
        range/=a[0]+a[1];
        low+=a[0]*range*e.y;
        range*=a[e.y];assert(range);
        a[e.y]+=e.f==1?2:5;
        if(low>>32){
            size_t j=out.size()-1;
            while(out[j]==255){out[j]=0;assert(j);--j;}
            ++out[j];low=U(low);
        }
        while(range<(1u<<24)){out.push_back(low>>24);low=U(low<<8);range<<=8;}
    }
    for(int j=3;j>=0;j--)out.push_back(low>>(8*j));
    return out;
}
int main(){
    assert(fread(raw,1,sizeof raw,stdin)==sizeof raw && fread(widths,1,128,stdin)==128);
    Event e;
    while(fread(&e,sizeof e,1,stdin)==1){
        auto [f,l,p,c,d,y]=e;
        if(l==~0u)continue;
        assert(f<5 && raw[d]==(y?10:32) && raw[d+1]==c);
        U left=0,right=0;
        for(U j=d;j>starts[f]&&raw[j-1]!=10;--j)left+=f?1:widths[raw[j-1]];
        for(U j=d+1;raw[j]>32;j++)right+=f?1:widths[raw[j]];
        U key=f<2?2*((p-97)/3)+(c<97):0;
        assert(key<32);
        rows.push_back({f,left,right,key,y});
    }
    assert(rows.size()==248986);
    Plan plan=original;
    for(int group=0;group<3;group++){
        Plan best=plan;
        size_t cost=encode(plan).size();
        for(U step=group?1:9;step<=(group?7:17);step++)
          for(U scale=group?0:7;scale<=(group?24:13);scale+=(group?2:1))
            for(U bias=0;bias<step;bias++){
                Plan p=plan;
                p[group]={scale,bias,step,group?min(63u,100/step):63u};
                auto n=encode(p).size();
                printf("%d %u %u %u %u %zu\n",group,scale,bias,step,p[group].cap,n);
                if(n<cost){best=p;cost=n;}
            }
        plan=best;
        auto bytes=encode(best);
        auto f=fopen(("side"+to_string(group)).c_str(),"wb");
        assert(f && fwrite(bytes.data(),1,bytes.size(),f)==bytes.size());fclose(f);
    }
}
