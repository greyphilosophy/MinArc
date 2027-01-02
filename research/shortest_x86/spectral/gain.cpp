// Offline selected-gain histogram. The reader carries no counters.
#include "amplitude.h"
#include <cstdio>
#include <cstdlib>
int main(int argc,char** argv) {
    if(argc!=3) return 1;
    unsigned long v=strtoul(argv[1],nullptr,10);
    unsigned char spec[7];
    for(int j=0;j<7;j++) spec[j]=v>>(8*j);
    spectral::load(spec);
    unsigned rec, scale=atoi(argv[2]), hist[5]={}, changed=0, proposed=0;
    while(fread(&rec,4,1,stdin)==1){
        int p=rec&65535;
        int q=spectral::forecast(p,scale);
        int a=spectral::gain;
        if(a < -32768 || a>32768 || q<0 || q>=int(scale)) return 2;
        ++hist[a==-32768?0:a<0?1:a==0?2:a<32768?3:4];
        changed+=q!=p;
        proposed+=spectral::delta!=0;
        spectral::learn(rec>>24);
    }
    printf("%u %u",proposed,changed);
    for(auto x:hist) printf(" %u",x);
    puts("");
}
