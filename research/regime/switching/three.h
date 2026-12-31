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
    static float weights[3][24064][D];
    float features[D],*rows[3][LAYERS],prob[3];
    double mass[3];
    unsigned prediction[3];
#else
    static constexpr int D=14;
    static float weights[2048][D];
    float features[D],*rows[6],prob;
#endif
    U fails=0,hist=0,guess;
    static float stretchOdds(U p){
        Bits a={float(2*p+1)},b={float(8191-2*p)};
        return (a.i-b.i)*(1.f/8388608);
    }
    U forecast(const H *f){
        U p=f[0]>>1;
        guess=p>=2048;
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
        if(!mass[0])for(double &d:mass)d=1./3;
        double total=.5;
        for(int h=0;h<3;h++){
        float z=0;
        for(int j=0;j<LAYERS;j++){
            auto a=rows[h][j]=weights[h][idx[j]];
            for(int k=0;k<Channels;k++)z+=a[k]*features[k];
        }
        // Linear interpolation between adjacent powers of two. At zero
        // correction the integer probability is exactly the teacher's.
        z=z>8?8:z< -8?-8:z;
        Bits gain;
        gain.i=0x3f800000+int(z*8388608);
        float x=(2*p+1)*gain.f;
        prob[h]=x/(x+(8191-2*p));
        U v=U(prob[h]*32768);
        prediction[h]=v>32767?32767:v;
        total+=mass[h]*prediction[h];
        }
        return U(total);
    }
    void learn(U y){
        double sum=0;
        for(int h=0;h<3;h++){
            unsigned p=prediction[h];
            sum+=(mass[h]*=y?p+.5:32767.5-p);
            float e=(float(y)-prob[h])*(18.f/(16*(1<<RATE)));
            if(h)e*=h==1?2.f:.5f;
            for(int j=0;j<LAYERS;j++)
                for(int k=0;k<Channels;k++)rows[h][j][k]+=e*features[k];
        }
        for(double &d:mass)d=d/sum*(1023./1024)+1./3072;
#if PPM_DEPTH && !defined(CACHED_PPM)
        ppm.learn(y);
#endif
        fails=2*fails+(y^guess);
        hist=2*hist+y;
    }
};
#if BANKS || PPM_DEPTH
float Expert::weights[3][24064][Expert::D];
#else
float Expert::weights[2048][Expert::D];
#endif
