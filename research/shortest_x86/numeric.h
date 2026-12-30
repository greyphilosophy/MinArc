// Fixed-width Calgary geo records. Inputs outside the exact sample grid are
// rejected by a full round trip before any image is admitted.
namespace geo {
using U=unsigned;
using B=unsigned char;
struct Counts { U n[2]; };
static Counts model[2048];
#ifdef ENCODE_REGION
struct Event {U p,bit;};
static Event events[2000000];
static int used;
#endif
struct Coder {
    U x=0,lo=0,hi=~0u;
    const B *cursor;
    int bit(int c,int y) {
        auto &r=model[c];
        U p=(4096*r.n[1]+2048)/(r.n[0]+r.n[1]+1);
        if(!p)p=1;
#if ANS
#ifdef ENCODE_REGION
        events[used++]={p,(U)y};
#else
        U residue=x&4095;
        y=residue<p;
        x=(x>>12)*(y?p:4096-p)+residue-(y?0:p);
        while(x<(1u<<23)) x=x*256+*cursor++;
#endif
#else
        U mid=lo+((unsigned long)(hi-lo)*p>>12);
#ifndef ENCODE_REGION
        y=x<=mid;
#endif
        if(y) hi=mid;else lo=mid+1;
        while((lo^hi)<(1u<<24)){
#ifdef ENCODE_REGION
            putchar(lo>>24);
#else
            x=x*256+*cursor++;
#endif
            lo<<=8;hi=hi*256+255;
        }
#endif
        if(++r.n[y]>=2048) {r.n[0]/=2;r.n[1]/=2;}
        return y;
    }
    // Unary magnitude class followed by the remaining binary digits.
    U integer(U v,int context) {
        U k=0;
        ++v;
        while(k<31 && bit(context*64+k,(v>>(k+1))!=0)) ++k;
        U z=1;
        while(k) {--k; z=z*2+bit(context*64+32+k,v>>k&1);}
        return z-1;
    }
    void finish(){
#ifdef ENCODE_REGION
#if ANS
        static B out[4000000];
        B *p=out+sizeof(out);
        x=1u<<23;
        while(used){
            auto a=events[--used];
            U f=a.bit?a.p:4096-a.p;
            while(x>=(f<<19)){*--p=x; x>>=8;}
            x=(x/f<<12)+x%f+(a.bit?0:a.p);
        }
        for(int k=0;k<4;k++) {*--p=x;x>>=8;}
        fwrite(p,1,out+sizeof(out)-p,stdout);
#else
        for(int k=0;k<4;k++,lo<<=8)putchar(lo>>24);
#endif
#endif
    }
};
static int absval(int v){return v<0?-v:v;}
#ifdef ENCODE_REGION
static int rank(U word) {
    if(!word)return 0;
    int exp=word>>24&127;
    if(exp<63||exp>69)__builtin_trap();
    int v=word&0xffffff;
    v=exp<=66?v>>(10+4*(66-exp)):(v>>8)+12288+61440*(exp-67);
    return word>>31?-v:v;
}
#endif
static U word(int v) {
    if(!v)return 0;
    U m=absval(v),exp=66;
    if(m<16384){
        m<<=10;
        while(m<1048576){m<<=4;--exp;}
    }else{
        exp=67;
        m-=12288;
        while(m>=65536){m-=61440;++exp;}
        m<<=8;
    }
    return ((U)(v<0)<<31)|(exp<<24)|m;
}
// Keep the old factor-four forecast transform for previously priced readers.
// Composition selects the monotone base-16 map used in Regions.grid.
#ifndef GEO_STEP
#define GEO_STEP 4
#endif
static int physical(int v) {
    int x=absval(v),factor=1;
    if(x>=16384){factor=4;x-=12288;while(x>=65536){factor*=GEO_STEP;x-=61440;}}
    return (v<0?-x:x)*factor;
}
static int quantize(int v) {
    int x=absval(v),offset=0;
    if(x>=16384){
        offset=12288;
        x/=4;
        while(x>=65536){x/=GEO_STEP;offset+=61440;}
    }
    return v<0?-(x+offset):x+offset;
}
constexpr int K=ORDER;
struct Predictor {
    double a[K],hist[K],P[K][K];
    double predict(int order=K){
        double y=0;
        for(int i=0;i<order;i++)y+=a[i]*hist[i];
        return y;
    }
    void train(double value,double prediction,int order=K,double decay=.995){
        double q[K]={},d=decay;
        for(int i=0;i<order;i++){
            for(int j=0;j<order;j++)q[i]+=P[i][j]*hist[j];
            d+=hist[i]*q[i];
        }
        for(int i=order-1;i>=0;--i){
            double g=q[i]/d;
            a[i]+=g*(value-prediction);
            for(int j=0;j<order;j++)P[i][j]=(P[i][j]-g*q[j])/decay;
            hist[i]=i?hist[i-1]:value;
        }
    }
};
#ifndef SEGMENT
static void run(B *output,const B *packet){
    Coder ac{};
#ifndef ENCODE_REGION
    ac.cursor=packet;
    for(int j=0;j<4;j++)ac.x=ac.x*256+*ac.cursor++;
#endif
    U header[48]={};
    for(int start=0;start<25600;){
        int size=start%3108==2788?320:1394;
        Predictor pred{};
        for(int i=0;i<K;i++)pred.P[i][i]=.01;
        U scale=8192;
        for(int j=0;j<size && start+j<25600;j++){
            B *b=output+4*(start+j);
            U w=0;
#ifdef ENCODE_REGION
            for(int i=0;i<4;i++) w=w*256+b[i];
#endif
            if(j<48){
                U diff=w^header[j];
                w=header[j];
                for(int s=31;s>=0;s--) w^=(U)ac.bit(1536+s,diff>>s&1)<<s;
                header[j]=w;
            }else{
                double p=pred.predict();
                int guess=p>200000?200000:p< -200000?-200000:int(p);
#if PHYSICAL
                guess=quantize(p>4000000?4000000:p< -4000000?-4000000:int(p));
#endif
                U zig=0;
#ifdef ENCODE_REGION
                int delta=rank(w)-guess;
                zig=2*absval(delta)-(delta<0);
#endif
                zig=ac.integer(zig,31-__builtin_clz(scale|1));
                scale=scale-scale/8+zig;
                int value=guess+int((zig>>1)^-(zig&1));
#if PHYSICAL
                pred.train(physical(value),p);
#else
                pred.train(value,p);
#endif
                w=word(value);
            }
            for(int i=3;i>=0;i--){b[i]=w;w>>=8;}
        }
        start+=size;
    }
    ac.finish();
}
#endif
}
