// Compress just the decoder prefix. The arithmetic payload is already coded.
// The build tool and the small standalone reader use the same integer model.
typedef unsigned U;
typedef unsigned char B;
typedef unsigned long Z;
#ifdef HOST
#include <stdio.h>
#include <stdlib.h>
#define READ() ((B)getchar())
#define WRITE(x) putchar((B)(x))
#else
extern const B packet[], packet_end[];
static B recovered[LENGTH];
#define READ() (*in++)
#define WRITE(x) ((void)0)
#endif

static B counts[1<<21][2];
static void code(void) {
    U low=0,high=~0u,history=0;
#ifndef HOST
    const B *in=packet;
    U x=0;
    for(int i=0;i<4;i++) x=x*256+READ();
#endif
    for(U i=0;i<LENGTH;i++){
        U c=1;
#ifdef HOST
        U byte=READ();
#endif
        for(int b=7;b>=0;--b){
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
#ifdef HOST
            U y=byte>>b&1;
#else
            U y=x<=mid;
#endif
            c=c*2+y;
            for(U k=0;k<DEPTH;k++){
                B *a=bank[k];
                if(a[y]<255) a[y]++;
                if(a[1-y]>5) a[1-y]=3+a[1-y]/2;
            }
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
#ifdef NORMALIZE
    // The builder checks that this reversible filter has no collisions.
    for(U i=0;i<LENGTH-4;i++) {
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
