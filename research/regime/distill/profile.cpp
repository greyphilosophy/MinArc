#include <cstdio>
#include <cmath>
#include <algorithm>
#include <cstdint>
struct Row{uint16_t p;uint8_t f,y;};
int main(){
    auto a=fopen("teacher","rb"),b=fopen("student","rb");if(!a||!b)return 1;
    double loss[12]={},kl[12]={},count[12]={},pos[12]={},neg[12]={};
    Row x,y;unsigned n=0;
    while(fread(&x,4,1,a)){
        if(fread(&y,4,1,b)!=1||x.f!=y.f||x.y!=y.y||x.f>=12)return 2;
        double t=(x.p+.5)/32768,q=(y.p+.5)/32768;
        int j=x.f;count[j]++;n++;
        double delta=log(x.y?t/q:(1-t)/(1-q))/log(256);
        loss[j]+=delta;pos[j]+=std::max(delta,0.);neg[j]+=std::min(delta,0.);
        kl[j]+=(t*log(t/q)+(1-t)*log((1-t)/(1-q)))/log(256);
    }
    if(n!=18022496||getc(b)!=EOF)return 3;
    for(int j=0;j<12;j++)printf("%d %.0f %.6f %.6f %.6f %.6f\n",j,count[j],loss[j],kl[j],pos[j],neg[j]);
}
