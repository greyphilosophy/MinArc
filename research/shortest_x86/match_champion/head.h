// Logistic residual neuron. The active coordinate encodes verified span,
// teacher confidence and bit position. Train only while the prefix agrees.
struct MatchHead {
    using U=unsigned;
    float weights[32][8][8], *active, errorScale;
    U prefix, code;
    U predict(U p){
        if(!prefix){prefix=1;code=passage.suggestion();}
        U depth=31-__builtin_clz(prefix);
        active=nullptr;
        if((code>>(8-depth))!=prefix)return p;
        U bit=(code>>(7-depth))&1;
        U mass=bit?p:32767-p;
        U bucket=mass>>12;
        U length=passage.span;
        active=&weights[length<31?length:31][bucket][depth];
        float z=*active;
        union {int i;float f;} gain;
        gain.i=0x3f800000+int(z*8388608.f);
        float x=(2*mass+1)*gain.f;
        float q=x/(x+(65535-2*mass));
        errorScale=bit?q:1-q;
        U v=U(q*32768);
        if(v>32767)v=32767;
        return bit?v:32767-v;
    }
    void learn(U y){
        if(active){
            float d=float(y)-errorScale;
            U depth=31-__builtin_clz(prefix);
            float z=*active+(((code>>(7-depth))&1)?d:-d)*.0625f;
            *active=z>8?8:z< -8?-8:z;
        }
        prefix=2*prefix+y;
        if(prefix>=256){passage.append(prefix-256);prefix=0;}
    }
};
static MatchHead correctionHead;
