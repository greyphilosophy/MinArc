#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define ENCODE
#include "model.h"

// KMP border gives the shortest period, including an incomplete final copy.
static void period(byte *x, word n) {
    word *border=calloc(n,sizeof(word)), k=0;
    if (!border) exit(1);
    for (word i=1;i<n;i++) {
        while (k && x[i]!=x[k]) k=border[k-1];
        border[i]=k+(x[i]==x[k]);
        k=border[i];
    }
    printf("%u",n-k);
}

// Shortest paths on byte offsets. A literal costs 1+length and a match
// costs 3 regardless of distance. The chain covers all equal triples.
typedef struct { word cost; unsigned short distance, length; } Step;
static word head[1<<18], prev[65536];
static void lz(byte *x, word n) {
    Step *dp=calloc((size_t)n+1,sizeof(Step));
    if (!dp) exit(1);
    for (word i=0;i<n;i++) {
        for (word l=1;l<=128 && l<=n-i;l++) {
            word c=dp[i].cost+l+1;
            if (!dp[i+l].cost || c<dp[i+l].cost) dp[i+l]=(Step){c,0,l};
        }
        if (n-i<3) continue;
        word key=((x[i]*65536u+x[i+1]*256u+x[i+2])*2654435761u)>>14;
        word h=head[key], longest=2, max=n-i<130?n-i:130;
        prev[i&65535]=h;
        head[key]=i+1;
        while (h && i-(h-1)<=65535 && longest<max) {
            word j=h-1;
            h=prev[j&65535];
            if (x[j+longest]!=x[i+longest]) continue;
            word l=0;
            while (l<max && x[i+l]==x[j+l]) l++;
            while (longest<l) {
                Step *v=&dp[i+(++longest)];
                if (!v->cost || dp[i].cost+3<v->cost)
                    *v=(Step){dp[i].cost+3,i-j,longest};
            }
        }
    }
    byte *out=malloc(dp[n].cost);
    if (!out) exit(1);
    for (word i=n;i;) {
        Step s=dp[i];
        i-=s.length;
        byte *p=out+dp[i].cost;
        if (s.distance) {
            p[0]=128+s.length-3; p[1]=s.distance; p[2]=s.distance>>8;
        } else {
            p[0]=s.length-1;
            memcpy(p+1,x+i,s.length);
        }
    }
    if (fwrite(out,1,dp[n].cost,stdout)!=dp[n].cost) exit(1);
}

int main(int argc,char **argv) {
    if (argc!=4) return 1;
    word n=strtoul(argv[1],0,10);
    byte *x=malloc(n);
    if (!n || !x || fread(x,1,n,stdin)!=n) return 1;
    if (!strcmp(argv[2],"period")) period(x,n);
    else if (!strcmp(argv[2],"lz")) lz(x,n);
    else model(x,n,NULL,strtoul(argv[2],0,10),atoi(argv[3]));
    return fflush(stdout)!=0;
}
