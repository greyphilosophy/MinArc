#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstdint>
#include "knowledge.h"
static Team<31> all;
static double loss[2][4096],gain[32];
static unsigned changed[5],better[5],different[5][5],overlap[5][5];
int main(int argc,char **argv){
    if(argc!=2)return 1;
    unsigned n=atoi(argv[1]);
    if(n>18022496)return 2;
    for(int i=0;i<4096;i++){
        loss[1][i]=-log2((2*i+1)/8192.);
        loss[0][i]=-log2((8191-2*i)/8192.);
    }
    FILE *trace=fopen("events","wb");
    if(!trace)return 3;
    for(unsigned t=0;t<n;t++){
        uint16_t v;
        if(fread(&v,2,1,stdin)!=1)return 4;
        unsigned p=v>>1,y=v&1;
        if(p>4095)return 5;
        all.forecast(p);
        int16_t row[6]={int16_t(v)};
        for(unsigned i=0;i<5;i++){
            int d=row[i+1]=all.delta[i];
            if(!d)continue;
            changed[i]++;
            better[i]+=y?(d>0):(d<0);
            for(unsigned j=0;j<5;j++)overlap[i][j]+=all.delta[j]!=0;
        }
        if(fwrite(row,2,6,trace)!=6)return 6;
        int sums[32]={};
        for(int i=0;i<5;i++){
            for(int j=0;j<i;j++)different[i][j]+=row[i+1]!=row[j+1];
            for(int m=0;m<(1<<i);m++){
                int k=m+(1<<i);
                int d=sums[k]=sums[m]+row[i+1];
                if(d)gain[k]+=loss[y][p]-loss[y][bounded(int(p)+d)];
            }
        }
        all.learn(y);
        if((t+1)%65536==0 || t+1==n){
            for(auto &x:gain){printf("%.12g ",x);x=0;}
            puts("");
        }
    }
    for(int i=0;i<5;i++){
        printf("%u %u ",changed[i],better[i]);
        for(int j=0;j<5;j++)printf("%u %u ",overlap[i][j],different[i][j]+different[j][i]);
        puts("");
    }
    return fclose(trace) || getchar()!=EOF;
}
