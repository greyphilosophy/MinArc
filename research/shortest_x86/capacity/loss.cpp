// Q24 lower charge for the actual forecast, excluding implied bits.
#define MINARC_COLLECT_ONLY
#include "../quant/envelope.cpp"
int main(){
    load();
    for (unsigned i=0;i<32768;i++) loss[i]=cost(2*i+1);
    U total=0;
    for(unsigned i=0;i<N;i++){
        if (i>=first && implied[(i-first)/8]) continue;
        auto t=trace[i];
        total+=loss[t.y?t.p:32767-t.p];
    }
    printf("%llu\n",(unsigned long long)total);
}
