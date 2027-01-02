// Inputs are the existing local.h predictor, renamed localLog by the builder.
// A signed Q15 gain learns from completed observations only.
namespace spectral {
using I = long long;
static int gain=32768, delta, p, n;
static int clip(I v, int limit) {
    return v < -limit ? -limit : v > limit ? limit : int(v);
}
static int forecast(int base,int scale) {
    n=scale;
    delta=localLog::forecast(base,n)-base;
    return p=base+gain*delta/32768;
}
static void learn(int y) {
    // Use doubled masses for both coders. Raster has no half-step.
    int m=2*p+(n==32768);
    int observed=y?m:2*n-m;
    int room=localLog::base<n-localLog::base?localLog::base:n-localLog::base;
    // Differentiate through gain and the local readout with truncations
    // treated as identity. Both updates use the SAME pre-update gain.
    I step=(y?2LL:-2LL)*room*gain/(32LL*(observed?observed:1));
    localLog::learn(y,step);
    gain=clip(gain+(y?1LL:-1LL)*delta*4096/(observed?observed:1),32768);
}
}
