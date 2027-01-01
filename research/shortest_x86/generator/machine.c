// Host and freestanding readers use the same arithmetic and recursive grammar.
// The private host input is the canonical dense output followed by history IDs.
#include <stdint.h>
typedef uint32_t U;
typedef uint16_t H;
typedef unsigned char B;
typedef struct {
    U states, rows, start;
    U count[ROWS][256];
    H machine[STATES][257]; // distribution ID followed by 256 successors
} Model;
static Model model;
static H history[65536];
static U low, high;
#ifndef HOST
static U value;
#endif
#if DEPTH
static U rule;
static H freq[65536+(1<<DEPTH)*16384][2];
#else
static H freq[65536][2];
#endif
#ifdef HOST
#include <stdio.h>
#include <stdlib.h>
#define SEND(x) putchar((B)(x))
#else
extern const B packet[];
static const B *cursor;
extern void emit(Model*) __attribute__((noreturn));
#define SEND(x) (void)0
#endif

static U bit(U context, U raw) {
#if DEPTH
    H *f=freq[context];
#else
    H *f=freq[context & 65535];
#endif
    U sum=f[0]+f[1];
    U p=1+65534ull*(2*f[1]+1)/(2*sum+2);
    U mid=low+(((uint64_t)(high-low)*p)>>16);
#ifdef HOST
    U b=raw&1;
#else
    (void)raw;
    U b=value<=mid;
#endif
    if(b) high=mid; else low=mid+1;
    while((low^high)<(1u<<24)) {
        SEND(low>>24);
        low<<=8; high=(high<<8)|255;
#ifndef HOST
        value=(value<<8)|*cursor++;
#endif
    }
    f[b]++;
    if(sum>=LIMIT) { f[0]>>=1; f[1]>>=1; }
    return b;
}

// Positive integer. Separate contexts for unary length and mantissa.
static U number(U ctx,U x) {
    U k=0,v=1;
    while(bit(ctx+k,x>=(2u<<k))) ++k;
    while(k) { --k; v=2*v+bit(ctx+32+k,x>>k); }
    return v;
}

static inline U context(U col,U prev) {
#if FEATURES >= 7
    // The actual context is supplied by magnitude() for occupied cells.
    (void)col; (void)prev;
    return 0;
#elif FEATURES == 4
    return 64*rule;
#elif FEATURES == 5
    return 64*(rule*8+(prev>7?7:prev));
#elif FEATURES == 6
    return 65536+64*(rule*256+col);
#elif FEATURES == 0
    return 0;
#elif FEATURES == 1
    return 64*col;
#elif FEATURES == 2
    return 64*(prev>15?16:prev);
#else
    return 64*(col+256*(prev>1?2:prev));
#endif
}

#if FEATURES >= 7
// Learn the typical positive bit length for a byte across nonadjacent rows.
// Derive the next law solely from previously reconstructed counts.
static U magnitude(U col,U prev,U raw) {
    static U sums[1<<DEPTH][256], visits[1<<DEPTH][256];
    U *s=&sums[rule][col], *v=&visits[rule][col];
    U mean=*v ? *s / *v : 0;
#if FEATURES == 8
    mean=mean*8+(prev>7?7:prev);
#else
    (void)prev;
#endif
    U n=number(64*mean,raw);
    *s+=32-__builtin_clz(n);
    ++*v;
    return n;
}
#define CELL(j,prev,ctx,x) magnitude(j,prev,x)
#else
#define CELL(j,prev,ctx,x) number(ctx,x)
#endif

#if SUPPORT == 2
static void span(U *row,U a,U width,U depth) {
    U any=0;
#ifdef HOST
    for(U j=a;j<a+width;++j) any|=row[j];
#endif
#if DEPTH
    if(!bit(32000+512*rule+256/width+a/width,any!=0)) return;
#else
    if(!bit(50000+depth*256+a,any!=0)) return;
#endif
    if(width==1) { row[a]=CELL(a,(a?row[a-1]:0),context(a,a?row[a-1]:0),row[a]); return; }
    span(row,a,width/2,depth+1);
    span(row,a+width/2,width/2,depth+1);
}
#endif

