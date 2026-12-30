// Binary context tree with Laplace smoothing. Renormalize matching high bytes.
// ENCODE and DECODE use the same state transition, including counter aging.
typedef unsigned char byte;
typedef unsigned int word;
static byte counts[1<<22][2];

static void model(byte *data, word n, const byte *packet, word mask, int delta) {
    word lo=0, hi=~0u, code=0, context=0, last=0;
#ifndef ENCODE
    for (int i=0;i<4;i++) code=(code<<8)|*packet++;
#endif
    for (word i=0;i<n;i++) {
        word base=((context*2654435761u)>>18)<<8, node=1;
#ifdef ENCODE
        word symbol=data[i]-(delta?last:0);
#endif
        for (int k=7;k>=0;k--) {
            byte *p=counts[base+node];
            word mid=lo+(unsigned long)(hi-lo)*(p[0]+1)/(p[0]+p[1]+2);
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
                code=(code<<8)|*packet++;
#endif
                lo<<=8;
                hi=(hi<<8)|255;
            }
            if (++p[bit]==255) { p[0]/=2; p[1]/=2; }
            node=node*2+bit;
        }
        context=((context<<8)|(node&255))&mask;
        last=(node+(delta?last:0))&255;
#ifndef ENCODE
        data[i]=last;
#endif
    }
#ifdef ENCODE
    for (int i=0;i<4;i++,lo<<=8) putchar(lo>>24);
#endif
}
