// Offline telemetry for the three-scale policy. No counters in the reader.
#include "local.h"
#include <cstdio>
#include <cstdlib>

int main(int argc,char** argv) {
    if(argc!=3) return 1;
    unsigned long v=strtoul(argv[1],nullptr,10);
    unsigned char spec[7];
    for(int j=0;j<7;j++) spec[j]=v>>(8*j);
    spectral::load(spec);
    unsigned rec, scale=atoi(argv[2]), last=0, changes=0, histogram[4]={};
    unsigned helped=0,hurt=0;
    while(fread(&rec,4,1,stdin)==1){
        int p=rec&65535;
        int q=spectral::forecast(p,scale);
        if(q!=p){
            if((q>p)==bool(rec>>24)) ++helped;
            else ++hurt;
        }
        if(!(spectral::tick&63)){
            unsigned mask=spectral::active;
            int n=__builtin_popcount(mask);
            if(n>3) return 2;
            ++histogram[n];
            if(spectral::tick && last!=mask) ++changes;
            last=mask;
        }
        spectral::learn(rec>>24);
    }
    printf("%u %u %u %u %u %u %u\n",helped,hurt,changes,histogram[0],histogram[1],histogram[2],histogram[3]);
}
