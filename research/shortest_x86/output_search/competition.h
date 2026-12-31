// Causal online competition. Each shadow computes its own prediction and
// gradient. Only the winner from past bits supplies this bit's range split.
static int shadow[2][512][24];
static U loss[3];
static int forecast[3];

static int *model(int id, U row) {
    return id ? shadow[id-1][row] : weights[row];
}

static int choose(U prefix, U prior, int *x, int n) {
    int best=0;
    for (int id=0; id<3; ++id) {
        int z=score(model(id,0),x,n)+score(model(id,prefix),x,n)
            +score(model(id,prior),x,n);
        forecast[id]=prob[512+clip(z/4096,512)];
        if (loss[id]<loss[best]) best=id;
    }
#if POLICY == 8
    // Halve the weight for every eight extra discounted bits.
    U total=0, mass=0;
    for (int id=0; id<3; ++id) {
        U shift=(loss[id]-loss[best])>>11;
        U weight=shift<16 ? 32768u>>shift : 0;
        mass+=weight;
        total+=weight*forecast[id];
    }
    return (int)((total+mass/2)/mass);
#else
    return forecast[best];
#endif
}

static void compete(U prefix, U prior, int *x, int n, int y) {
    U rows[3]={0,prefix,prior};
    for (int id=0; id<3; ++id) {
        int err=y*4096-forecast[id];
        U q=y ? forecast[id] : 4096-forecast[id];
        int k=31-__builtin_clz(q);
        // Piecewise linear approximation of -256 log2(q/4096).
        U penalty=(13-k)*256-((q<<8)>>k);
        loss[id]=loss[id]-(loss[id]>>11)+penalty;
        int divisor=id==0 ? 8192 : id==1 ? 4096 : 16384;
        for (int r=0; r<3; ++r) {
            int *w=model(id,rows[r]);
            for (int j=0; j<n; ++j)
                w[j]=clip(w[j]+x[j]*err/divisor,32767);
        }
    }
}
