// Integer finite Hurwitz masses for ranks 0..7, scaled before rounding.
typedef struct { unsigned score[4], best, age; } Fit;
static Fit fit[4][16];
static unsigned mass(Fit *f, unsigned r) { return weights[f->best][r]; }
static void observe(Fit *f, unsigned r) {
    for (unsigned j=0;j<4;j++) {
        f->score[j]+=loss[j][r];
    }
    // Compare only after all four updates (including the old winner).
    f->best=0;
    for (unsigned j=1;j<4;j++)
        if (f->score[j]<f->score[f->best]) f->best=j;
    if (++f->age==256) {
        f->age=0;
        for (unsigned j=0;j<4;j++) f->score[j]/=2;
    }
}
static unsigned bucket(unsigned n) {
    unsigned r=0;
    while (n>1 && r<7) n>>=1, r++;
    return r;
}
static byte vocab[65536][8], coefficient[256];
static word position[65536], prefix, history, run;
static unsigned votes[512];
static void vote(unsigned x, unsigned amount) {
    for (x+=256;x>1;x>>=1) votes[x]+=amount;
}
static void prepare(byte *data, word i, word last) {
    unsigned c=last>>4;
    if (MINARC_HURWITZ&1) {
        Fit *f=&fit[0][c];
        for (unsigned j=0;j<8;j++)
            vote(vocab[prefix][j],(16*mass(f,j))/total[f->best]);
    }
    if ((MINARC_HURWITZ&2) && position[history]) {
        unsigned j=position[history]-1;
        Fit *f=&fit[1][c];
        vote(data[j],1+64*mass(f,bucket(i-j))/total[f->best]);
    }
    if ((MINARC_HURWITZ&4) && run) {
        Fit *f=&fit[2][c];
        unsigned tail=0, r=bucket(run);
        for (unsigned j=r;j<8;j++) tail+=mass(f,j);
        vote(last,16*(tail-mass(f,r))/tail);
    }
}
static void learn(byte *data, word i, word last, word x) {
    unsigned c=last>>4;
    if (MINARC_HURWITZ&1) {
        byte *v=vocab[prefix];
        unsigned j=0;
        while (j<7 && v[j]!=x) j++;
        observe(&fit[0][c],j);
        for (;j;j--) v[j]=v[j-1];
        v[0]=x;
        prefix=((x|32)>='a' && (x|32)<='z')?(prefix*257+x)&65535:0;
    }
    if (MINARC_HURWITZ&2) {
        if (position[history] && data[position[history]-1]==x)
            observe(&fit[1][c],bucket(i+1-position[history]));
        position[history]=i+1;
        history=(history*256+x)&65535;
    }
    if (MINARC_HURWITZ&4) {
        if (run && x!=last) observe(&fit[2][c],bucket(run));
        run=x==last?run+1:1;
    }
    // Clear every path, including branches outside the observed symbol.
    for (unsigned j=2;j<512;j++) votes[j]=0;
}
// One-hot linear neuron predicting the high bit from the previous byte.
// Quantize signed weights to [-4,3], zigzag coded in the arithmetic stream.
#ifdef ENCODE
static void train(byte *data, word n) {
    for (word i=1;i<n;i++) {
        byte *w=coefficient+data[i-1];
        int a=(*w&1)?-1-(*w>>1):*w>>1;
        int y=data[i]&128?1:-1;
        if (a*y<3) a+=y;
        *w=a<0?-2*a-1:2*a;
    }
}
#endif
static void split_weight(unsigned index,unsigned node,unsigned *a,unsigned *b) {
    Fit *f=&fit[3][index>>4];
    *a=*b=0;
    for (unsigned r=0;r<8;r++) {
        unsigned child=r+8;
        while (child/2>node) child/=2;
        if (child/2==node) {
            if (child&1) *b+=mass(f,r); else *a+=mass(f,r);
        }
    }
}
