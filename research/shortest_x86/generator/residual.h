// Reverse rANS for a fixed predicted stream. Keep the first two bytes literal
// because training begins at offset two. Scale cumulative endpoints to 2^24.
typedef uint64_t Wide;
#define LOWER (1ull<<32)
#define SCALE (1u<<24)
static U cdf[ROWS][257];
static void prepare(void) {
    for(U r=0;r<ROWS;r++) {
        Wide sum=0;
        for(U j=0;j<256;j++) sum+=model.count[r][j];
        Wide prefix=0;
        for(U j=0;j<256;j++) {
            prefix+=model.count[r][j];
            cdf[r][j+1]=(prefix<<24)/sum;
        }
    }
}
#ifdef HOST
static B source[LENGTH], stream[3*LENGTH+10];
static H route[LENGTH];
static int encode(void) {
    if(fread(&model,1,sizeof model,stdin)!=sizeof model ||
       fread(source,1,LENGTH,stdin)!=LENGTH) return 2;
    prepare();
    U q=0;
    for(U i=0;i<LENGTH;i++) {
        route[i]=model.machine[q][0];
        q=model.machine[q][1+source[i]];
    }
    B *end=stream+sizeof stream, *p=end;
    Wide state=LOWER;
    for(U i=LENGTH;i-->2;) {
        U *c=cdf[route[i]], x=source[i], a=c[x], f=c[x+1]-a;
        if(!f) return 3;
        while(state>=65536ull*f) { *--p=(B)state; state>>=8; }
        state=(state/f)*SCALE+state%f+a;
    }
    for(U i=0;i<5;i++) { *--p=(B)state; state>>=8; }
    *--p=source[1]; *--p=source[0];
    return fwrite(p,1,end-p,stdout)!=(size_t)(end-p);
}
#else
static B output[LENGTH];
static void restore(void) {
    prepare();
    Wide state=0;
    output[0]=*cursor++;
    output[1]=*cursor++;
    for(U i=0;i<5;i++) state=state*256+*cursor++;
    U q=0;
    for(U i=0;i<LENGTH;i++) {
        if(i>=2) {
            U *c=cdf[model.machine[q][0]], slot=state%SCALE;
            U x=0;
            while(c[x+1]<=slot) x++;
            output[i]=x;
            state=(state>>24)*(c[x+1]-c[x])+slot-c[x];
            while(state<LOWER) state=state*256+*cursor++;
        }
        q=model.machine[q][1+output[i]];
    }
    emit((Model*)output);
}
#endif
