#define GEO_STEP 16
// Calgary numerical routes. Use the same signed grid and RLS primitives as
// the regional reader. Header placement and entropy model are independent.
#include "numeric.h"
namespace geo {
struct Span { short length; B order, memory; };
// Preset from the Mills Calgary segment lengths, orders and decay classes.
// Negative lengths denote header words. Memory is the inverse decay loss.
#ifdef DISCOVERY_PLAN
#include "learned.inc"
#else
static constexpr Span plan[]={
    {-48,0,0},{1346,20,128},
    {-48,0,0},{1346,24,64},
    {-48,0,0},{272,6,32},
    {-48,0,0},{1346,24,64},
    {-48,0,0},{576,20,32},{770,24,64},
    {-48,0,0},{272,6,16},
    {-48,0,0},{556,6,16},{790,20,128},
    {-48,0,0},{512,8,16},{834,16,128},
    {-48,0,0},{164,20,16},{108,16,128},
    {-48,0,0},{1346,28,128},
    {-48,0,0},{456,28,64},{890,8,64},
    {-48,0,0},{128,12,16},{144,24,64},
    {-48,0,0},{1346,24,128},
    {-48,0,0},{1346,12,64},
    {-48,0,0},{272,8,16},
    {-48,0,0},{832,8,32},{514,28,128},
    {-48,0,0},{512,6,16},{834,16,32},
    {-48,0,0},{272,16,128},
    {-48,0,0},{1346,28,128},
    {-48,0,0},{1346,28,128},
    {-48,0,0},{20,4,128},{252,28,32},
    {-48,0,0},{1346,20,128},
    {-48,0,0},{1346,8,64},
    {-28,0,0},{292,16,128},
    {-48,0,0},{256,8,16},{432,24,64},
};
#endif
using W=unsigned long;
constexpr U base=1u<<28;
// Only a subset of the representable words occurs. Each next band
// has 11520 occupied positions, with four times the spacing.
constexpr int limit=72960;
static int compact(int x){
    int a=absval(x),offset=0;
    while(a>=15360){a/=4;offset+=11520;}
    return x<0?-(a+offset):a+offset;
}
static int expand(int x){
    int a=absval(x),step=1;
    while(a>=15360){a-=11520;step*=4;}
    return (x<0?-a:a)*step;
}
static double magnitude(double x){return x<0?-x:x;}
// A smoothed heavy-tailed CDF at physical cell boundaries, with one
// reserved slot for every signed rank, including both tail cells.
static U cut(int i,double mean,double scale){
    if(i<=-limit+1)return 0;
    if(i>=limit)return base;
    double z=(.5*(expand(i-1)+expand(i))-mean)/scale;
    double root;
#if LAW == 1
    double v=2.56+z*z;
#elif LAW == 2
#ifdef GEO_TENTHS
    double v=GEO_TENTHS*GEO_TENTHS*.01+z*z;
#else
    double v=4.84+z*z;
#endif
#else
    double v=1+z*z;
#endif
    asm("sqrtsd %1,%0":"=x"(root):"x"(v));
#if LAW == 1 || LAW == 2
    double u=z/root,t=u*u;
#if LAW == 1
    double p=.5+.25*u*(3-t);
#else
#ifdef GEO_PRIOR
    // Evaluate the smaller tail directly. The expanded polynomial can
    // reverse two adjacent cuts by one tick when the CDF rounds to one.
    double a=magnitude(u),b=1-a;
    double tail=b*b*b*(8+a*(9+3*a))/16;
    double p=u<0?tail:1-tail;
#else
    double p=.5+u*(15+t*(3*t-10))/16;
#endif
#endif
    return i+limit+U((p<0?0:p>1?1:p)*(base-2*limit));
#else
    return i+limit+U((.5+.5*z/root)*(base-2*limit));
#endif
}
struct Direct {
    W state;
    const B *p;
#ifdef ENCODE_REGION
    struct Entry {U a,f;};
    Entry q[80000];
    int count;
#endif
    void update(U a,U f){
#ifdef ENCODE_REGION
        if(!f || count>=80000)__builtin_trap();
        q[count++]={a,f};
#else
        state=(state>>28)*f+(state&(base-1))-a;
        while(state<(1ul<<35))state=state*256+*p++;
#endif
    }
    int sample(int value,double mean,double scale){
#ifndef ENCODE_REGION
        int hi=limit;value=1-limit;
        while(hi-value>1){
            int m=value+(hi-value)/2;
            if(cut(m,mean,scale)>(state&(base-1)))hi=m;else value=m;
        }
#endif
        U a=cut(value,mean,scale);
        update(a,cut(value+1,mean,scale)-a);
        return value;
    }
    void finish(){
#ifdef ENCODE_REGION
        static B bytes[400000];
        B *out=bytes+sizeof bytes;
        state=1ul<<35;
        while(count){
            auto e=q[--count];
            while(state>=(W(e.f)<<15)){*--out=state;state>>=8;}
            state=(state/e.f<<28)+state%e.f+e.a;
        }
        for(int j=0;j<6;j++){*--out=state;state>>=8;}
        fwrite(out,1,bytes+sizeof bytes-out,stdout);
#endif
    }
};
static void run(B *output,const B *packet){
    #if EMBED
    static B headers[4800];
#ifndef ENCODE_REGION
    __builtin_memcpy(headers,packet,4800);
    packet+=4800;
#endif
#endif
    Coder ac{};
    Direct dist{};
#ifndef ENCODE_REGION
#if DIRECT
    dist.p=packet;
    for(int i=0;i<6;i++)dist.state=dist.state*256+*dist.p++;
#else
    ac.cursor=packet;
    for(int i=0;i<4;i++)ac.x=ac.x*256+*ac.cursor++;
#endif
#endif
    U prev[48]={};
    int record=-1;
    Predictor pred{};
    U scale=8192;
    double width=1024;
    bool reset=true;
    int k=16;
    double decay=.995;
    for(auto span:plan){
        bool head=span.length<0;
        if(head){++record;reset=true;scale=8192;width=1024;}
        else if(reset || SEGMENT){
            reset=false;
            if(SEGMENT){k=span.order;decay=1.-1./span.memory;}
            pred={};
#ifdef GEO_PRIOR
            for(int j=0;j<k;j++)pred.P[j][j]=1./(1u<<GEO_PRIOR);
#else
            for(int j=0;j<k;j++)pred.P[j][j]=.01;
#endif
        }
        for(int j=0;j<absval(span.length);j++,output+=4){
            U w=0;
#ifdef ENCODE_REGION
            for(int i=0;i<4;i++)w=w*256+output[i];
#endif
            if(head){
                U d=w-prev[j];
#if EMBED
                for(int l=0;l<4;l++){
                    B &b=headers[(4*j+l)*25+record];
#ifdef ENCODE_REGION
                    b=d>>(8*l);
#else
                    d=(l?d:0)|(U(b)<<(8*l));
#endif
                }
#else
                U bits=0;
                for(int l=31;l>=0;l--){
                    U bit=d>>l&1;
#if DIRECT
                    auto &r=model[l];
                    U p=U((W(base-2)*(2*r.n[1]+1))/(2*(r.n[0]+r.n[1]+1)))+1;
#ifndef ENCODE_REGION
                    bit=(dist.state&(base-1))<p;
#endif
                    dist.update(bit?0:p,bit?p:base-p);
                    ++r.n[bit];
#else
                    bit=ac.bit(1536+l,bit);
#endif
                    bits=bits*2+bit;
                }
                d=bits;
#endif
                w=prev[j]+=d;
            }else{
                double mean=pred.predict(k);
                int value=0;
#ifdef ENCODE_REGION
                value=compact(physical(rank(w)));
                if(absval(value)>=limit || word(quantize(expand(value)))!=w)__builtin_trap();
#endif
#if DIRECT
                value=dist.sample(value,mean,width);
                double e=magnitude(expand(value)-mean);
#ifdef GEO_MEMORY
                width+=((e<width*GEO_CAP?e:width*GEO_CAP)-width)/GEO_MEMORY;
#elif LAW
                width+=(e<width*5?e:width*5)*.125-width*.125;
#else
                width+=(e<width*6?e:width*6)*.0625-width*.0625;
#endif
                if(width<1)width=1;
#else
                int guess=compact(mean>4000000?4000000:mean< -4000000?-4000000:int(mean));
                int delta=value-guess;
                U z=ac.integer(2*absval(delta)-(delta<0),31-__builtin_clz(scale|1));
                scale=scale-scale/8+z;
                value=guess+int((z>>1)^-(z&1));
#endif
                pred.train(expand(value),mean,k,decay);
                w=word(quantize(expand(value)));
            }
            for(int i=3;i>=0;i--){output[i]=w;w>>=8;}
        }
    }
#if EMBED && defined(ENCODE_REGION)
    fwrite(headers,1,4800,stdout);
#endif
#if DIRECT
    dist.finish();
#else
    ac.finish();
#endif
}
}
