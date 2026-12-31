#include <cstdio>
#include <cassert>
#include <vector>
#include <algorithm>
#include "window.h"
#include "runs.h"
using U=unsigned;
using B=unsigned char;
static B data[3141622],widths[128];
static int starts[]={111261,880032,2238715,2291876,1593288};
struct Event {U file,l,p,c,d,y;};
int main(int argc,char**argv){
    assert(argc==3 && fread(data,1,sizeof data,stdin)==sizeof data && fread(widths,1,128,stdin)==128);
    U n=atoi(argv[1]),active=atoi(argv[2]);
    std::vector<B> out(1);
    unsigned long long low=0;
    U r=~0u,prev=~0u,counts[4096][2],hist[33]={},total=0;
    Window w{};
    Runs stat;
    Event e;
    while(fread(&e,sizeof e,1,stdin)==1){
        auto [f,l,p,c,d,y]=e;
        if(l==~0u){assert(y==1);continue;}
        assert(f<5 && data[d]==(y?10:32) && data[d+1]==c);
        if(prev!=f){
            for(auto& a:counts)a[0]=a[1]=1;
            prev=f;w={};
        }
        U left=0,right=0;
        for(U j=d;j>U(starts[f])&&data[j-1]!=10;--j)
            left+=f?1:widths[data[j-1]];
        for(U j=d+1;data[j]>32;j++)right+=f?1:widths[data[j]];
        U key=f<2?2*((p-97)/3)+(c<97):0;
        U idx=(!f?std::min(63u,(left+right*10/16+5)/13):
            std::min(100u,left+right*(f==1?2:4)/4)/(f==1?5:3))*32+key;
        assert(idx<2048);
        if(!n)stat.add(y);
        U flip=(active && !n)?(w.history&1):0;
        if(active && !n)w.observe(y);
        if(active && n){
            U grid=w.key(n);
            hist[grid]++;
            idx+=2048*(grid==1);
            w.observe(y);
        }
        U *a=counts[idx];
        r/=a[0]+a[1];
        low+=a[flip]*r*(y^flip);
        r*=a[y];assert(r);
        a[y]+=f==1?2:5;
        if(low>>32){
            size_t j=out.size()-1;
            while(out[j]==255){out[j]=0;assert(j);--j;}
            ++out[j];low=U(low);
        }
        while(r<(1u<<24)){out.push_back(low>>24);low=U(low<<8);r<<=8;}
        total++;
    }
    assert(total==248986);
    for(int j=3;j>=0;j--)out.push_back(low>>(8*j));
    auto f=fopen("side","wb");assert(f && fwrite(out.data(),1,out.size(),f)==out.size());fclose(f);
    if(!n){stat.report();puts("");}
    printf("[");
    for(U d=1;d<=n;d++)printf("%s%u",d==1?"":",",hist[d]);
    puts("]");
}
