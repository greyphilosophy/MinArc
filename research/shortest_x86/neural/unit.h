// The same causal state is used for fitting, encoding and freestanding decoding.
// Each hidden unit has a fixed sparse input projection. Q8 readout coefficients.
struct Residual {
    struct Cell { float error,variance; };
    Cell table[1<<19],*picked[12];
    unsigned history,partial,index;
    float average[4],p,v,h[16];
    static float squash(float x,float scale){
        float root;
        __asm__("sqrtss %1,%0":"=x"(root):"x"(x*x+scale));
        return x/root;
    }
    void features(unsigned prob){
        p=(prob+.5f)/32768.f;
        v=p*(1-p);
        unsigned mask=0;
        for(unsigned j=0;j<CONTEXTS;j++){
            unsigned key=(j<5 ? history&mask :
                j<9 ? (history>>(j-5)*8)&255 :
                j==9 ? history&0xff00ff :
                j==10 ? history&0xe0e0e0e0 : history&0x1f1f);
            mask=mask*256+255;
            unsigned slot=((key*257+partial)*13+j)*2654435769u>>13;
            Cell *c=picked[j]=&table[slot];
            h[j]=squash(c->error,1+c->variance);
        }
        for(unsigned j=0;j<4;j++)h[12+j]=squash(average[j],.04f);
    }
    unsigned predict(unsigned prob){
        features(prob);
        float delta=0;
        for(unsigned j=0;j<16;j++)delta+=weights[j]*h[j];
        float q=p+v*squash(delta,65536.f);
        unsigned r=unsigned(q*32768);
        return r>32767?32767:r;
    }
    void learn(unsigned y){
        float e=float(y)-p;
        for(unsigned j=0;j<CONTEXTS;j++){
            Cell *c=picked[j];
            c->error=c->error*.96875f+e;
            c->variance=c->variance*.96875f+v;
        }
        float speed=.5f;
        for(auto &a:average){a+=(e-a)*speed;speed*=.125f;}
        partial=partial*2+1+y;
        if(++index==8){ history=history*256+((partial+1)&255);partial=index=0; }
    }
};
static Residual neuron;
