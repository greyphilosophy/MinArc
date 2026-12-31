// Shared between the standalone expert and the trace recoder.
// One zero-initialized stream per process, covering 18,022,496 decisions.
struct NeuralRoute {
    using R = unsigned;
    struct Cell { R n[2], prior; };
    static inline Cell cells[ROUTE_MODE==7 ? 9216 : 1152];
    static inline R last[1<<20];
    static inline unsigned char bytes[2252812];
    Cell *cell;
    R base, member, weight, prefix, pos, distance, candidate, bitno;

    R forecast(R p) {
        R k=7-bitno;
        if (!bitno) {
            R h=0;
            for (R j=1;j<=4;j++)
                h=h*257+(pos>=j ? bytes[pos-j]+1 : 0);
            h=(h^(h>>16))*0x7feb352du;
            R &at=last[(h^(h>>15))&1048575];
            if (!distance && at) distance=pos+1-at;
            at=pos+1;
            candidate=distance ? bytes[pos-distance] : 0;
            prefix=0;
        }
        R route=distance ? 1+((candidate>>k)&1) : 0;
        if (pos && R(bytes[pos-1]>>(k+1))==prefix)
            route+=3*(1+((bytes[pos-1]>>k)&1));
        R bin=p>>8;
        cell=cells+bin+128*route+(ROUTE_MODE==7 ? 1152*k : 0);
        R n=cell->n[0]+cell->n[1];
        member=bin*256+128;
        if (ROUTE_MODE!=4)
            member=(cell->n[1]*32768+16*member+n/2)/(n+16);
        weight=ROUTE_MODE==5 ? 1024 : cell->prior+1;
        base=p;
        return ((4096-weight)*p+weight*member+2048)>>12;
    }

    void learn(R y) {
        // The arithmetic coder represents p by the odd numerator 2*p+1.
        R a=2*member+1, b=2*base+1;
        R hit=weight*(y ? a : 65536-a);
        R other=(4096-weight)*(y ? b : 65536-b);
        cell->prior=(4094ull*hit+(hit+other)/2)/(hit+other);
        ++cell->n[y];
        if (cell->n[0]+cell->n[1]>=1024) {
            cell->n[0]>>=1;
            cell->n[1]>>=1;
        }
        if (((candidate>>(7-bitno))&1)!=y) distance=0;
        prefix=2*prefix+y;
        if (++bitno==8) {
            bytes[pos++]=prefix;
            bitno=0;
        }
    }
};
