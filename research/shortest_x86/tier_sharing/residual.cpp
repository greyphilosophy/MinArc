// Encode literal, first-spelling and repeat-marker events in one stream.
#define TIER_NO_MAIN
#include "tier.cpp"
int main() {
    static U counts[256][256][2];
    Range coder;
    U history=0;
    for(int ch;(ch=std::getchar())!=EOF;) {
        U v=1;
        for(int j=7;j>=0;--j) {
            auto c=counts[history][v];
            U y=coder.bit<false>(1+4094*(c[1]+1)/(c[0]+c[1]+2),(ch>>j)&1);
            c[y]++;
            v=2*v+y;
        }
        history=ch;
    }
    coder.finish();
    return std::fwrite(coder.data.data(),1,coder.data.size(),stdout)!=coder.data.size();
}
