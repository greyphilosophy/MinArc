// For an oriented string starting with 0, the marked intervals are the
// maximal one-runs. The total is capped at their summed length.
struct Runs {
    unsigned length=0,first=0,last=0,transitions=0,ones=0,current=0;
    unsigned long long sumGrid=0;
    static unsigned long long q(unsigned n,unsigned d,unsigned k){
        return (1ull*d*k+n/2)/n;
    }
    void close(){
        unsigned d=current/2+1;
        assert(q(current,d,current-1)<d && q(current,d-1,current-1)==d-1);
        sumGrid+=d;current=0;
    }
    void add(unsigned y){
        if(!length)first=y;
        if(length && y!=last){
            transitions++;
            if(current)close();
        }
        last=y;length++;
        if(y!=first){ones++;current++;}
    }
    void report(){
        if(current)close();
        unsigned d=1;
        while(q(length,d,ones)==q(length,d,ones+1))d++;
        unsigned r=transitions+1;
        printf("{\"bits\":%u,\"runs\":%u,\"measurements\":%u,\"orientation\":%u,"
               "\"oriented_ones\":%u,\"total_grid\":%u,\"sum_grids\":%llu}",
               length,r,r/2+1,first,ones,d,sumGrid+d);
    }
};
