// MODE 0 single, 1 parallel, 2 residual, 3 specialized, 4 learned gate.
#ifdef ENCODE
#include <cstdio>
#else
extern "C" const unsigned char packet[], packet_end[];
static unsigned char result[LENGTH];
static long call(long n,long a=0,unsigned char *b=nullptr,long c=0){
    asm volatile("syscall":"+a"(n):"D"(a),"S"(b),"d"(c):"rcx","r11","memory");
    return n;
}
#endif
using U=unsigned;
#ifndef PARALLEL
#define PARALLEL 2
#endif
constexpr int K=MODE==1?PARALLEL:(MODE?2:1);
#ifndef EXPERT_WIDTH
#define EXPERT_WIDTH (256/K)
#endif
constexpr int W=EXPERT_WIDTH;
static_assert(W>0 && W<=256);
static_assert(K==1 || K==2 || K==4 || K==8);
static float rows[K][32768][W], weights[K][256][W], hidden[K][W];
static unsigned short counts[1<<20][2];
static float gates[256];
static float bounded(float x){return x<-15?-15:x>15?15:x;}
static float logistic(float x){
    int bits=1065353216-int(bounded(x)*8388608);
    return 1/(1+__builtin_bit_cast(float,bits));
}
static float logit(float p){
    return (__builtin_bit_cast(int,p)-__builtin_bit_cast(int,1-p))/8388608.f;
}
static float dot(float *a,float *b){
    float x=0;
    for(int i=0;i<W;i++)x+=a[i]*b[i];
    return x;
}
static U hashKey(U x){return x*2654435761u;}
#ifdef ENCODE
int main(){
#else
extern "C" __attribute__((force_align_arg_pointer)) void start(){
    auto src=packet;
    U code=0;
    for(int i=0;i<4;i++)code=code*256+*src++;
#endif
    U lo=0,hi=~0u,h=0;
    for(U pos=0;pos<LENGTH;pos++){
#ifdef ENCODE
        int byte=getchar();
        if(byte<0)return 1;
#endif
        U key[3]={h&255,256+(hashKey(h&65535)>>18),16640+(hashKey(h)>>19)};
        for(int j=0;j<K;j++){
            U seed=hashKey(h+1+7919*j);
            for(int i=0;i<W;i++){
                seed=1664525*seed+1013904223;
                float x=hidden[j][i]*.75f+(int(seed>>24)-128)/1024.f;
                for(U k:key)x+=rows[j][k][i];
                hidden[j][i]=x/(1+__builtin_fabsf(x));
            }
        }
        float grad[K][W]={};
        U node=1;
        for(int bit=7;bit>=0;bit--){
            U ids[5];
            float prior=.5f;
            for(int k=0;k<5;k++){
                U ctx=k==4?h:h&((1u<<(8*k))-1);
                U id=ids[k]=hashKey(ctx^(node*7919+k*123457))>>12;
                auto c=counts[id];
                prior=(c[1]+3*prior)/(c[0]+c[1]+3);
                prior=prior<.0001f?.0001f:prior>.9999f?.9999f:prior;
            }
            float base=logit(prior), z[K],p[K];
            for(int j=0;j<K;j++){
                z[j]=dot(hidden[j],weights[j][node]);
                p[j]=logistic(base+z[j]);
            }
            float q=p[0],gate=.5f;
            U route=((h&255)>=97&&(h&255)<=122);
#if MODE==1
            for(int j=1;j<K;j++) q+=p[j];
            q/=K;
#elif MODE==2
            q=logistic(base+z[0]+z[1]);
#elif MODE==3
            q=p[route];
#elif MODE==4
            gate=logistic(gates[node]);
            q=p[0]+gate*(p[1]-p[0]);
#endif
            U prob=1+U(q*65533), mid=lo+((unsigned long long)(hi-lo)*prob>>16);
#ifdef ENCODE
            U y=(byte>>bit)&1;
#else
            U y=code<=mid;
#endif
            if(y)hi=mid;else lo=mid+1;
            while((lo>>24)==(hi>>24)){
#ifdef ENCODE
                putchar(lo>>24);
#else
                if(src==packet_end)call(60,2);
                code=code*256+*src++;
#endif
                lo<<=8;hi=hi*256+255;
            }
#if MODE==4
            gates[node]=bounded(gates[node]+.125f*(y-q)*(p[1]-p[0]));
#endif
            for(int j=0;j<K;j++){
                if(MODE==3&&route!=U(j))continue;
                float error=y-((MODE==2&&j)?q:p[j]);
                for(int i=0;i<W;i++){
                    float &w=weights[j][node][i];
                    grad[j][i]+=w*error;
                    w+=.03125f*error*hidden[j][i];
                }
            }
            for(U id:ids){
                auto c=counts[id];
                if(++c[y]>=1024){c[0]/=2;c[1]/=2;}
            }
            node=node*2+y;
        }
        for(int j=0;j<K;j++)for(int i=0;i<W;i++){
            float a=1-__builtin_fabsf(hidden[j][i]);
            for(U k:key)rows[j][k][i]+=.015625f*a*a*grad[j][i];
        }
        h=h*256+(node-256);
#ifndef ENCODE
        result[pos]=node-256;
#endif
    }
#ifdef ENCODE
    for(int i=0;i<4;i++){putchar(lo>>24);lo<<=8;}
#else
    for(U off=0;off<LENGTH;){
        long n=call(1,1,result+off,LENGTH-off);
        if(n<=0)call(60,1);
        off+=n;
    }
    call(60,0);
#endif
}