static void generate_row(U *row) {
#if SUPPORT == 0
    U prev=0;
    for(U j=0;j<256;++j) {
#if !DEPTH
        U ctx=context(j,prev);
#endif
#if DEPTH
        if(bit(32000+256*rule+j,row[j]!=0))
#else
        if(bit(50000+ctx/64,row[j]!=0))
#endif
            row[j]=CELL(j,prev,context(j,prev),row[j]);
        prev=row[j];
    }
#elif SUPPORT == 1
    U j=0,prev=0;
    while(j<256) {
        U end=j;
#ifdef HOST
        while(end<256 && !row[end]) ++end;
#endif
        j+=number(50000+64*(j>>3),end-j+1)-1;
        if(j<256) {
            prev=number(context(j,prev),row[j]);
            row[j++]=prev;
        }
    }
#else
    span(row,0,256,0);
#endif
}

#if FORM != 0
#if FORM == 1
static U fresh;
#endif
static void tree(U first,U stride,U depth) {
    U leaf=history[first], split=0;
#ifdef HOST
    for(U j=first+stride;j<65536;j+=stride) {
        if(history[j]!=leaf) { split=1; break; }
    }
#endif
    if(stride<65536 && bit(55000+depth,split)) {
        tree(first,2*stride,depth+1);
        tree(first+stride,2*stride,depth+1);
        return;
    }
#if FORM == 1
    if(bit(55100+depth,leaf==fresh)) leaf=fresh++;
    else
#endif
    leaf=number(55200,leaf+1)-1;
    for(U j=first;j<65536;j+=stride) history[j]=leaf;
}
#endif

#ifndef HOST
static void quotient(void) {
#if FORM != 2
    // Histories (a,b) and (c,d) are indistinguishable exactly when their
    // forecasts agree now and the rows beginning at b and d agree.
    static H group[256],seen[ROWS][256];
    U next=0;
    for(U b=0;b<256;++b) {
        U i=0;
        for(;;++i) {
            U j=0;
            while(j<256 && history[b*256+j]==history[i*256+j]) ++j;
            if(j==256) break;
        }
        group[b]=i;
    }
    for(U h=0;h<65536;++h) {
        U row=history[h];
        H *slot=&seen[row][group[h&255]];
        if(!*slot) { *slot=++next; model.machine[next-1][0]=row; }
        history[h]=*slot-1;
    }
#endif
    for(U h=0;h<65536;++h) {
        H *out=&model.machine[history[h]][1];
        for(U x=0;x<256;++x) out[x]=history[(H)(256*h+x)];
    }
}
#endif

#ifdef LENGTH
#include "residual.h"
#endif
#ifdef HOST
int main(void) {
#ifdef LENGTH
    return encode();
#endif
    if(fread(&model,1,sizeof model,stdin)!=sizeof model ||
       fread(history,1,sizeof history,stdin)!=sizeof history) return 2;
#else
void decode(void) {
    cursor=packet;
    for(U i=0;i<4;i++) value=(value<<8)|*cursor++;
    model.states=STATES; model.rows=ROWS;
#endif
    high=~0u;
    for(U r=0;r<ROWS;++r) {
#if DEPTH
        U label=0;
#ifdef HOST
        int c=getchar();
        if(c<0 || c>=(1<<DEPTH)) return 3;
        label=c;
#endif
        rule=1;
        for(U k=DEPTH;k;k--) rule=2*rule+bit(56000+rule,label>>(k-1));
        rule-=1<<DEPTH;
#endif
        generate_row(model.count[r]);
    }
#if FORM == 0
    for(U h=0;h<65536;++h) history[h]=number(55200,history[h]+1)-1;
#else
    tree(0,1,0);
#endif
#if FORM == 2
    for(U q=0;q<STATES;q++)
        model.machine[q][0]=number(55400,model.machine[q][0]+1)-1;
#endif
#ifdef HOST
    for(int k=24;k>=0;k-=8) SEND(low>>k);
    return ferror(stdout);
#else
    quotient();
#ifdef LENGTH
    restore();
#else
    emit(&model);
#endif
#endif
}
