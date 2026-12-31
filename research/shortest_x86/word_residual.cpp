// Rank conditional corrections to the unchanged object or text forecasts.
// A running mean of prediction errors adjusts the log odds.
#include <initializer_list>
#include <cstdio>
#include <cmath>
#include <cstdint>
struct Row{uint16_t p; uint8_t f,y;};
struct Stat{float error,variance;};
static Stat cell[1<<17];
static Row rows[18022496];
int main(){
 if(fread(rows,4,18022496,stdin)!=18022496)return 1;
#ifndef TEXT_SCREEN
 for(int mode=0;mode<=12;mode++)for(int prior:{4,16,64}){
#else
 for(int mode:{0,1,3,5,6,7,9,12,13,14,15,16})for(int prior:{64,256}){
#endif
    for(auto &s:cell)s={};
    double bits=0;
    uint64_t h=0;
    unsigned i=0;
#ifndef TEXT_SCREEN
    for(int j=18022496-1974520;j<18022496;j++){
        Row row=rows[j];
        if(row.f!=11)return 2;
        int bit=i&15,lag=16-(i&15);
#else
    for(Row row:rows){
        if(row.f>=10)break;
        int bit=i&7,lag=16-(i&15);
#endif
        unsigned last=(h>>(16-lag))&65535;
        unsigned prefix=h&((1u<<bit)-1);
        unsigned q=0;
        switch(mode){
            case 1:q=bit;break;
            case 2:q=bit*256+(last>>8);break;
            case 3:q=bit*256+(last&255);break;
            case 4:q=(1u<<bit)+prefix;break;
            case 5:q=bit*256+(h&255);break;
            case 6:q=bit*256+((h>>8)&255);break;
            case 7:q=bit*256+((h>>16)&255);break;
            case 8:q=bit*16+(last>>12);break;
            case 9:q=bit*256+((h>>24)&255);break;
            case 10:q=bit*256+((h>>32)&255);break;
            case 11:q=bit*256+((h>>12)&255);break;
            case 12:q=(bit*16+(last>>12))*256+(h&255);break;
            case 13:q=(row.f*8+bit)*256+(h&255);break;
            case 14:q=(row.f*8+bit)*256+((h>>8)&255);break;
            case 15:q=(row.f*8+bit)*256+((h>>16)&255);break;
            case 16:q=(row.f*8+bit)*256+last%256;break;
        }
        auto &s=cell[q];
        double p=(row.p+.5)/32768;
        double odds=mode?exp(s.error/(prior+s.variance)):1;
        double prob=p*odds/(1-p+p*odds);
        bits-=log2(row.y?prob:1-prob);
        s.error+=row.y-p;
        s.variance+=p*(1-p);
        h=2*h+row.y;
        i++;
    }
    printf("%d %d %.3f\n",mode,prior,bits/8);fflush(stdout);
    if(!mode)break;
 }
}
