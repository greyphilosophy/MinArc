// Binary context tree with Laplace smoothing. Renormalize matching high bytes.
// ENCODE and DECODE use the same state transition, including counter aging.
typedef unsigned char byte;
typedef unsigned int word;
static byte counts[1<<22][2];

#ifdef MINARC_HURWITZ
#include "tables.h"
#include "rank.h"
#endif

#ifdef MINARC_BOUNDED
#define NEXT_BYTE() take(packet)
#else
#define NEXT_BYTE() (*packet++)
#endif

static void model(byte *data, word n, const byte *packet, word mask, int delta) {
    word lo=0, hi=~0u, code=0, context=0, last=0;
#ifndef ENCODE
    for (int i=0;i<4;i++) code=(code<<8)|NEXT_BYTE();
#endif
#ifdef MINARC_HURWITZ
#ifdef ENCODE
    if (MINARC_HURWITZ&8) train(data,n);
#endif
    const word header=(MINARC_HURWITZ&8)?256:0;
    for (word t=0;t<n+header;t++) {
        word i=t-header;
        if (t>=header) prepare(data,i,last);
#else
    for (word i=0;i<n;i++) {
#endif
        word base=((context*2654435761u)>>18)<<8, node=1;
#ifdef ENCODE
        word symbol=
#ifdef MINARC_HURWITZ
            t<header?coefficient[t]:
#endif
            data[i]-(delta?last:0);
#endif
        int top=7;
#ifdef MINARC_HURWITZ
        if (t<header) top=2;
#endif
        for (int k=top;k>=0;k--) {
            byte *p=counts[base+node];
#ifdef MINARC_HURWITZ
            word a=p[0]+1,b=p[1]+1;
            if (t<header) split_weight(t,node,&a,&b);
            else {
                a+=votes[2*node];
                b+=votes[2*node+1];
                if ((MINARC_HURWITZ&8) && k==7) {
                    word w=coefficient[last];
                    if (w&1) a+=(w+1)/2; else b+=w/2;
                }
            }
            word mid=lo+(unsigned long)(hi-lo)*a/(a+b);
#else
            word mid=lo+(unsigned long)(hi-lo)*(p[0]+1)/(p[0]+p[1]+2);
#endif
#ifdef ENCODE
            word bit=(symbol>>k)&1;
#else
            word bit=code>mid;
#endif
            if (bit) lo=mid+1; else hi=mid;
            while ((lo^hi)<(1u<<24)) {
#ifdef ENCODE
                putchar(lo>>24);
#else
                code=(code<<8)|NEXT_BYTE();
#endif
                lo<<=8;
                hi=(hi<<8)|255;
            }
#ifdef MINARC_HURWITZ
            if (t>=header)
#endif
            if (++p[bit]==255) { p[0]/=2; p[1]/=2; }
            node=node*2+bit;
        }
#ifdef MINARC_HURWITZ
        if (t<header) {
            coefficient[t]=node-8;
            observe(&fit[3][t>>4],node-8);
            continue;
        }
        learn(data,i,last,node&255);
#endif
        context=((context<<8)|(node&255))&mask;
        last=(node+(delta?last:0))&255;
#ifndef ENCODE
        data[i]=last;
#endif
    }
#ifdef ENCODE
    for (int i=0;i<4;i++,lo<<=8) putchar(lo>>24);
#elif defined(MINARC_BOUNDED)
    if (packet!=end || code!=lo) std::exit(2);
#endif
}
#undef NEXT_BYTE
