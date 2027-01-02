// Rescale the local model's proposed correction using completed decisions.
// The unscaled predictor keeps its own learning trajectory.
#define spectral unscaled
#include "local.h"
#undef spectral

namespace spectral {
using I = long long;
static I cross, energy;
static int shift, delta, gain;
static unsigned load(const unsigned char* p) {
    if(!p[0]) return 1;
    unsigned char spec[7]={7};
    for(int i=1;i<7;i++) spec[i]=p[i];
    shift=4+2*p[0];
    return unscaled::load(spec);
}
static int fit(I c,I den) {
    if(c>=den) return 32768;
    if(c<=-den) return -32768;
    return int((c*32768+(c<0?-den/2:den/2))/den);
}
static int forecast(int p,int n) {
    delta=unscaled::forecast(p,n)-p;
    gain=fit(cross,energy+I(n)*n/64);
    return p+gain*delta/32768;
}
static void learn(int y) {
    I decay=1LL<<shift;
    cross+=I(delta)*(y*unscaled::scale-unscaled::base)-cross/decay;
    energy+=I(delta)*delta-energy/decay;
    unscaled::learn(y);
}
}
