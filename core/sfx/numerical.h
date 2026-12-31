// Two-tap Q28 reconstruction for the standalone x86-64 reader.
// The inflated stream begins with two little-endian signed coefficients per lane.
#define NUM_WORDS ((LENGTH-NUM_SKIP)/NUM_SIZE)
static byte restored[LENGTH];

static int coefficient(word index) {
    int v;
    __builtin_memcpy(&v,output+4*index,4);
    return v;
}

#if NUM_COMPACT
// The encoder checks this specialization against every integer prediction.
// Both products are evaluated in binary64, with one final binary32 rounding.
static double real(word x) {
    float f;
    __builtin_memcpy(&f,&x,4);
    return f;
}
static word predict(word a, word b, int p, int q) {
    float f=(real(a)*p+real(b)*q)*0x1p-28;
    word bits;
    __builtin_memcpy(&bits,&f,4);
    return bits;
}
#elif NUM_FLOAT
// A finite binary32 word needs 277 magnitude bits in units of 2^-149.
// Five 64-bit limbs also accommodate the coefficients, sum and rounding.
typedef unsigned long limb;
static void accumulate(limb *total, word x, int c) {
    word e=(x>>23)&255;
    if (e==255) return;
    long m=(x&0x7fffff) | (e ? 0x800000 : 0);
    if (x>>31) m=-m;
    word shift=e ? e-1 : 0;
    __int128 carry=(__int128)(m*c)*(1UL<<(shift%64));
    for (word i=shift/64;i<5;i++) {
        carry+=total[i];
        total[i]=(limb)carry;
        carry>>=64;
    }
}

static word bit(const limb *a, word i) {
    return (a[i/64]>>(i%64))&1;
}

static word predict(word a, word b, int p, int q) {
    limb sum[5]={1UL<<27};
    accumulate(sum,a,p);
    accumulate(sum,b,q);
    // Clear fractional bits before taking the magnitude of the signed result.
    sum[0]&=~((1UL<<28)-1);
    word sign=bit(sum,319);
    if (sign) {
        limb carry=1;
        for (word i=0;i<5;i++) {
            sum[i]=~sum[i]+carry;
            carry=carry && !sum[i];
        }
    }
    word top=319;
    while (top>51 && !bit(sum,top)) top--;
    word shift=top-51;
    if (shift>=254) return 0;
    word m=0;
    for (word i=0;i<24;i++) m=2*m+bit(sum,top-i);
    return (sign<<31) | ((shift<<23)+m+bit(sum,top-24));
}
#else
static long signed_word(word x) {
    const word shift=32-8*NUM_SIZE;
    return ((int)(x<<shift))>>shift;
}

static word predict(word a, word b, int p, int q) {
    return (signed_word(a)*p + signed_word(b)*q + (1L<<27))>>28;
}
#endif

static void numerical(const byte *raw) {
    word history[2*NUM_WIDTH];
    for (word i=0;i<NUM_SKIP;i++) restored[i]=raw[i];
    for (word i=0;i<NUM_WORDS;i++) {
        word v=0;
        for (word j=0;j<NUM_SIZE;j++) {
            word plane=NUM_BIG ? NUM_SIZE-1-j : j;
            v|=(word)raw[NUM_SKIP+plane*NUM_WORDS+i]<<(8*j);
        }
#if NUM_ZIGZAG
        v=(v>>1) ^ (0u-(v&1));
#endif
        if (i>=2*NUM_WIDTH) {
            word lane=i%NUM_WIDTH;
            word lag=2*NUM_WIDTH;
            if (NUM_MODE) {
                word neighbor=(lane+(NUM_MODE==1 ? 1 : NUM_WIDTH-1))%NUM_WIDTH;
                lag=NUM_WIDTH+lane-neighbor;
            }
            v+=predict(history[(i-NUM_WIDTH)%(2*NUM_WIDTH)],
                       history[(i-lag)%(2*NUM_WIDTH)],
                       coefficient(2*lane),coefficient(2*lane+1));
        }
        history[i%(2*NUM_WIDTH)]=v;
        for (word j=0;j<NUM_SIZE;j++) {
            word pos=NUM_BIG ? NUM_SIZE-1-j : j;
            restored[NUM_SKIP+i*NUM_SIZE+pos]=v>>(8*j);
        }
    }
    for (word i=NUM_SKIP+NUM_SIZE*NUM_WORDS;i<LENGTH;i++) restored[i]=raw[i];
}
