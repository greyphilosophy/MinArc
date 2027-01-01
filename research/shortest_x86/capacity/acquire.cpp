// Private causal teacher stream -> unordered charge histogram. No model training.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
#ifdef NDEBUG
#error Assertions required
#endif

int main(){
    unsigned count[8192]={};
    for(unsigned i=0;i<N;i++){
        uint16_t x[16];
        assert(fread(x,sizeof x,1,stdin)==1 && x[0]<8192);
        trace[i].p=x[0]>>1;
        trace[i].y=x[0]&1;
    }
    assert(getchar()==EOF);
    unsigned skipped=0;
    for(unsigned j=0;j<sizeof obj;j++){
        int p=field(obj,j-245639u);
        if(p<0) p=entry(obj,j);
        for(unsigned k=0;k<8;k++) obj[j]=2*obj[j]+trace[first+8*j+k].y;
        if(p>=0){assert(p==obj[j]); implied[j]=1; skipped+=8;}
    }
    assert(skipped==8064);
    for(unsigned i=0;i<N;i++){
        if(i>=first && implied[(i-first)/8]) continue;
        ++count[2*trace[i].p+trace[i].y];
    }
    // With unit odds gain, the decoder's conversion gives 8*p+4.
    // Scan the full Q15 output alphabet rather than assuming monotonic cost.
    unsigned lowest=cost(1);
    for(unsigned i=1;i<32768;i++) lowest=std::min(lowest,cost(2*i+1));
    for(unsigned x=0;x<8192;x++) if(count[x]){
        unsigned q=8*(x>>1)+4;
        printf("%u %u %u\n",count[x],cost(2*((x&1)?q:32767-q)+1),lowest);
    }
}
