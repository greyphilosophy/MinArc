// The low bits encode a positive scale index, followed by the mode bit.
struct Router {
    int history[1048576];
    long long sums[levels];
    unsigned t, a, b, windows[levels], extrapolate;
    void init(unsigned id){
        unsigned x=1,y=2,n=0,prev=0;
        while(id){
            unsigned bit=id&1;
            id>>=1;
            if(prev && bit) break;
            n+=bit*x;
            unsigned z=x+y; x=y; y=z;
            prev=bit;
        }
        extrapolate=id;
        unsigned scale=1u<<(2*(n-1));
        windows[0]=4*scale; windows[1]=7*scale;
        for(unsigned j=2;j<levels;j++) windows[j]=windows[j-1]+windows[j-2];
    }
    unsigned key() const {
        unsigned k=0;
        for(unsigned j=0;j<levels;j++) k|=unsigned(sums[j]>0)<<j;
        return k;
    }
    unsigned predict(unsigned pa,unsigned pb,Mask mask){
        a=pa; b=pb;
        return (mask>>key())&1 ? b : a;
    }
    void update(int delta,unsigned id){
        if(!t) init(id);
        for(unsigned j=0;j<levels;j++)
            sums[j]+=delta-history[(t-windows[j])&1048575];
        if(extrapolate) sums[5]=static_cast<long long>(delta)+history[(t-1)&1048575];
        history[t++&1048575]=delta;
    }
    void advance(unsigned y,bool skip,unsigned id){
        unsigned inv=y?0:32767;
        update(skip?0:int(price(a^inv))-int(price(b^inv)),id);
    }
};
