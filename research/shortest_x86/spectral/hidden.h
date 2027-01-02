// Each selected frequency supplies two quadrature inputs to nonlinear neurons.
namespace spectral {
static unsigned bins[3], count, tick;
static int activation[6], weights[6], mixed, scale;
static unsigned load(const unsigned char* p) {
    count=p[0];
    for(unsigned i=0;i<count;i++) bins[i]=p[1+i*2]+256*p[2+i*2];
    return 1+2*count;
}
static int relu(int x) {return x>0?x:0;}
static int forecast(int p,int n) {
    static const signed char wave[16]={8,7,6,3,0,-3,-6,-7,-8,-7,-6,-3,0,3,6,7};
    int sum=0;
    scale=n;
    for(unsigned j=0;j<2*count;j++){
        unsigned phase=((tick*bins[j/2])>>8)+4*(j%2);
        int x=wave[phase&15];
        int bias=(2*p-n)*4/n;
        // A centered ReLU gates oscillator response by teacher confidence.
        activation[j]=relu(x+bias)-relu(bias);
        sum+=weights[j]*activation[j];
    }
    int room=p<n-p?p:n-p;
    mixed=p+(sum/128)*room/32768;
    return mixed;
}
static void learn(int y) {
    for(unsigned j=0;j<2*count;j++){
        int w=weights[j];
        int next=w-w/2048+(y*scale-mixed)*activation[j]/4096;
        weights[j]=next < -8192 ? -8192 : next>8192 ? 8192 : next;
    }
    ++tick;
}
}
