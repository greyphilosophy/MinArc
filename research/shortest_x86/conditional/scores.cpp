#include <initializer_list>
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <cassert>
struct Row{uint16_t p;uint8_t f,y;};
struct Bin{double g,w;int n;void add(double d,double v){g+=d;w+=v;n++;}};
Bin h[64][256];
int main(){
 auto t=fopen("tape","rb"),s=fopen("signals","rb"),o=fopen("omit","rb");
 unsigned hist=0,fails=0;
 for(int i=0;i<18022496;i++){
 Row r;uint16_t v[16];assert(fread(&r,4,1,t)==1&&fread(v,32,1,s)==1&&r.y==(v[0]&1)&&r.f==v[6]>>8);
 double p=(r.p+.5)/32768;int z=r.p>=16384;
 if(!getc(o)){
 int j=0;
 auto add=[&](int k){h[j++][k&255].add((r.y-p)*(1-2*z),p*(1-p));};
 add(v[6]);add(v[7]);add(i&7);add(hist);add(fails);add(r.f);add(z);
 for(int k=0;k<16;k++){int u=k?v[k]:v[0]>>1;add((z?4095-u:u)>>4);}
 for(int k=0;k<16;k++){int u=k?v[k]:v[0]>>1;add((u>=2048)^z);}
 add(r.p>>7);add((z?32767-r.p:r.p)>>6);
 }
 hist=hist*2+r.y;fails=2*fails+(r.y^(v[0]>=4096));
 }
 for(int j=0;j<41;j++){
 Bin c{};for(int k=0;k<256;k++){auto a=h[j][k];c.g+=a.g;c.w+=a.w;
 for(auto b:{a,c})if(b.w>10)printf("%.4f %d %d %s %.4f\n",b.g*b.g/(2*b.w*log(256)),j,k,b.w==a.w?"eq":"le",b.g/b.w);}
 }
}
