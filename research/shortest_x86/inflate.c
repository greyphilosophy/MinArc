// Freestanding raw RFC 1951 reader for x86-64 Linux. No preset dictionary.
typedef unsigned char byte;
typedef unsigned long size;
extern const byte packet[];

static __attribute__((noreturn)) void finish(long status) {
    __asm__ volatile ("syscall" :: "a"(60L), "D"(status) : "rcx","r11","memory");
    __builtin_unreachable();
}
#define require(cond) do { if (!(cond)) finish(1); } while (0)

static void send(const byte *p, size n) {
    while (n) {
        long k;
        __asm__ volatile ("syscall" : "=a"(k) : "a"(1L),"D"(1L),"S"(p),"d"(n)
                          : "rcx","r11","memory");
        if (k == -4) continue;
        require(k>0);
        p += k;
        n -= k;
    }
}

#ifdef PRIMITIVE
#include "applicability/primitive.h"
#elif defined(DERIVED)
#include "applicability/derived.h"
#elif defined(PERIOD)
static __attribute__((used)) void repeat(void) {
    size n;
    __builtin_memcpy(&n,packet,8);
    unsigned width = packet[8]+1;
    byte buffer[4096];
    unsigned j=0;
    while (n) {
        unsigned count = n>4096?4096:n;
        for (unsigned i=0;i<count;++i) {
            buffer[i]=packet[9+j];
            if (++j==width) j=0;
        }
        send(buffer,count);
        n-=count;
    }
    finish(0);
}
__asm__(".globl start\nstart: call repeat\n");
#elif defined(LITERAL)
void start(void) {
    size n;
    __builtin_memcpy(&n,packet,8);
    send(packet+8,n);
    finish(0);
}
#else
typedef struct { const byte *p; size remaining; unsigned bits, have; } Stream;
static unsigned take(Stream *s, unsigned n) {
    while (s->have < n) {
        require(s->remaining);
        --s->remaining;
        s->bits |= (unsigned)*s->p++ << s->have;
        s->have += 8;
    }
    unsigned value = s->bits & ((1u<<n)-1);
    s->bits >>= n;
    s->have -= n;
    return value;
}

typedef struct { unsigned short count[16], symbol[288]; } Tree;
static void build(Tree *t, const byte *lengths, unsigned n, int strict) {
    unsigned next = 0, left = 1;
    for (unsigned k=1; k<=15; ++k) {
        unsigned start = next;
        for (unsigned j=0; j<n; ++j)
            if (lengths[j]==k) t->symbol[next++] = j;
        unsigned count = next-start;
        t->count[k] = count;
        left *= 2;
        require(count<=left);
        left -= count;
    }
    // Incomplete trees are allowed only for a lone one-bit symbol or
    // an unused distance alphabet. Empty trees cannot yield a symbol.
    require(!left || (!strict && next<=1 && next==t->count[1]));
}

static unsigned read_symbol(Stream *s, const Tree *t) {
    unsigned code = 0, base = 0;
    for (unsigned i=1; i<=15; ++i) {
        code = 2*code + take(s,1);
        if (code<t->count[i]) return t->symbol[base+code];
        code -= t->count[i];
        base += t->count[i];
    }
    finish(1);
}

static void tables(Stream *s, unsigned type, Tree *lit, Tree *dist) {
    byte lengths[320];
    unsigned nl=288, nd=32;
    if (type==1) {
        for (unsigned i=0; i<320; ++i)
            lengths[i] = i<144?8:i<256?9:i<280?7:i<288?8:5;
    } else {
        static const byte order[] = {16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15};
        byte cl[19] = {0};
        nl = 257+take(s,5);
        nd = 1+take(s,5);
        require(nl<=286);
        unsigned nc = 4+take(s,4);
        for (unsigned i=0; i<nc; ++i) cl[order[i]]=take(s,3);
        build(lit,cl,19,1);
        for (unsigned i=0; i<nl+nd;) {
            unsigned v=read_symbol(s,lit), repeat=1;
            if (v==16) {
                require(i);
                v=lengths[i-1];
                repeat=3+take(s,2);
            } else if (v>=17) {
                repeat=v==17?3+take(s,3):11+take(s,7);
                v=0;
            }
            require(repeat<=nl+nd-i);
            while (repeat--) lengths[i++]=v;
        }
        require(lengths[256]);
    }
    build(lit,lengths,nl,0);
    build(dist,lengths+nl,nd,0);
}

