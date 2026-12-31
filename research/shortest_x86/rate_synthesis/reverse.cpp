// Reverse sweep for a continuous relaxation of the online mixer.
// No extra weight snapshots are needed. The update is affine in the old
// weights once its recorded forecast is fixed, and its Jacobian uses p.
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
static double a[24064][17],g[16][17];
static U history[N],err[N];
static Rec rec[N];
static H levels[N],data[B][16];
static float stretch(U p) {
    float x=2*p+1,y=8191-2*p;
    int i,j; memcpy(&i,&x,4);memcpy(&j,&y,4);
    return (i-j)*(1.f/8388608);
}
int main(int argc,char**argv){
    FILE *src=fopen(argv[1],"rb"),*pp=fopen(argv[2],"rb"),*trace=fopen("raw15","rb");
    if(!src||!pp||!trace||fread(rec,8,N,trace)!=N||fread(levels,2,N,pp)!=N)return 2;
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
    for(int i=((N-1)/B)*B;i>=0;i-=B){
        int n=std::min(B,N-i);
        if(fseek(src,long(i)*32,SEEK_SET)||fread(data,32,n,src)!=n)return 5;
        for(int j=n-1;j>=0;--j){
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
            double pr=rec[t].p,y=rec[t].y,back=0.;
            for(int r=0;r<16;r++){
                if(idx[r]>=24064)return 6;
                auto adj=a[idx[r]];
                for(int k=0;k<17;k++){
                    double ax=adj[k]*x[k];
                    g[r][k]+=ax*((y-pr)*rate);
                    back+=ax;
                }
            }
            double gain=pr*(8191-2*p)/((1-pr)*(2*p+1));
            double slope=(gain>1./256 && gain<256)?std::ldexp(1.,std::ilogb(gain))/gain:0.;
            double dz=((pr-y)/std::log(2.)-pr*(1-pr)*rate*back)*slope;
            for(int r=0;r<16;r++){
                auto adj=a[idx[r]];
                for(int k=0;k<17;k++)adj[k]+=x[k]*dz;
            }
        }
    }
    for(auto &row:g){
        for(double v:row)printf("%.12g ",v);
        puts("");
    }
    fprintf(stderr,"cpu %.6f\n",double(clock())/CLOCKS_PER_SEC);
}
