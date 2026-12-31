#include "events.h"
int main(){
    load();
    for(int i=0;i<N;i++){
        if(i>=first && implied[(i-first)/8]) continue;
        Row t=trace[i];
        assert(t.p<32768 && t.y<=1);
        unsigned m=t.y ? 2*t.p+1 : 65535-2*t.p;
        putchar(m&255);
        putchar(m>>8);
    }
    return ferror(stdout) || fflush(stdout);
}
