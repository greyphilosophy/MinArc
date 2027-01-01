// The same causal residual network is compiled into the trace encoder and ELF.
namespace expansion {
constexpr float rate = (PLAN & 16) ? 0.25f : 1.f;
constexpr unsigned W = (PLAN & 1) ? 512 : 64;
struct Vector { float x[W]; };
static Vector embedding[65536], head[(PLAN & 8) ? 512 : 32], state, memory[256];
static float bias[8192], derivative[W];
static unsigned t, history, seeded;
static Vector *in, *out;
static float *offset;

static unsigned forecast(unsigned base) {
    unsigned lane=t%16, sign=base>>14;
    unsigned word=(history>>lane)&65535;
    unsigned op=word>>8;
    unsigned slot=lane*2+sign;
    offset=&bias[op*32+slot];
    in=&embedding[word];
    out=&head[slot+((PLAN&8) ? (op>>4)*32 : 0)];
    if(!seeded){
        unsigned seed=7;
        for(auto &v:head) for(float &a:v.x){
            seed=seed*1664525u+1013904223u;
            a=(seed>>31 ? 1.f : -1.f)*0.5f;
        }
        seeded=1;
    }
    // Hard attention over the latest state for each of four bytes with the same
    // top six bits. Query by dot product against learned state keys.
    Vector *read=nullptr;
    if(PLAN&4){
        float best=-1.e30f;
        for(int k=0;k<4;k++){
            Vector *v=&memory[(op&252)+k];
            float score=0;
            for(unsigned i=0;i<W;i++) score+=in->x[i]*v->x[i];
            if(score>best){ best=score; read=v; }
        }
    }
    float z=*offset;
    for(unsigned i=0;i<W;i++){
        float u=in->x[i];
        if(PLAN&2)u+=0.5f*state.x[i];
        if(PLAN&4)u+=0.25f*read->x[i];
        float d=1.f/(1.f+__builtin_fabsf(u));
        derivative[i]=d*d;
        state.x[i]=u*d;
        z+=out->x[i]*state.x[i];
    }
    if((PLAN&4) && lane==15)memory[op]=state;
    // Rational odds correction, neutral at z=0.
    float p=2*base+1, q=65536-p;
    if(z>0)p*=1+z;else q*=1-z;
    unsigned result=unsigned(32768.f*p/(p+q));
    return result<32768 ? result : 32767;
}
static void learn(unsigned y,unsigned pred) {
    float error=rate*(float(y)-(2*pred+1)/65536.f);
    *offset+=0.125f*error;
    for(unsigned i=0;i<W;i++){
        in->x[i]+=(0.25f/W)*error*out->x[i]*derivative[i];
        out->x[i]+=0.125f*error*state.x[i];
    }
    history=history*2+y;
    ++t;
}
}
