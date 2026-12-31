// Residual logistic mixer on the existing decoder's causal forecasts.
// No recovered bit enters forecast(). Updating the teacher is separate.
#if PPM_DEPTH && !defined(CACHED_PPM)
#include "backoff.h"
#endif
struct Expert {
    using U=unsigned;
    using H=unsigned short;
    union Bits {float f; int i;};
#if PPM_DEPTH
#ifndef CACHED_PPM
    backoff::Model ppm{};
#endif
#ifdef INLINE_MATCH
    static constexpr int Channels=INPUTS+2;
#else
    static constexpr int Channels=INPUTS+1;
#endif
#else
    static constexpr int Channels=INPUTS;
#endif
#if BANKS || PPM_DEPTH
    static constexpr int D=Channels;
    static float weights[24064][D];
    float features[D],*rows[LAYERS],prob;
#else
    static constexpr int D=14;
    static float weights[2048][D];
    float features[D],*rows[6],prob;
#endif
    U file=0;
    U fails=0,hist=0,guess;
    static float stretchOdds(U p){
        Bits a={float(2*p+1)},b={float(8191-2*p)};
        return (a.i-b.i)*(1.f/8388608);
    }
    U forecast(const H *f){
        U p=f[0]>>1;
        guess=p>=2048;
        this->file=f[6]>>8;
        U order=f[6]&255, file=f[6]>>8;
#if BANKS
        // Keep groups in separate ranges, including in the combined model.
        U prefix=f[7]&255, q=(guess?4095-p:p)+1, lg=31-__builtin_clz(q), confidence=lg+16*(file>=10);
        U votes=0;
        for(int k=8;k<16;k++)votes=2*votes+(f[k]>=2048);
#endif
        U idx[]={0,1+order,321u+f[7],577+(hist&255),833+((order&15)*64)+(fails&63),2048+prefix*8+(order&7),4096+prefix*16+(file&15),8192+prefix*8+(fails&7),10240+(hist&1023),15872+(((hist>>8)&232)<<5)+(hist&31),11520+confidence*8+(order&7),11776+confidence*32+(fails&31),13056+(hist&31)*16+(order&15),13568+(fails&1023),14592+((hist>>8)&255),14848+(hist&127)*8+(fails&7)};
        float base=stretchOdds(p);
        features[0]=base;
        for(int k=1;k<14;k++){
            U q=f[k<=5?k:k+2];
            features[k]=stretchOdds(q)-base;
        }
#if INPUTS == 16
        features[14]=1;
        features[15]=guess?1.f:-1.f;
#endif
#if PPM_DEPTH
#if defined(CACHED_PPM)
        features[INPUTS]=stretchOdds(levels[cursorPPM++])-base;
#elif defined(LOG_PPM)
        features[INPUTS]=stretchOdds(levels[cursorPPM++]=ppm.forecast())-base;
#else
        features[INPUTS]=stretchOdds(ppm.forecast())-base;
#endif
#endif
#ifdef INLINE_MATCH
        features[INPUTS+1]=(res>>16)*float(MATCH_GAIN);
#endif
        float z=0;
        for(int j=0;j<LAYERS;j++){
            auto a=rows[j]=weights[idx[j]];
            for(int k=0;k<Channels;k++)z+=a[k]*features[k];
        }
        // Linear interpolation between adjacent powers of two. At zero
        // correction the integer probability is exactly the teacher's.
        z=z>8?8:z< -8?-8:z;
        Bits gain;
        gain.i=0x3f800000+int(z*8388608);
        float x=(2*p+1)*gain.f;
        prob=x/(x+(8191-2*p));
        U v=U(prob*32768);
        return v>32767?32767:v;
    }
    void learn(U y){
        float e=(float(y)-prob)*(18.f/(16*(1<<RATE)));
        if(action==1)e*=.5f;
        if(action==2)e*=2.f;
        if(action==3 && file>=10)e*=2.f;
        if(action==4 && file>=10)e*=.5f;
        if(action==5 && file<10)e*=.5f;
        if(action==6 && file<10)e*=2.f;
        if(action==7)e*=1.25f;
        if(action==8)e*=.75f;
// Reuse the error history and current probability. No flag bits
        // are transmitted, since the reader also knows y at this point.
#if POLICY & 1
        if((fails&7)==7)e*=1.5f;
#endif
#if POLICY & 2
        if((fails&31)==31)
            for(int k=0;k<Channels;k++)rows[0][k]*=.9375f;
#endif
#if POLICY & 4
        if((fails&255)==255)
            for(int k=0;k<Channels;k++)rows[0][k]=0;
#endif
#if POLICY & 8
        // Confidence-sensitive step from the Bernoulli variance.
        e*=1.125f-prob*(1-prob);
#endif
        for(int j=0;j<LAYERS;j++){
            float step=e;
#if POLICY & 16
            // Discount the global expert when the last three predictions missed.
            if(!j && (fails&7)==7)step*=.25f;
#endif
            for(int k=0;k<Channels;k++)rows[j][k]+=step*features[k];
        }
#if PPM_DEPTH && !defined(CACHED_PPM)
        ppm.learn(y);
#endif
        fails=2*fails+(y^guess);
        hist=2*hist+y;
    }
};
#if BANKS || PPM_DEPTH
float Expert::weights[24064][Expert::D];
#else
float Expert::weights[2048][Expert::D];
#endif
