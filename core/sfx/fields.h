// Numeric ranks follow optimization/layout.py. Valid values trade places
// with residual tags, so even a literal tag in the input has an inverse.
namespace fields {
constexpr unsigned tag=0xf0000000u;
static int rankOf(unsigned w){
    int base=1;
    for(int e=63;e<70;e++){
        int shift=e<67?22-4*(e-63):8;
        if(((w>>24)&127)==unsigned(e)){
            int frac=int(w&0xffffff)-(1<<20);
            if(frac<0 || (e==63 && frac>=(3<<22)) || (frac&((1<<shift)-1)))return 0;
            int index=base+(frac>>shift);
            return w>>31?-index:index;
        }
        base+=(15<<20)>>shift;
    }
    return 0;
}
static unsigned unrank(int v){
    unsigned sign=v<0?0x80000000u:0;
    int r=(v<0?-v:v)-1;
    for(int e=63;e<70;e++){
        int shift=e<67?22-4*(e-63):8;
        int span=(15<<20)>>shift;
        if(r<span)return sign|(unsigned(e)<<24)|unsigned((1<<20)+(r<<shift));
        r-=span;
    }
    return 0;
}

// Eight-tap recursive least squares. Encoder and decoder both update from
// the original word. Periodic resets bound history and numerical drift.
template<bool undo,int K=8,int memory=200> static void numeric(unsigned char *x,unsigned n){
    constexpr double decay=1.-1./memory;
    const int limit=rankOf(0x45ffff00);
    double w[K],h[K],P[K][K];
    int age=0;
    for(unsigned i=0;i<n;i+=4){
        if(!age){
            for(int a=0;a<K;a++){
                w[a]=h[a]=0;
                for(int b=0;b<K;b++)P[a][b]=a==b?.01:0;
            }
        }
        double y=0;
        for(int a=0;a<K;a++)y+=h[a]*w[a];
        int pred=!(y>=-limit)?-limit:y>limit?limit:int(y+(y<0?-.5:.5));
        unsigned word;
        __builtin_memcpy(&word,x+i,4);
        word=__builtin_bswap32(word);
        int value=rankOf(word);
        unsigned result=word;
        if(value){
            int d=value-pred;
            result=tag+unsigned(d<0?-2*d-1:2*d);
        }else if(word>=tag && word<=tag+4*limit){
            int z=word-tag;
            int v=pred+((z>>1)^-(z&1));
            if(v && -limit<=v && v<=limit)result=unrank(v);
        }
        if(undo)value=rankOf(result);
        unsigned stored=__builtin_bswap32(result);
        __builtin_memcpy(x+i,&stored,4);
        if(!value || ++age==2048){age=0;continue;}
        double q[K]={},den=decay;
        for(int a=0;a<K;a++){
            for(int b=0;b<K;b++)q[a]+=P[a][b]*h[b];
            den+=q[a]*h[a];
        }
        for(int a=0;a<K;a++){
            double g=q[a]/den;
            w[a]+=g*(value-y);
            for(int b=0;b<K;b++)P[a][b]=(P[a][b]-g*q[b])/decay;
        }
        for(int a=K-1;a;a--)h[a]=h[a-1];
        h[0]=value;
    }
}
}
