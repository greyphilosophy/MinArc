// Four forward tangents for the transferred online mixer. Each trajectory
// includes the derivative of all earlier causal weight updates.
// Project Bernoulli curvature without materializing a 272 by 272 matrix.
#include <cstdint>
#include <cstdlib>
#include <cmath>
#include <ctime>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <vector>
using U=unsigned;
using H=uint16_t;
constexpr int N=18022496,B=4096;
struct Rec {float p; H u; uint8_t y,group;};
// Differentiate the state in four directions simultaneously.
// The third is a causal interaction with the previous teacher mistake.
// The fourth is the contrast between the two groups on a mistake.
using V=double __attribute__((vector_size(32)));
static V tangent[24064][17];
static unsigned char omit[N];
static const unsigned masks[]={448,11283,3073,0,0,8192,16900,16452,50116,17348,16384,16836,0,16868,37868,0,17249};
static U history[N],err[N];
static Rec rec[N];
static H levels[N],data[B][16];
static float stretch(U p) {
    float x=2*p+1,y=8191-2*p;
    int i,j; memcpy(&i,&x,4);memcpy(&j,&y,4);
    return (i-j)*(1.f/8388608);
}
int main(int argc,char**argv){
    FILE *src=fopen(argv[1],"rb"),*pp=fopen(argv[2],"rb"),*trace=fopen("transfer/raw15","rb");
    if(!src||!pp||!trace||fread(rec,8,N,trace)!=N||fread(levels,2,N,pp)!=N)return 2;
    FILE *skip=fopen("omit","rb");
    if(!skip||fread(omit,1,N,skip)!=N)return 9;
    V gradient{};
    double h[4][4]={};
    U prev=0,fail=0;
    for(int i=0;i<N;i++){
        history[i]=prev;
        prev=prev*2+rec[i].y;
    }
    // Recreate past mistakes using the base forecast, never the corrected forecast.
    fail=0;
    for(int i=0;i<N;i+=B){
        int n=std::min(B,N-i);
        if(fread(data,32,n,src)!=n)return 3;
        for(int j=0;j<n;j++){
            if((data[j][0]&1)!=rec[i+j].y)return 4;
            err[i+j]=fail;
            fail=fail*2+(rec[i+j].y^(data[j][0]>=4096));
        }
    }
    constexpr double rate=18./(16*8192);
    for(int i=0;i<N;i+=B){
        int n=std::min(B,N-i);
        if(fseek(src,long(i)*32,SEEK_SET)||fread(data,32,n,src)!=n)return 5;
        for(int j=0;j<n;j++){
            int t=i+j;
            auto f=data[j];
            U hist=history[t],fails=err[t],p=f[0]>>1,guess=p>=2048;
            U order=f[6]&255, file=f[6]>>8;
            U prefix=f[7]&255,q=(guess?4095-p:p)+1,lg=31-__builtin_clz(q), confidence=lg+16*(file>=10);
            U idx[]={0,1+order,321u+f[7],577+(hist&255),833+((order&15)*64)+(fails&63),2048+prefix*8+(order&7),4096+prefix*16+(file&15),8192+prefix*8+(fails&7),10240+(hist&1023),15872+(((hist>>8)&232)<<5)+(hist&31),11520+confidence*8+(order&7),11776+confidence*32+(fails&31),13056+(hist&31)*16+(order&15),13568+(fails&1023),14592+((hist>>8)&255),14848+(hist&127)*8+(fails&7)};
            double x[17];
            float base=stretch(p);
            x[0]=base;
            for(int k=1;k<14;k++)x[k]=stretch(f[k<=5?k:k+2])-base;
            x[14]=1;x[15]=guess?1:-1;x[16]=stretch(levels[t])-base;
            double pr=rec[t].p,y=rec[t].y;
            double gain=pr*(8191-2*p)/((1-pr)*(2*p+1));
            double slope=(gain>1./256 && gain<256)?std::ldexp(1.,std::ilogb(gain))/gain:0.;
            V dz{};
            for(int r=0;r<16;r++){
                if(idx[r]>=24064)return 6;
                for(int k=0;k<17;k++)dz+=tangent[idx[r]][k]*x[k];
            }
            V logit=dz*slope;
            double var=pr*(1-pr);
            if(!omit[t]){
                gradient+=logit*((pr-y)/std::log(2.));
                for(int l=0;l<4;l++)for(int m=0;m<4;m++)
                    h[l][m]+=logit[l]*logit[m]*(var/std::log(2.));
            }
            double miss=fails&1;
            V dirs[2]={{1,0,miss,miss},{0,1,miss,-miss}};
            V step[2];
            for(int q=0;q<2;q++)
                step[q]=(dirs[q]*(y-pr)-logit*(var*(q?2.:.75)))*rate;
            for(int r=0;r<16;r++)
                for(int k=0;k<17;k++)
                    tangent[idx[r]][k]+=step[(masks[k]>>r)&1]*x[k];
        }
    }
    for(int l=0;l<4;l++){
        printf("%.15g ",gradient[l]);
        for(double x:h[l])printf("%.15g ",x);
        puts("");
    }
}
