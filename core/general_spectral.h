// Adapted from MinArc spectral/local.h (multiscale trailing residuals).
#include <initializer_list>
// Causal trailing quadratures. A frame contains 64 teacher decisions.
// Prefix sums wrap modulo 2^32. A window difference fits signed 32 bits.
namespace spectral {
static unsigned bins[11], count, tick, policy, active;
static unsigned prefix[16][22], acc[22];
static int weights[22], activation[22], feature[22];
static int base, mixed, scale;

static unsigned load(const unsigned char* p) {
    policy=p[0];
    if(!policy) return 1;
    for(unsigned i=0;i<3;i++) bins[count++]=p[1+2*i]+256*p[2+2*i];
    for(unsigned k : {16u,32u,64u,128u,256u,512u,768u,1024u}) {
        bool found=false;
        for(unsigned j=0;j<count;j++) found|=bins[j]==k;
        if(!found) bins[count++]=k;
    }
    return 7;
}
static long long square(int x) {return (long long)x*x;}

// Select one peak per warmed scale. Coincident peaks share a neuron pair.
static void selectPeaks() {
    unsigned frame=tick/64;
    active=0;
    for(unsigned s=0;s<3;s++){
        unsigned span=1u<<(2*s);
        if(!(policy>>s&1) || frame<span) continue;
        unsigned* old=prefix[(frame-span)&15];
        long long best=0;
        unsigned bit=0;
        for(unsigned j=0;j<2*count;j+=2){
            long long power=square(int(acc[j]-old[j]))+square(int(acc[j+1]-old[j+1]));
            if(power>best) best=power,bit=1u<<(j/2);
        }
        active|=bit;
    }
    for(unsigned j=0;j<2*count;j++) prefix[frame&15][j]=acc[j];
}
static int relu(int x) {return x>0?x:0;}
static int forecast(int p,int n) {
    static const signed char wave[16]={8,7,6,3,0,-3,-6,-7,-8,-7,-6,-3,0,3,6,7};
    if(!(tick&63)) selectPeaks();
    base=p;
    scale=n;
    int sum=0, bias=(2*p-n)*4/n;
    for(unsigned j=0;j<2*count;j++){
        unsigned phase=((tick*bins[j/2])>>8)+4*(j%2);
        feature[j]=wave[phase&15];
        if(active>>(j/2)&1){
            activation[j]=relu(feature[j]+bias)-relu(bias);
            sum+=weights[j]*activation[j];
        }
    }
    int room=p<n-p?p:n-p;
    mixed=p+(sum/128)*room/32768;
    return mixed;
}
static void learn(int y) {
    for(unsigned j=0;j<2*count;j++){
        acc[j]+=(y*scale-base)*feature[j];
        if(active>>(j/2)&1){
            int w=weights[j];
            int next=w-w/2048+(y*scale-mixed)*activation[j]/4096;
            weights[j]=next < -8192 ? -8192 : next>8192 ? 8192 : next;
        }
    }
    ++tick;
}
}
