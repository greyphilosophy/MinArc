// Standalone Calgary alternatives. MODE 0..5 add features in order.
// FIX 1 sends two RS syndromes, FIX 2 directly sends location and value.
typedef unsigned char B;
typedef unsigned U;
static B data[N];
static U lo, hi, code;
static unsigned short freq[1<<21][2];
#ifdef HOST
#include <stdio.h>
#define emit(x) putchar((B)(x))
static U blocks, corrected;
#else
asm(".section .rodata\npacket: .incbin \"packet\"\npacket_end:\n.previous");
extern const B packet[],packet_end[];
static const B *pos;
#define emit(x) (code=code*256+*pos++)
#endif

// ctx zero uses the exact uniform split. Otherwise adapt only after decoding.
static U bit(U y,U ctx){
    unsigned short *f=freq[ctx];
    U p=ctx ? ((f[1]+1u)<<16)/(f[0]+f[1]+2u) : 32768;
    U mid=lo+(((unsigned long)(hi-lo)*p)>>16);
#ifndef HOST
    y=code<=mid;
#endif
    if(y) hi=mid; else lo=mid+1;
    while((lo^hi)<(1u<<24)){
        emit(lo>>24);
        lo<<=8; hi=hi*256+255;
    }
    if(ctx && ++f[y]==4096){
        f[0]>>=1;
        f[1]>>=1;
    }
    return y;
}

static U field(U x,U n,U ctx){
    U c=1;
    while(n--) c=2*c+bit((x>>n)&1,ctx ? ctx+c : 0);
    return c^(1u<<(31-__builtin_clz(c)));
}

static U count(U x){
    U c=0;
    while(x){ c++; x&=x-1; }
    return c;
}

// GF(256), polynomial 0x11d. Distinct locators 1..16.
static U mul(U a,U b){
    U z=0;
    while(b){
        if(b&1) z^=a;
        b>>=1;
        a=(a<<1)^((a>>7)*285);
    }
    return z;
}

static U repair(U i){
    U errors=0,j=0,e=0;
#ifdef HOST
    for(U k=0;k<16;k++){
        U d=data[i+k]^data[i-16+k];
        if(d){ errors++; j=k; e=d; }
    }
#endif
    U ctx=0;
    if(FIX>=3){
        for(U k=1;k<16;k++)ctx+=data[i-16+k]!=data[i-16+k-1];
        if(i>=32){
            U changes=0;
            for(U k=0;k<16;k++)changes+=data[i-16+k]!=data[i-32+k];
            ctx+=16*changes;
        }
    }
    if(!bit(errors<=1,2090000+ctx))return 0;
#ifdef HOST
    blocks++;
    corrected+=errors;
#endif
    if(FIX>=3 && !bit(e!=0,2090300+ctx)){
        for(U k=0;k<16;k++)data[i+k]=data[i-16+k];
        return 1;
    }
    U s=field(e,8,0);
    if(FIX==1 || FIX==3){
        U t=field(mul(j+1,e),8,0);
        for(j=0;j<16 && mul(j+1,s)!=t;j++);
        if(j==16)__builtin_trap();
    }else j=field(j,4,0);
    for(U k=0;k<16;k++)data[i+k]=data[i+k-16]^(k==j?s:0);
    return 1;
}

static void transform(void){
    for(U i=0;i<N;){
        if(FIX && i>=16 && i%16==0 && i+16<=N && repair(i)){
            i+=16;
            continue;
        }
        U x=data[i],a=i?data[i-1]:0,b=i>1?data[i-2]:0;
        U recent=count(a), total=recent+count(b), prior=total-recent;
        U delta=recent+8-prior;
        U state=MODE==0?0:MODE==1?delta:recent*9+prior;
        U base=256*(MODE==5 ? a*32+(delta%32) : a+256*state);
        // Fold to keep counters bounded.
        base&=0x1fff00;
        U c=1;
        if(MODE<3){
            data[i]=field(x,8,256+base%0x1d0000);
        }else{
            U left=field(count(x),4,1750000+16*(a+256*state));
            if(left>8)__builtin_trap();
            if(MODE>=4){
                // Colexicographic rank within the fixed weight class.
                U rank=0,size=0;
                for(U v=0;v<256;v++)if(count(v)==left){
                    rank+=v<x;
                    size++;
                }
                U low=0,high=size;
                while(high-low>1){
                    U m=(high+low)/2;
                    if(bit(rank>=m,MODE==5 ? 256+((base+left*71+m)%1700000) : 0))low=m; else high=m;
                }
                for(U v=0;v<256;v++)if(count(v)==left && low--==0){
                    data[i]=v;
                    break;
                }
            }else{
                for(U r=8;r;r--){
                    U y=left==r || (left && bit((x>>(r-1))&1,256+((base+c)%1700000)));
                    left-=y;
                    c=2*c+y;
                }
                data[i]=c;
            }
        }
        i++;
    }
}

#ifdef HOST
int main(void){
    hi=~0U;
    if(fread(data,1,N,stdin)!=N || getchar()!=EOF)return 1;
    transform();
    for(int j=3;j>=0;j--)emit(lo>>(8*j));
    fprintf(stderr,"%u %u\n",blocks,corrected);
    return ferror(stdout);
}
#else
static long sys(long op,long fd,const B *p,long n){
    long r;
    asm volatile("syscall":"=a"(r):"a"(op),"D"(fd),"S"(p),"d"(n):"rcx","r11","memory");
    return r;
}
__attribute__((noreturn,force_align_arg_pointer)) void start(void){
    hi=~0U;
    pos=packet;
    for(int j=0;j<4;j++) emit(0);
    transform();
    if(pos!=packet_end)__builtin_trap();
    for(long i=0;i<N;){
        long z=sys(1,1,data+i,N-i);
        if(z==-4)continue;
        if(z<=0)__builtin_trap();
        i+=z;
    }
    sys(60,0,0,0);
    __builtin_unreachable();
}
#endif
