// Fixed-point online corrections. All inputs precede the bit being coded.
static int hidden[4], inputs[12], head[256][12], mean[256][12];
static U stride, above, patch, symbol, guess;

static void prepare(U i) {
    U a=i ? data[i-1] : 0;
    if (FORUM&1) {
        // Full order-one prior. Four signed Walsh projections drive a
        // frozen light GRU reservoir with a trained bit-prefix readout.
        static U counts[256][256];
        if (i>=2) ++counts[data[i-2]][a];
        int sum[4]={0}, total=256;
        for (U j=0;j<256;++j) {
            int v=1+counts[a][j];
            total+=v;
            for (int r=0;r<4;++r)
                sum[r]+=((j^(j>>4))>>r)&1 ? v : -v;
        }
        int last=hidden[3];
        for (int r=0;r<4;++r) {
            int u=(int)(128LL*sum[r]/total), old=hidden[r];
            int gate=128+clip(u+old/4,128);
            int relu=clip(u+last/2,128);
            hidden[r]=(gate*old+(256-gate)*(relu>0 ? relu : 0))/256;
            last=old;
        }
    }
    if (FORUM&8) {
        // Select row pitch by agreement on nonconstant neighborhoods.
        static U hits[257], shapes[65536], tiles[65536];
        if (i>257 && a!=data[i-2]) {
            for (U d=2;d<=256;++d) {
                hits[d]+=a==data[i-1-d] && data[i-2]==data[i-2-d];
                if (hits[d]>hits[stride]) stride=d;
            }
        }
        if (stride) {
            above=data[i-stride];
            U left=data[i-stride-1];
            U shape=(a<<8)|(left^above);
            U tile=hash((left<<24)|(above<<16)|(data[i-stride+1]<<8)|a)&65535;
            symbol=shapes[shape]; patch=tiles[tile];
            shapes[shape]=tiles[tile]=i+1;
        }
    }
    if (FORUM&16) {
        // Online tournament of affine byte recurrences at different lags.
        static int fitness[32];
        int best=0;
        guess=0;
        for (U j=1;j<=16 && 2*j<i;++j) {
            for (U r=0;r<2;++r) {
                U t=2*(j-1)+r;
                U pred=data[i-j-1]*(1+r)-r*data[i-2*j-1];
                fitness[t]=fitness[t]*63/64+((B)pred==a ? 48 : -16);
                if (fitness[t]>best) {
                    best=fitness[t];
                    guess=1+(B)(data[i-j]*(1+r)-r*data[i-2*j]);
                }
            }
        }
    }
}

static int vote(U value,int k) {
    return ((value>>k)&1) ? 64 : -64;
}

static int refine(int z,U prefix,int k,int *local,int *context,int *x,int m) {
    int base=clip(z/4096,512);
    if (FORUM&1)
        for (int r=0;r<4;++r) inputs[r]=hidden[r];
    if (FORUM&2) {
        inputs[4]=clip((score(local,x,m)-score(context,x,m))/4096,128);
        inputs[5]=clip((score(weights[0],x,m)-z/3)/4096,128);
    }
    if (FORUM&4) inputs[6]=base/4;
    if ((FORUM&8) && stride) {
        inputs[7]=vote(above,k);
        inputs[8]=symbol ? vote(data[symbol-1],k) : 0;
        inputs[9]=patch ? vote(data[patch-1],k) : 0;
        // Rectified agreement neuron for patch and shape proposals.
        int h=inputs[8]+inputs[9];
        inputs[10]=h>0 ? h : 0;
    }
    if ((FORUM&16) && guess) inputs[11]=vote(guess-1,k);
    int delta=score((FORUM&4)?mean[prefix]:head[prefix],inputs,12);
    return prob[512+clip(base+delta/16384,512)];
}

static void feedback(U prefix,int error) {
    learn(head[prefix],inputs,12,error);
    if (FORUM&4)
        for (int j=0;j<12;++j)
            mean[prefix][j]+=(head[prefix][j]-mean[prefix][j])/16;
}
