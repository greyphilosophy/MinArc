// Dense vs diagonal x fixed vs learned coupled gates.
// Predictions for a byte precede the error signal for that byte.
static constexpr bool denseMode=DENSE_MODE, gateMode=GATE_MODE;
static constexpr int banks=gateMode?3:1, capacity=ADAPT_MODE?40:12;
U window, stride, progress;
struct Frame {
    Vector h0, m0, value, keep, outGate, exposed, error;
    U keys[3];
};
Frame frames[capacity];
U filled;
Vector memory;
Vector recurrent[banks][WIDTH]; // [bank][input][output]
static inline Vector embeds[131328][banks];

void trainBlock(){
    Vector dh{},dm{},dw[banks][WIDTH]{};
    for(int n=window-1;n>=0;--n){
        Frame &f=frames[n];
        Vector dz[banks]{};
        for(int i=0;i<WIDTH;i++){
            float y=f.exposed.v[i],o=f.outGate.v[i],k=f.keep.v[i],v=f.value.v[i];
            float g=dh.v[i]+f.error.v[i];
            float d=dm.v[i]+g*o*(1-y*y);
            d=__builtin_fmaxf(-4.f,__builtin_fminf(4.f,d));
            dz[0].v[i]=d*(1-k)*(1-v*v);
            if constexpr(gateMode){
                dz[1].v[i]=d*(f.m0.v[i]-v)*k*(1-k);
                dz[2].v[i]=g*y*o*(1-o);
            }
            dm.v[i]=d*k;
        }
        dh=Vector{};
        for(int b=0;b<banks;b++){
            for(U keyId:f.keys)for(int i=0;i<WIDTH;i++)
                embeds[keyId][b].v[i]+=.015625f*dz[b].v[i];
            for(int j=0;j<WIDTH;j++){
                float x=f.h0.v[j];
                for(int i=denseMode?0:j;i<(denseMode?WIDTH:j+1);i++){
                    dw[b][j].v[i]+=x*dz[b].v[i];
                    dh.v[j]+=recurrent[b][j].v[i]*dz[b].v[i];
                }
            }
        }
    }
    for(int b=0;b<banks;b++)for(int j=0;j<WIDTH;j++)
        for(int i=denseMode?0:j;i<(denseMode?WIDTH:j+1);i++)
            recurrent[b][j].v[i]+=.001953125f*dw[b][j].v[i];
}
void transition(U c){
    if(!window){window=12;stride=ADAPT_MODE?4:12;}
    if(filled){
        frames[filled-1].error=delta;
        if(filled==window){
            trainBlock();
            filled-=stride;
            // Carry the old forward states but only train on new output errors.
            for(U i=0;i<filled;i++){
                frames[i]=frames[i+stride];
                frames[i].error=Vector{};
            }
            if constexpr(ADAPT_MODE){
                progress+=stride;
                stride=4+progress/2500;
                if(stride>20)stride=20;
                window=stride*2;
                if(window<12)window=12;
                assert(filled<window && window<=capacity);
            }
        }
    }
    history=history*256+c;
    Frame &f=frames[filled++];
    f.h0=state;f.m0=memory;
    for(U j=0;j<3;j++)f.keys[j]=key(j);
    Vector z[banks]{};
    U seed=(history&255)+1;
    for(int i=0;i<WIDTH;i++){
        seed=seed*1664525+1013904223;
        z[0].v[i]=(int(seed>>24)-128)*.0009765625f;
    }
    for(int b=0;b<banks;b++){
        for(U keyId:f.keys)for(int i=0;i<WIDTH;i++)z[b].v[i]+=embeds[keyId][b].v[i];
        for(int j=0;j<WIDTH;j++)
            for(int i=denseMode?0:j;i<(denseMode?WIDTH:j+1);i++)
                z[b].v[i]+=state.v[j]*recurrent[b][j].v[i];
    }
    for(int i=0;i<WIDTH;i++){
        float k=.75f,o=.75f;
        if constexpr(gateMode){
            k=1.f/(1.f+__builtin_expf(-1.0986122886681098f-z[1].v[i]));
            o=1.f/(1.f+__builtin_expf(-1.0986122886681098f-z[2].v[i]));
        }
        float v=__builtin_tanhf(z[0].v[i]);
        f.value.v[i]=v;f.keep.v[i]=k;f.outGate.v[i]=o;
        memory.v[i]=k*memory.v[i]+(1-k)*v;
        f.exposed.v[i]=__builtin_tanhf(memory.v[i]);
        state.v[i]=o*f.exposed.v[i];
        assert(std::isfinite(state.v[i]) && __builtin_fabsf(memory.v[i])<=1.00001f);
    }
    delta=Vector{};
}
