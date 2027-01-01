#include <stdio.h>
#define MINARC_HURWITZ 15
typedef unsigned char byte;
typedef unsigned int word;
#include "tables.h"
#define ENCODE
#include "rank.h"

int main(void) {
    byte data[290];
    unsigned last=0;
    for (unsigned i=0; i<sizeof data; i++) {
        unsigned c=last/16, pre=prefix, hist=history;
        data[i]=i>=8 ? 0 : (i%13)*73%256;
        prepare(data,i,last);
        learn(data,i,last,data[i]);
        last=data[i];
        printf("%u %u %u %u %u %u",i+1,last,prefix,history,run,position[hist]);
        for (unsigned j=0;j<8;j++) printf(" %u",(unsigned)vocab[pre][j]);
        for (unsigned k=0;k<3;k++) {
            Fit *f=&fit[k][c];
            printf(" %u %u",f->best,f->age);
            for (unsigned j=0;j<4;j++) printf(" %u",f->score[j]);
        }
        puts("");
    }
    for (unsigned p=0;p<4;p++) {
        fit[3][0].best=p;
        for (unsigned n=1;n<8;n++) {
            unsigned a,b;
            split_weight(0,n,&a,&b);
            printf("%u %u\n",a,b);
        }
    }
    for (unsigned r=0;r<8;r++) {
        for (unsigned b=0;b<2;b++) {
            byte sample[]={0,128*b};
            coefficient[0]=r;
            train(sample,2);
            printf("%u\n",(unsigned)coefficient[0]);
        }
    }
}
