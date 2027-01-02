// Every slot indexes a completed prefix. Zero is never a valid match.
template<unsigned L, unsigned Gate, unsigned Bits, unsigned Ways>
struct Passage {
    using U=unsigned;
    unsigned char text[2252812];
    U slots[1u<<Bits][Ways], n, live, span;
    void append(U byte){
        if(live && text[live]==byte){ ++live; ++span; }
        else live=span=0;
        text[n++]=byte;
        if(n<L)return;
        U hash=0;
        for(U k=L;k;k--)hash=hash*257+text[n-k];
        auto &bucket=slots[(hash*2654435761u)>>(32-Bits)];
        if(!live){
            for(U j=0;j<Ways;j++){
                U p=bucket[j], k=0;
                while(k<p && k<64 && text[n-1-k]==text[p-1-k])++k;
                if(k>=L && k>span){span=k;live=p;}
            }
        }
        for(U j=Ways-1;j;j--)bucket[j]=bucket[j-1];
        bucket[0]=n;
    }
    U suggestion() const {
        return span>=L+Gate?256u+text[live]:0;
    }
};
