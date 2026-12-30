#include "match_host.h"
static double loss[2][4096],gain[7][4][5];
static unsigned fired[7][4][5];
static int thresholds[]={2,4,6,8};
static int shifts[]={3,5,7,9,11};
int main(int argc,char **argv){
    if(argc!=2)return 1;
    unsigned n=atoi(argv[1]);
    if(!n || n>18022496)return 2;
    for(int i=0;i<4096;i++){
        loss[1][i]=-log2((2*i+1)/8192.);
        loss[0][i]=-log2((8191-2*i)/8192.);
    }
    for(unsigned i=0;i<n;i++){
        uint16_t v;
        if(fread(&v,2,1,stdin)!=1 || v>8191)return 3;
        unsigned p=v>>1,y=v&1;
        for(int policy=1;policy<=6;policy++){
            int vote=matchVote(policy,2);
            if(vote<0)continue;
            int span=policy<=2?res:support;
            for(int k=0;k<5;k++){
                unsigned q=adjustMatch(p,vote,shifts[k]);
                double d=loss[y][p]-loss[y][q];
                for(int j=0;j<4 && thresholds[j]<=span;j++){
                    gain[policy][j][k]+=d;
                    fired[policy][j][k]+=p!=q;
                }
            }
        }
        advance(y);
    }
    for(int i=1;i<=6;i++)for(int j=0;j<4;j++)for(int k=0;k<5;k++)
        printf("%d %d %d %u %.15g\n",i,thresholds[j],shifts[k],fired[i][j][k],gain[i][j][k]);
}