// Both alphabets start with two groups of direct values. Later groups
// double the spacing and add a bit of precision.
static unsigned expand(Stream *s, unsigned i, unsigned group) {
    if (i<2*group) return i;
    unsigned extra = i/group-1;
    return ((group+i%group)<<extra)+take(s,extra);
}

#ifdef APPLICABLE
static void restore(byte *out,const byte *src,size n,const byte *plan) {
    for (size i=0;i<n;i++) out[i]=src[i];
    for (unsigned j=2;j;--j) {
        unsigned lag=plan[j-1];
        if (lag) for (size i=lag;i<n;i++) out[i]+=out[i-lag];
    }
    send(out,n);
}
#endif

#ifdef GROUPED
static void ungroup(const byte *src, size n, const byte *plan) {
    byte out[65536];
    unsigned seen=0;
    size width=n/16;
    for (unsigned i=0;i<16;++i) {
        unsigned j=(plan[i/2] >> ((i&1)?0:4)) & 15;
        require(!(seen & (1u<<j)));
        seen |= 1u<<j;
        for (size k=0;k<width;k++) out[j*width+k]=src[i*width+k];
    }
    for (size k=16*width;k<n;k++) out[k]=src[k];
    send(out,n);
}
#endif

static __attribute__((used)) void inflate(void) {
    Stream s = {packet+8,0,0,0};
    __builtin_memcpy(&s.remaining,packet,8);
#ifdef GROUPED
    unsigned count;
    require(s.remaining>=4);
    __builtin_memcpy(&count,s.p,4);
    const byte *plans=s.p+4;
    size header=4+8ul*count;
    require(s.remaining>=header);
    s.p+=header;
    s.remaining-=header;
#elif defined(APPLICABLE)
    // Keep the DEFLATE dictionary intact. Restore a private output copy.
    unsigned count;
    require(s.remaining>=4);
    __builtin_memcpy(&count,s.p,4);
    const byte *plans=s.p+4;
    size header=4+2ul*count;
    require(s.remaining>=header);
    s.p+=header;
    s.remaining-=header;
    byte restored[32768];
#endif
    Tree lit,dist;
#ifdef GROUPED
    byte window[65536];
#else
    byte window[32768];
#endif
    size pos=0;
    unsigned last;
    do {
        last=take(&s,1);
        unsigned type=take(&s,2), stored=0;
        require(type!=3);
        if (!type) {
            take(&s,s.have);
            stored=take(&s,16);
            require((stored ^ take(&s,16))==65535);
        } else tables(&s,type,&lit,&dist);
        while (type || stored) {
            unsigned value, length=1, distance=0;
            if (type) {
                value=read_symbol(&s,&lit);
                if (value==256) break;
                if (value>256) {
                    require(value<=285);
                    length=value==285?258:3+expand(&s,value-257,4);
                    unsigned d=read_symbol(&s,&dist);
                    require(d<30);
                    distance=1+expand(&s,d,2);
                    require(distance<=pos);
                }
            } else {
                value=take(&s,8);
                --stored;
            }
            while (length--) {
                if (distance) value=window[(pos-distance)&(sizeof window-1)];
                window[pos++ & (sizeof window-1)]=value;
#ifdef GROUPED
                if (!(pos&65535)) {
                    require(count);
                    ungroup(window,65536,plans);
                    plans+=8;
                    --count;
                }
#elif defined(APPLICABLE)
                if (!(pos&32767)) {
                    require(count);
                    restore(restored,window,32768,plans);
                    plans+=2;
                    --count;
                }
#else
                if (!(pos&32767)) send(window,32768);
#endif
            }
        }
    } while (!last);
    require(!s.remaining);
#ifdef GROUPED
    require(count==!!(pos&65535));
    if (count) ungroup(window,pos&65535,plans);
#elif defined(APPLICABLE)
    require(count==!!(pos&32767));
    if (count) restore(restored,window,pos&32767,plans);
#else
    send(window,pos&32767);
#endif
    finish(0);
}
__asm__(".globl start\nstart: call inflate\n");
#endif
