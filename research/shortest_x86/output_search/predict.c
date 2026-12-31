// One causal transducer, compiled as either a host encoder or a Linux reader.
#include <stdint.h>
#ifdef ENCODE
#include <stdio.h>
#include <stdlib.h>
#define WRITE(x) putchar((x)&255)
#else
extern const unsigned char packet[];
static const unsigned char *cursor;
#endif

typedef uint32_t U;
#ifdef BENFORD
#include "benford.h"
#elif defined(DEPTH)
#include "levin.h"
#elif defined(CYCLE)
#include "cycle.h"
#endif
typedef unsigned char B;
static B data[SIZE];
#ifdef RESIDUAL
#include "residual.h"
#endif
static U lo, hi;
#ifndef ENCODE
static U code;
#endif

// P(1) in [1,4095]. Narrow crossing intervals keep at least one code per branch.
static unsigned bit(unsigned p, unsigned y) {
    U mid = lo + ((hi-lo)>>12)*(4096-p);
#ifndef ENCODE
    y = code > mid;
#endif
    if (y) lo = mid+1;
    else hi = mid;
    while ((lo^hi)<(1u<<24)) {
#ifdef ENCODE
        WRITE(lo>>24);
#else
        code = code*256 + *cursor++;
#endif
        lo <<= 8;
        hi = hi*256+255;
    }
    return y;
}

typedef struct { B n[2]; } Counts;
static Counts table[1<<BITS];
static U last[1<<20];
#if defined(HISTORY) && AUGMENT
#define DIM 27
#else
#define DIM 24
#endif
static int weights[512][DIM];
static int logit[256], prob[1025];

static int clip(int x, int lim) {
    return x < -lim ? -lim : x > lim ? lim : x;
}

static U hash(U x) {
    x ^= x>>16;
    x *= 0x7feb352d;
    return x ^ (x>>15);
}

// Build approximate log odds and sigmoid using integers on both sides.
static void init(void) {
    uint64_t odds = 1<<20;
    for (int i=0; i<=512; ++i) {
        int q = (int)((4096ull<<20)/((1<<20)+odds));
        if (q<1) q=1;
        prob[512-i]=q;
        prob[512+i]=4096-q;
        odds += odds>>5;
    }
    for (U i=0; i<256; ++i) {
        U n = 2*i+1;
        int k = 31-__builtin_clz(n);
        logit[i] = 22*k + (int)((n<<5)>>k)-32;
    }
}

static void adapt(Counts *s, int y) {
#ifdef CAP
    if (s->n[y]<CAP) ++s->n[y];
    if (s->n[1-y]>LIMIT) s->n[1-y]=FLOOR+(s->n[1-y]>>DECAY);
#else
    if (s->n[y]<255) ++s->n[y];
    if (s->n[1-y]>5) s->n[1-y] = 4+(s->n[1-y]>>2);
#endif
}

// Reuse online functions globally and by decoded context. Inputs and
// weights are bounded, so even 27 terms fit in a signed 32-bit dot product.
static int score(int *w, int *x, int n) {
    int z=0;
    for (int j=0; j<n; ++j) z += w[j]*x[j];
    return z;
}

#if POLICY == 7 || POLICY == 8
#include "competition.h"
#elif defined(POLICY)
#include "adaptive.h"
#else
static void learn(int *w, int *x, int n, int error) {
    for (int j=0; j<n; ++j) {
        int step = (x[j]*error)/(1<<RATE);
        w[j] = clip(w[j]+step,32767);
    }
}

#endif

#ifdef BOUNDARY
#ifdef COMPACT_GRAMMAR
#if WIDTH != 2 || BOUNDARY != 1 || FEATURES != 3 || \
    (defined(HISTORY) && (!AUGMENT || HISTORY != 16 || RELATION != 1)) || \
    (!defined(HISTORY) && AUGMENT)
