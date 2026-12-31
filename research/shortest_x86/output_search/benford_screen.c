#include <stdint.h>
#include <stdio.h>
#include <math.h>
typedef unsigned U;
#include "benford.h"
int main(int argc, char **argv) {
    if (argc!=2) return 1;
    FILE *f=fopen(argv[1],"rb");
    if (!f) return 2;
    double bits=0;
    int b; U prev=0;
    while ((b=getchar())!=EOF) {
        U prefix=1; for (int k=7;k>=0;--k) {
            int l=getc(f), h=getc(f);
            if (l<0 || h<0 || h>15 || !(l+h)) return 3;
            U base=l+256*h, y=(b>>k)&1;
            U p=bf_predict(base,prefix,k,prev);
            bits+=12-log2(y?p:4096-p);
            putchar(p&255);
            putchar(p>>8);
            bf_update(prefix,k,prev,y,p); prefix=prefix*2+y;
        }
        prev=b;
    }
    if (getc(f)!=EOF || ferror(f) || ferror(stdin)) return 4;
    fprintf(stderr,"%.9f\n",bits);
}
