struct Lane {
    const B *next;
    unsigned z=~0u, x=0, q=0, b=0, p=0;
    unsigned take(){
        if(!(p/=2))b=*next++,p=128;
        return (p&b)>0;
    }
    void init(const B *start){
        next=start;
        for(int i=0;i<32;i++)x=x*2+take();
    }
    unsigned read(unsigned probability){
        unsigned mid=q+((unsigned long long)(z-q)*(2*probability+1)>>16);
        unsigned bit=x<=mid;
        if(bit)z=mid;else q=mid+1;
        for(;;){
            unsigned half=1u<<31;
            if(z>=half){
                if(q>=half)x-=half,q-=half,z-=half;
                else if(q>=(half/=2) && z<-half)x-=half,q-=half,z-=half;
                else break;
            }
            x=x*2+take();
            z=z*2+1;
            q*=2;
        }
        return bit;
    }
};
