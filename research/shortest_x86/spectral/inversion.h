// Compare two completed 64-decision blocks. forecast() has already saved
// the boundary snapshot, but learn() has not seen the current outcome.
namespace reversal {
static long long alignment(unsigned frame,unsigned bin) {
    if(frame<2) return 0;
    long long dot=0;
    for(unsigned j=2*bin;j<2*bin+2;j++){
        unsigned prev=spectral::prefix[(frame-1)&15][j];
        int recent=int(spectral::prefix[frame&15][j]-prev);
        int earlier=int(prev-spectral::prefix[(frame-2)&15][j]);
        dot+=(long long)recent*earlier;
    }
    return dot;
}
struct History {
    unsigned previous=0,reverse=0,flat=0;
    unsigned outcomes[3][3]={};
    void boundary(unsigned frame,unsigned active,unsigned count){
        unsigned next=0,zero=0;
        for(unsigned i=0;i<count;i++){
            long long dot=alignment(frame,i);
            if(dot<0) next|=1u<<i;
            if(!dot) zero|=1u<<i;
            // Score the preceding decision only after its target completes.
            if(frame>=3 && (previous>>i&1))
                ++outcomes[(flat>>i&1)?2:(reverse>>i&1)][1+(dot>0)-(dot<0)];
        }
        previous=active;
        reverse=next;
        flat=zero;
    }
};
}
