// Compress just the decoder prefix. The arithmetic payload is already coded.
// The builder and reader use identical model updates and integer intervals.
typedef unsigned U;
typedef unsigned char B;
typedef unsigned long Z;
#ifdef HOST
#include <stdio.h>
#include <stdlib.h>
#define READ() ((B)getchar())
#ifdef PACK_LIMIT
// A byte already emitted cannot be recovered by a later suffix.
static unsigned committed;
#define WRITE(x) do { if (putchar((B)(x)) == EOF) exit(1); \
    if (++committed >= PACK_LIMIT) exit(73); } while (0)
#else
#define WRITE(x) putchar((B)(x))
#endif
#else
extern const B packet[], packet_end[];
static B recovered[LENGTH];
#define READ() (*in++)
#define WRITE(x) ((void)0)
#endif

#ifdef MIX_PREFIX
// Mills Calgary mask set with four adaptive weight banks. The prefix
// reader exits via execveat before the Calgary model allocates its tables.
static float counts[1<<22][2],weights[6400][32];
#ifdef DISCOVERY_MASK
#include "masks.inc"
#else
static const Z masks[]={
    0,255,0xff00,0xffc7,0xc7,0xe700c0,0x78ffe0,0xc0c7c0ff,
    0xff008080fc,0xc78080ff,0xe7ff3f7f000103,0x80fce0e000e0e0,
    0xf8c0,0xf8,0xfff001001f00001f,0xff78000000c0ff,0xff80c7,0xe0,
    0xc7fe00,0xfe80e70f80,0x7f1f001f000000e0,0x3880,0xfcff,0xfee70080,
    0xc0c7f8,0x3fe,0xc701,0xff80c707,0xc0ff,0xff010000,0x1000000,0x3c
};
#endif
#ifndef PREFIX_WIDTH
#define PREFIX_WIDTH 32
#define PREFIX_PRIOR .014f
#define PREFIX_ALPHA .05f
#define PREFIX_RATE 8.77e-11f
#endif
#ifndef FOURTH
#define FOURTH(h) (((h)>>16)&255)
#endif
#ifndef MASKED_HISTORY
#define MASKED_HISTORY(k,v) (v)
#endif
typedef union {float f; int i;} Bits;
#else
static B counts[1<<21][2];
#endif
static void code(void) {
    U low=0,high=~0u;
#ifdef MIX_PREFIX
    Z history=0;
#ifdef DIGIT_MASKS
    const B *p0=digits;
    for(U k=0;k<32;k++){
        while(*p0!=66) masks[k]=masks[k]*256+*p0++;
        p0++;
    }
#endif
    for(int j=0;j<6400;j++)for(int k=0;k<PREFIX_WIDTH;k++)weights[j][k]=PREFIX_PRIOR;
#else
    U history=0;
#endif
#ifndef HOST
    const B *in=packet;
    U x=0;
    for(int i=0;i<4;i++) x=x*256+READ();
#endif
    for(U i=0;i<LENGTH;i++){
#ifdef MOVING
        if(i>=FILTER_SIZE){
            Z row;
            __builtin_memcpy(&row,source+i-25,8);
            history=(history&0xfffffful)|(row<<24);
        }
#endif
        U c=1;
#ifdef HOST
        U byte=READ();
#endif
        for(int b=7;b>=0;--b){
#ifdef MIX_PREFIX
            float *rows[32],feature[32],sum=0;
            U j=7-b;
            float *w[]={weights[c],weights[256+(history&255)*8+j],
                weights[2304+((history>>8)&255)*8+j],weights[4352+FOURTH(history)*8+j]};
            const Z h=0x9e3779b97f4a7c15ul;
            for(U k=0;k<PREFIX_WIDTH;k++){
                float *r=rows[k]=counts[((MASKED_HISTORY(k,(history&masks[k]))*h+k+1)*h+c)*h>>42];
                feature[k]=(Bits){.f=r[1]+PREFIX_ALPHA}.i-(Bits){.f=r[0]+PREFIX_ALPHA}.i;
            }
            for(U t=0;t<4;t++)for(U k=0;k<PREFIX_WIDTH;k++)sum+=feature[k]*w[t][k];
            sum=sum>120000000?120000000:sum< -120000000?-120000000:sum;
            float e=(Bits){.i=0x3f800000+(int)sum}.f;
            float prob=e/(1.f+e);
            U p=1+(U)(65534*prob);
            U mid=low+((Z)(high-low)*p>>16);
#else
            B *bank[DEPTH];
            U p=2048,mask=0;
            for(U k=0;k<DEPTH;k++){
                U h=((history&mask)*257+c)*7+k;
                B *a=bank[k]=counts[h*2654435769u>>11];
                U n=a[0]+a[1];
                if(n) p=(p*2+4096*a[1])/(2+n);
                mask=mask*256+255;
            }
            if(!p)p=1;
            U mid=low+((Z)(high-low)*p>>12);
#endif
#ifdef HOST
            U y=byte>>b&1;
#else
            U y=x<=mid;
#endif
            c=c*2+y;
#ifdef MIX_PREFIX
#ifdef MOVING
            static const float rates[]={.6f,2.f,1.25f,1.24f};
#else
            static const float rates[]={.32f,2.f,1.48f,1.24f};
#endif
            for(U t=0;t<4;t++){
                float delta=(y-prob)*PREFIX_RATE*rates[t];
                for(U k=0;k<PREFIX_WIDTH;k++)w[t][k]+=delta*feature[k];
            }
            for(U k=0;k<PREFIX_WIDTH;k++){
                float *r=rows[k];r[y]++;
                float a=r[1-y];
#ifdef MOVING
                float z=1+.04f*a;
#else
                float z=1+.09f*a;
#endif
                if(a>z)r[1-y]=z;
            }
#else
            for(U k=0;k<DEPTH;k++){
                B *a=bank[k];
                if(a[y]<255) a[y]++;
                if(a[1-y]>5) a[1-y]=3+a[1-y]/2;
            }
#endif
            if(y) high=mid; else low=mid+1;
            while((low^high)<(1u<<24)){
                WRITE(low>>24);
#ifndef HOST
                x=x*256+READ();
#endif
                low<<=8; high=high*256+255;
            }
        }
        history=history*256+(B)c;
#ifndef HOST
        recovered[i]=c;
#endif
    }
#ifdef HOST
    for(int j=3;j>=0;--j)WRITE(low>>(8*j));
#else
    if(in!=packet+PACKED)__builtin_trap();
#endif
}