#error Unsupported compact grammar
#endif
extern void compact_grammar(U *, U, U, U);
#else
#if !defined(HISTORY) || AUGMENT
#include "sequence.h"
#endif
#ifdef HISTORY
#include "learned.h"
#endif
#endif
#define SLOTS (DIM-1)
#else
#define SLOTS 20
#endif
#ifdef FORUM
#include "forum.h"
#endif
static void transform(void) {
    U word=0, previous=0, cls=0, match=0, distance=0;
    init();
    hi = UINT32_MAX;
    for (U i=0; i<SIZE; ++i) {
        U h[SLOTS], hist=0, key=0;
        int n=0;
        h[n++]=0;
        for (U j=1; j<=16; ++j) {
            hist = hist*257+(i>=j ? 1u+data[i-j] : 0);
            if (j==4) key=hash(hist)&((1<<20)-1);
            if (ORDER & (1u<<j)) h[n++]=hist;
        }
        U a=i ? data[i-1] : 0, b=i>=2 ? data[i-2] : 0;
        if (EXTRA) {
            h[n++]=word;
            h[n++]=word+previous*31;
            h[n++]=cls;
            h[n++]=b;
            h[n++]=a*257+(i>=3 ? data[i-3] : 0);
            h[n++]=a*257+(i>=4 ? data[i-4] : 0);
        }
#ifdef LAG
        U lag=i>=LAG ? data[i-LAG] : 0;
        U pair=(a<<8)|lag;
        U shared=hash(pair);
        h[n++]=shared;
        h[n++]=shared^(word*257);
#endif
#ifdef OBJECT
        U active=(i-START)<SPAN;
        if (active) {
            // Positions are relative to the detected segment, never absolute.
            U pos=i-START, phase=pos&(WIDTH-1);
            U at=i-phase;
            U op=pos>=WIDTH ? data[at-WIDTH] : 0;
            U arg=pos>=WIDTH ? data[at-WIDTH+1] : 0;
            U prev=pos>=2*WIDTH ? data[at-2*WIDTH] : 0;
            U field=(op<<8)|arg;
            U lane=pos>=WIDTH ? data[i-WIDTH] : 0;
            U older=pos>=2*WIDTH ? data[i-2*WIDTH] : 0;
            U tag=phase<<24;
            h[9]=tag|lane;
            h[10]=tag|(older<<8)|lane;
            h[16]=tag|(a<<8)|op;
            h[n++]=tag|field;
#if OBJECT & 1
            h[n++]=tag|(field&0xf1f8)|(prev<<16);
#else
            h[n++]=tag|(prev<<8)|op;
#endif
#if OBJECT & 2
            h[n++]=tag|((field+pos-phase)&65535);
#else
            h[n++]=tag|(a<<16)|(b<<8)|lane;
#endif
#ifdef BOUNDARY
#ifdef COMPACT_GRAMMAR
            compact_grammar(h+n,pos,field,a);
            n+=(DIM == 27 ? 6 : 3);
#else
#if !defined(HISTORY) || AUGMENT
            n=sequence(h,n,pos,field,phase,a);
#endif
#ifdef HISTORY
            n=grammar(h,n,pos,field,phase,a);
#endif
#endif
#endif
        }
#endif
#ifdef RESIDUAL
        enrich(h,i,a);
#endif
        if (!match && last[key]) {
            distance=i+1-last[key];
            match=4;
        }
        last[key]=i+1;
        U candidate=match ? data[i-distance] : 0;
        U prefix=1;
#ifdef FORUM
        prepare(i);
#endif
        for (int k=7; k>=0; --k) {
            int x[DIM], p=2048;
            Counts *s[SLOTS];
            for (int j=0;j<n;++j) {
                U idx=hash(h[j]*977+prefix+0x9e3779b9u*j)>>(32-BITS);
                s[j]=&table[idx];
                int c0=s[j]->n[0], c1=s[j]->n[1];
                x[j]=logit[c1]-logit[c0];
                if (!MIX && (c0+c1)) p=(2*c1+1)*2048/(c0+c1+1);
            }
            int m=n;
            if (EXTRA) x[m++]=match ? (((candidate>>k)&1) ? 1 : -1)*
                (64+logit[match>255 ? 255 : match]) : 0;
#if POLICY == 7 || POLICY == 8
            p=choose(prefix,256+a,x,m);
#else
#ifdef OBJECT
            // The original match coefficient stays at index 17.
            if (active) {
#ifdef BOUNDARY
                int tmp=x[17]; x[17]=x[n]; x[n]=tmp;
#else
                int tmp=x[17]; x[17]=x[20]; x[20]=tmp;
#endif
            }
#endif
            int *local=weights[prefix], *context=weights[256+a];
#ifdef ROUTE
            static int bank[256][DIM];
            int *extra=bank[(shared^(ROUTE ? prefix : cls))&255];
#endif
            if (MIX) {
                int z=score(weights[0],x,m);
                if (MIX>=2) z+=score(local,x,m);
                if (MIX>=3) z+=score(context,x,m);
#ifdef ROUTE
                z+=score(extra,x,m);
#endif
                p=prob[512+clip(z/4096,512)];
#ifdef FORUM
                p=refine(z, prefix, k, local, context, x, m);
#endif
            }
#endif
#if defined(OVERLAP) && OVERLAP >= 4
            // Two overlapping routes: learned base and a calibration cell.
            // Condition on base confidence and agreement with causal copies.
            static struct Cell { U count[2], prior; } cells[OVERLAP==7 ? 9216 : 1152];
            U route=(match ? 1+((candidate>>k)&1) : 0);
            if (i && ((256+a)>>(k+1))==prefix)
                route+=3*(1+((a>>k)&1));
            U bin=(U)p>>5;
            U index=bin+128*route;
            if (OVERLAP==7) index+=128*9*k;
            struct Cell *cell=&cells[index];
            U *counts=cell->count, total=counts[0]+counts[1];
            U member=bin*32+16;
            if (OVERLAP!=4)
                member=(counts[1]*4096+16*member+total/2)/(total+16);
            if (!member) member=1;
            if (member>=4096) member=4095;
            U w=OVERLAP==5 ? 1024 : cell->prior+1;
            U base=p;
            p=((4096-w)*base+w*member+2048)>>12;
#elif defined(OVERLAP)
            // Full binary support plus two possible singleton continuations.
            // Redistribute missing slots to the base. Round once, ties to one.
            int mass=16*p;
            if ((OVERLAP&1) && match)
                mass+=4096*(int)((candidate>>k)&1)-p;
            if ((OVERLAP&2) && i && (256+a)>>(k+1)==prefix)
                mass+=4096*(int)((a>>k)&1)-p;
            p=(mass+8)/16;
#endif
#ifdef BENFORD
            U original=p;
            p=bf_predict(p,prefix,k,a);
#elif defined(DEPTH)
            U original=p;
            p=aggregate(original,0,0);
#elif defined(CYCLE)
            U original=p;
            p=cycle_step(original,0,0);
#endif
#ifdef TRACE
            static FILE *trace;
            if (!trace) trace=fopen("trace","wb");
            if (!trace || putc(p&255,trace)==EOF || putc(p>>8,trace)==EOF) exit(2);
#endif
#ifdef EDGE_XOR
            // Four-byte ring: one literal anchor and three XOR edges.
            // The final edge is determined by closure. Mirror the forecast
            // so the base predictor still sees the original byte stream.
            U edge = (i&3) ? ((data[i-1]>>k)&1) : 0;
            unsigned y=bit(edge ? 4096-p : p, ((data[i]>>k)&1)^edge)^edge;
#else
            unsigned y=bit(p,(data[i]>>k)&1);
#endif
#ifdef BENFORD
            bf_update(prefix,k,a,y,p);
            p=original;
#elif defined(DEPTH)
            aggregate(original,y,1);
            p=original;
#elif defined(CYCLE)
            cycle_step(original,y,1);
            p=original;
#endif
#if defined(OVERLAP) && OVERLAP >= 4
            // Bayesian update after observing y. Reserve one unit per route.
            U hit=w*(y ? member : 4096-member);
            U other=(4096-w)*(y ? base : 4096-base);
            cell->prior=(4094ull*hit+(hit+other)/2)/(hit+other);
            ++counts[y];
            if (total>=1023) { counts[0]>>=1; counts[1]>>=1; }
            p=base; // Train the base expert on its own errors.
#endif
            if (MIX) {
#if POLICY == 7 || POLICY == 8
                compete(prefix,256+a,x,m,(int)y);
#else
                int err=(int)y*4096-p;
#ifdef POLICY
                adaptive_learn(0,x,m,err);
                adaptive_learn(prefix,x,m,err);
                adaptive_learn(256+a,x,m,err);
#else
#ifdef FORUM
                feedback(prefix, err);
#endif
#ifdef ROUTE
                learn(extra,x,m,err);
#endif
                learn(weights[0],x,m,err);
                if (MIX>=2) learn(local,x,m,err);
                if (MIX>=3) learn(context,x,m,err);
#endif
#endif
            }
            for (int j=0; j<n; ++j) adapt(s[j],y);
            if (y!=((candidate>>k)&1)) match=0;
            prefix=prefix*2+y;
        }
        if (match) ++match;
        B c=data[i]=(B)prefix;
        U lower=c|32;
        if (lower>='a' && lower<='z') word=word*31+lower;
        else if (word) { previous=word; word=0; }
        cls=cls*16+(c>>4);
    }
}

#ifdef ENCODE
#ifdef SCREEN
int main(int argc, char **argv) {
    if (argc!=4) return 2;
    for (int i=0; i<3; ++i) {
        selected[i]=atoi(argv[i+1]);
        if (selected[i]<1 || selected[i]>16) return 2;
    }
#else
int main(void) {
#endif
    if (fread(data,1,SIZE,stdin)!=SIZE) return 1;
    transform();
    for (int k=24; k>=0; k-=8) WRITE(lo>>k);
    return fflush(stdout)!=0;
}
#else
extern void emit(const B *);
void decode(void) {
    cursor=packet;
    for (int i=0;i<4;++i) code=code*256+*cursor++;
    transform();
#ifdef RESIDUAL
    restore();
#endif
    emit(data);
}
#endif
