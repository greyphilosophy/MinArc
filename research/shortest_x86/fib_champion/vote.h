// One state for the whole stream. Neutral implied events advance the clock.
template<int shift, bool softer, bool product>
struct FibVote {
    unsigned a,b,oldA=1,oldB=1;
    int previous;
    bool switchNext;

    unsigned predict(unsigned p) {
        a=p;
        unsigned step=(p<16384?p:32767-p)>>shift;
        b=((p<16384)==softer)?p+step:p-step;
        return switchNext?b:a;
    }
    void learn(unsigned y,bool skip) {
        unsigned inv=y?0:32767;
        if(product){
            unsigned x=skip?1:2*(a^inv)+1;
            unsigned z=skip?1:2*(b^inv)+1;
            switchNext=x*oldA<z*oldB;
            oldA=x;
            oldB=z;
        }else{
            int delta=skip?0:int(clocks::price(a^inv))-int(clocks::price(b^inv));
            switchNext=previous+delta>0;
            previous=delta;
        }
    }
};
