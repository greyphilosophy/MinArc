// Decoder-side calibration on the frozen recurrent network. No masks or labels.
namespace expansion {
static unsigned history, position;
static float weights[131072][32], *active[16/STRIDE+1];
static unsigned forecast(unsigned p){
    unsigned lane=position%16;
    unsigned word=(history>>lane)&65535;
    unsigned key=65536+TRANSFORM;
    float z=0;
    for(auto &ptr:active){
        ptr=&weights[key][2*lane+(p>>14)];
        z+=*ptr;
        key>>=STRIDE;
    }
    // High confidence is visible now. Whether it is an error is not.
#if BRIDGE_MODE==1
    if(p<2048 || p>=30720)z=0;
#elif BRIDGE_MODE==2
    if(p<2048 || p>=30720)z*=0.25f;
#elif BRIDGE_MODE==3
    if(p<2048 || p>=30720)z+=(p<2048 ? 0.0625f : -0.0625f);
#elif BRIDGE_MODE==4
    if(p<2048 || p>=30720)z+=(p<2048 ? 0.125f : -0.125f);
#endif
    float a=2*p+1,b=65536-a;
    if(z>0)a*=1+z;else b*=1-z;
    unsigned q=unsigned(32768.f*a/(a+b));
    return q<32768?q:32767;
}
static void learn(unsigned y,unsigned p){
    for(auto ptr:active) *ptr+=(float(y)-(2*p+1)/65536.f)*BRIDGE_RATE;
    history=history*2+y;
    ++position;
}
}
