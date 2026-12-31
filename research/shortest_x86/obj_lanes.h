// Byte-lag residuals conditioned on bit offset within a two-byte word.
// The teacher still learns using its own unadjusted probability.
template<int N,int Prior> struct Lanes {
    using U=unsigned;
    struct Cell {float sum,v;};
    Cell cells[N][4096];
    unsigned long long history;
    U phase;
    float p;
    Cell& at(int j){return cells[j][(history>>(8*j)&255)*16+(phase&15)];}
    U forecast(U base){
        p=(base+.5f)/32768;
        float z=0;
        for(int j=0;j<N;j++){
            Cell& c=at(j);
            z+=c.sum/(Prior+c.v);
        }
        float a=p*(1+(z>0?z:0)), b=(1-p)*(1+(z<0?-z:0));
        U q=U(32768*a/(a+b));
        return q>32767?32767:q;
    }
    void learn(U y){
        for(int j=0;j<N;j++){
            Cell& c=at(j);
            c.sum+=y-p;
            c.v+=p*(1-p);
        }
        history=history*2+y;
        ++phase;
    }
};