#ifdef HOST
int main(void){code();return getchar()!=EOF || ferror(stdout);}
#else
// Linux loads the exact original ELF. No interpreter or disk files needed.
static long call(long n,long a,long b,long c){
    long r;
    asm volatile("syscall":"=a"(r):"a"(n),"D"(a),"S"(b),"d"(c):"rcx","r11","memory");
    return r;
}
static void send(long fd,const B *p,Z n){
    while(n){
        long r=call(1,fd,(long)p,n);
        if(r==-4)continue;
        if(r<=0)__builtin_trap();
        p+=r;n-=r;
    }
}
__attribute__((noreturn,force_align_arg_pointer)) void start(void){
    code();
#ifdef UNDO_HEADER
    undo_header(recovered+FILTER_SIZE);
#endif
#ifdef NORMALIZE
    // The builder checks that this reversible filter has no collisions.
    #ifndef FILTER_SIZE
#define FILTER_SIZE LENGTH
#endif
    for(U i=0;i<FILTER_SIZE-4;i++) {
        B *p=recovered+i;
        if((p[0]&254)==232 && !p[1] && !p[2] && p[3]){
            U v; __builtin_memcpy(&v,p+1,4);
            U k=__builtin_bswap32(v)-i-5;
            __builtin_memcpy(p+1,&k,4);
            i+=4;
        }
    }
#endif
#ifdef CHECK
    long fd=1;
#else
    long fd=call(319,(long)"minarc",1,0);
#endif
    send(fd,recovered,LENGTH);
    send(fd,packet+PACKED,packet_end-(packet+PACKED));
#ifndef CHECK
    const char *argv[]={"minarc",0};
    register long env asm("r10")=0, flags asm("r8")=4096;
    asm volatile("syscall"::"a"(322L),"D"(fd),"S"(""),"d"(argv),"r"(env),"r"(flags):"rcx","r11","memory");
    call(60,126,0,0);
#else
    call(60,0,0,0);
#endif
    __builtin_unreachable();
}
#endif
