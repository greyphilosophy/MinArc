#include "../correction.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
struct Row {unsigned short p; unsigned char file, y;};
struct Window {unsigned first,n,warm,panel,file;};
static Row trace[18022496];
int main(int argc,char**argv){
    assert((argc==3 || argc==4) && sizeof(Row)==4);
    FILE *f=fopen(argv[1],"rb"), *spec=fopen(argv[2],"r");
    assert(f && spec && fread(trace,sizeof trace,1,f)==1 && getc(f)==EOF);
    Window w;
    std::vector<Window> windows;
    while(fscanf(spec,"%u%u%u%u%u",&w.first,&w.n,&w.warm,&w.panel,&w.file)==5){
        assert(w.warm<=w.first && w.first+w.n<=18022496);
        windows.push_back(w);
    }
    unsigned mask, word, period, shift, mode, denom;
    while(scanf("%u%u%u%u%u%u",&mask,&word,&period,&shift,&mode,&denom)==6){
        assert(mask<=127 && period && period<=8 && !(period&(period-1))
               && shift>=10 && shift<=14 && mode<=2 && denom);
        Correction<4096> retained{};
        for(auto s:windows){
            Correction<4096> fresh{};
            auto& c=argc==4 ? retained : fresh;
            double saved=0;
            for(unsigned i=s.first-s.warm;i<s.first+s.n;i++){
                Row t=trace[i];
                assert(t.file==s.file);
                unsigned lane=(word>>(i%period))&1;
                unsigned p=c.forecast(t.p,mask,lane,1+!!word,shift,mode);
                assert(p<32768);
                c.learn(t.y,1.f/denom,mode,mask);
                if(i>=s.first){
                    double base=t.y?t.p+.5:32767.5-t.p;
                    double next=t.y?p+.5:32767.5-p;
                    saved+=log2(next/base);
                }
            }
            printf("%.12f ",saved);
        }
        puts("");
    }
}
