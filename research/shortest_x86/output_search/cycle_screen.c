#include <stdio.h>
#include <math.h>
typedef unsigned U;
#include "cycle.h"
int main(int argc, char **argv) {
    if (argc!=2) return 1;
    FILE *f=fopen(argv[1],"rb");
    if (!f) return 2;
    double bits=0;
    int b; unsigned count=0;
    while ((b=getchar())!=EOF) {
        for (int k=7;k>=0;--k) {
            int l=getc(f), h=getc(f);
            if (l<0 || h<0 || h>15 || !(l+h)) return 3;
            U base=l+256*h, y=(b>>k)&1;
            U p=CYCLE ? cycle_step(base,0,0) : base;
            bits+=12-log2(y?p:4096-p);
            putchar(p&255);
            putchar(p>>8);
            if (CYCLE) cycle_step(base,y,1);
        }
        if (++count%65536==0) { fprintf(stderr,"%.12f\n",bits); bits=0; }
    }

    if (getc(f)!=EOF || ferror(f) || ferror(stdin)) return 4;
    if (count%65536) fprintf(stderr,"%.12f\n",bits);
}
