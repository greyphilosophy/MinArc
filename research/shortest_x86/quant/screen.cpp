#include "filter.h"
#include <cstdio>
#include <cassert>
#include <cmath>
struct Row {unsigned short p; unsigned char file,y;};
static Row data[18022496];
int main(int argc,char**argv){
    assert(argc==2 && sizeof(Row)==4);
    auto f=fopen(argv[1],"rb");
    assert(f && fread(data,sizeof data,1,f)==1 && getc(f)==EOF);
    int n,b,g,s,r,h,emit,count;
    while(scanf("%d%d%d%d%d%d%d%d",&n,&b,&g,&s,&r,&h,&emit,&count)==8){
        assert(n>=1 && n<=64 && !(n&(n-1)) && b>=0 && b<=12 &&
               g>=1 && g<=128 && !(g&(g-1)) && r>=8192 && r<=131072 &&
               count>0 && count<=18022496);
        Quant<64> q{};
        double gain=0;
        int changes=0;
        for(int i=0;i<count;i++){
            Row t=data[i];
            int p=q.predict(t.p,b,g,s,n-1);
            assert(p>=0 && p<=32767);
            q.update(t.y,h,r);
            changes+=p!=t.p;
            if(emit){
                t.p=p;
                assert(fwrite(&t,4,1,stdout)==1);
            }else if(p!=t.p)
                gain+=log2((t.y?p+.5:32767.5-p)/(t.y?t.p+.5:32767.5-t.p));
        }
        if(!emit) printf("%.9f %d\n",gain/8,changes);
    }
}
