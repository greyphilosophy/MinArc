#include <cstdio>
#include <cstdlib>
#include "modes.h"
int main(int argc,char **argv) {
    if(argc!=2) return 1;
    spectral::mask=atoi(argv[1]);
    unsigned low=0, high=~0u, rec;
    while(fread(&rec,4,1,stdin)==1){
        unsigned p=spectral::forecast(rec&65535,65536), bit=rec>>24;
        unsigned mid=low+(((unsigned long)(high-low)*(65536-p))>>16);
        if(bit)low=mid+1;else high=mid;
        while((low^high)<(1u<<24)){
            putchar(low>>24);
            low<<=8;
            high=high*256+255;
        }
        spectral::learn(bit);
    }
    for(int i=0;i<4;i++,low<<=8)putchar(low>>24);
}
