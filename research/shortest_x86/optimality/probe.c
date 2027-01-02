// Binary range model. All contexts and updates use recovered prefixes only.
typedef unsigned U;
typedef unsigned char B;
static unsigned short counts[1<<22][2];
#ifdef ENCODE
#include <stdio.h>
int main(void) {
#else
asm(".section .rodata\npacket:\n.incbin \"stream\"\n.text");
extern const B packet[];
static B result[SIZE];
void _start(void) {
    const B *src = packet;
    U code = 0;
    for (int j=0;j<4;j++) code = code*256+*src++;
#endif
    U lo=0, hi=~0u, history=0, prev=0, miss=0;
    for (U i=0;i<SIZE;i++) {
#ifdef ENCODE
        U x=getchar();
        if (x==EOF) return 1;
        if (DELTA) x=(x-prev)&255;
#endif
        U node=1;
        for (int j=7;j>=0;j--) {
            U ctx=history & (ORDER==2 ? 16383 : 255);
            if (ERROR) ctx=ctx*2+miss;
            unsigned short *c=counts[256*ctx+node];
            U sum=c[0]+c[1]+2*PRIOR;
            U mid=lo+(unsigned long long)(hi-lo)*(c[0]+PRIOR)/sum;
#ifdef ENCODE
            U bit=(x>>j)&1;
#else
            U bit=code>mid;
#endif
            if (bit) lo=mid+1; else hi=mid;
            while ((lo^hi)<(1u<<24)) {
#ifdef ENCODE
                putchar(lo>>24);
#else
                code=code*256+*src++;
#endif
                lo<<=8;
                hi=hi*256+255;
            }
            miss=bit!=(c[1]>c[0]);
            node=node*2+bit;
            if (++c[bit]>=LIMIT) { c[0]>>=1; c[1]>>=1; }
        }
        history=history*256+(node&255);
        prev=((DELTA?prev:0)+node)&255;
#ifndef ENCODE
        result[i]=prev;
#endif
    }
#ifdef ENCODE
    for (int j=3;j>=0;j--) putchar(lo>>(8*j));
    return 0;
#else
    long n;
    asm volatile("syscall":"=a"(n):"a"(1L),"D"(1L),"S"(result),"d"((long)SIZE):"rcx","r11","memory");
    asm volatile("syscall"::"a"(60L),"D"((long)(n!=SIZE)):"memory");
    __builtin_unreachable();
#endif
}
