// Positive ranks 1..256. Equal mass per exponent bucket, including
// the truncated last bucket. Q20 binary logarithm by repeated squaring.
static U bf_log(U n) {
    U e=31-__builtin_clz(n), x=n<<(30-e), v=e;
    for (int j=0;j<20;j++) {
        x=((uint64_t)x*x)>>30;
        v=2*v+(x>>31);
        if (x>>31) x>>=1;
    }
    return v;
}

static U bf_prior(U base, U node) {
    static U tree[257][512];
    U *t=tree[base];
    if (!t[1]) {
        for (U lo=1;lo<=256;lo*=base) {
            U hi=lo*base;
            if (hi>257) hi=257;
            U span=bf_log(hi)-bf_log(lo);
            for (U n=lo;n<hi;n++)
                t[255+n]=((uint64_t)(bf_log(n+1)-bf_log(n))<<20)/span;
        }
        for (U i=255;i;i--) t[i]=t[2*i]+t[2*i+1];
    }
    return ((uint64_t)t[2*node+1]<<12)/t[node];
}

// XOR maps each raw prefix to another prefix. Swap the child masses
// when the corresponding bit of the previous byte is set.
static U bf_weights[3], bf_probs[3];
static U bf_counts[256][2];
static U bf_predict(U p,U prefix,U k,U prev) {
    U mask=BF_XOR ? prev : 0;
    U node=prefix^(mask>>(k+1)), *c=bf_counts[node];
    U sum=0, weight=0;
    if (!BENFORD && !bf_weights[0])
        bf_weights[0]=bf_weights[1]=bf_weights[2]=4096;
    for (int j=0;j<(BENFORD ? 1 : 3);j++) {
        U base=BENFORD ? BENFORD : (j==0 ? 2 : j==1 ? 10 : 16);
        U q=bf_prior(base,node);
        if (BF_LEARN)
            q=(4096*c[1]+8*q)/(c[0]+c[1]+8);
        if ((mask>>k)&1) q=4096-q;
        U r=(63*p+q+32)/64;
        bf_probs[j]=r;
        if (BENFORD) return r;
        sum+=bf_weights[j]*r;
        weight+=bf_weights[j];
    }
    return sum/weight;
}

static void bf_update(U prefix,U k,U prev,U y,U forecast) {
    U mask=BF_XOR ? prev : 0;
    if (BF_LEARN) {
        U *c=bf_counts[prefix^(mask>>(k+1))];
        if (++c[y^((mask>>k)&1)]==65536) {
            c[0]>>=1;
            c[1]>>=1;
        }
    }
    if (!BENFORD) for (int j=0;j<3;j++) {
        U w=bf_weights[j]*(y?bf_probs[j]:4096-bf_probs[j])/
            (y?forecast:4096-forecast);
        bf_weights[j]=w<1 ? 1 : w>16384 ? 16384 : w;
    }
}
