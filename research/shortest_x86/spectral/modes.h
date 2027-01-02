// Quantized sine/cosine features at periods 4, 8 and 16 decisions.
// A shared output error couples active quadrature pairs.
namespace spectral {
static int weights[6], feature[6], mixed, scale;
static unsigned mask, tick;
static int forecast(int p, int n) {
    static const signed char wave[16]={8,7,6,3,0,-3,-6,-7,-8,-7,-6,-3,0,3,6,7};
    scale=n;
    int sum=0;
    for(unsigned j=0;j<6;j++){
        unsigned phase=(tick<<(2-j/2))+(j%2)*4;
        feature[j]=(mask>>(j/2)&1)?wave[phase&15]:0;
        sum+=weights[j]*feature[j];
    }
    int room=p<n-p?p:n-p;
    int delta=(sum/128)*room/32768;
    mixed=p+delta;
    return mixed;
}
static void learn(int y) {
    int err=y*scale-mixed;
    for(int j=0;j<6;j++){
        int w=weights[j];
        int next=w-w/2048+err*feature[j]/4096;
        weights[j]=next < -8192 ? -8192 : next>8192 ? 8192 : next;
    }
    ++tick;
}
}
