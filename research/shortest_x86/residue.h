// Correct a frozen teacher's odds. Positions are counted in decoded bits.
// All counters are cleared by the freestanding image loader.
struct Refit {
    using U=unsigned;
    U failures=0, history=0, prefix=1, bit=0, guess=0, p=0;
    int *active[6];
    static int bank[6][65536];
    U forecast(U base){
        guess=base>=2048;
        U v=guess?4095-base:base;
#if WARP
        if(v>0 && v<6)v+=WARP;
        else if(v>=64)v-=v*(2048-v)>>SLOPE;
#endif
#if STEPS
        U bin=(31-__builtin_clz(v|1))*2 + ((v>>((31-__builtin_clz(v|1))?30-__builtin_clz(v|1):0))&1);
        U keys[]={bin, bin+32*(failures&31), bin+32*prefix, bin+32*(history&255),
                  bin+32*((failures&7)*8+bit), bin+32*((history>>8)&255)};
        long delta=0;
        for(U j=0;j<STEPS;j++){
            active[j]=bank[j]+keys[j];
            delta+=*active[j];
        }
        // A bounded odds tilt, with more resolution near the two tails.
        long q=long(v)+((delta*(2*v+1)*(4095-long(v)))>>(SHIFT+13));
        v=q<0?0:q>4095?4095:q;
#endif
        p=v;
        return guess?4095-v:v;
    }
    void learn(U y){
        U err=y^guess;
#if STEPS
        int change=int(err*4096)-int(p);
        for(U j=0;j<STEPS;j++){
            int &a=*active[j];
            int z=a+change;
            a=z<-(1<<SHIFT)?-(1<<SHIFT):z>(1<<SHIFT)?(1<<SHIFT):z;
        }
#endif
        history=history*2+y;
        failures=failures*2+err;
        prefix=prefix*2+y;
        if(++bit==8){bit=0;prefix=1;}
    }
};
int Refit::bank[6][65536];
