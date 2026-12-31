// Sufficient statistics for the residual score screen, no fitted data ships.
#include <cstdio>
#include <cstdint>
struct Block {
 double g[3]{}, h[3][3]{};
 void add(double y,double p,double m,double a,double b){
   double x[]={m,a,b};
   for(int i=0;i<3;i++){
     g[i]+=(y-p)*x[i];
     for(int j=0;j<3;j++) h[i][j]+=p*(1-p)*x[i]*x[j];
   }
 }
};
static Block rows[4][256];
int main(int argc,char**argv){
 if(argc!=2)return 1;
 unsigned n=0,hist=0,miss=0,count[512]={};
 uint16_t f[16];
 while(fread(f,2,16,stdin)==16){
   unsigned y=f[0]&1,bin=f[0]>>1, prefix=f[7]&255;
   if(bin>=4096)return 2;
   unsigned votes=0;
   for(int k=8;k<16;k++)votes+=f[k]>=2048;
   int a=8-2*int(votes), b=(a*a-8)/2;
   double l=count[2*prefix]+1,r=count[2*prefix+1]+1;
   unsigned key[]={0,prefix,(prefix^miss)&255,(prefix^hist)&255};
   for(int j=0;j<4;j++)
     rows[j][key[j]].add(y,(bin+.5)/4096,(r-l)/(l+r),a/8.,b/28.);
   count[2*prefix+y]++;
   hist=2*hist+y;miss=2*miss+(y^(bin>=2048));
   ++n;
   if(n==262144){
     FILE*fp=fopen(argv[1],"wb");
     if(!fp||fwrite(rows,1,sizeof rows,fp)!=sizeof rows||fclose(fp))return 3;
   }
 }
 return n!=18022496||ferror(stdin)||fwrite(rows,1,sizeof rows,stdout)!=sizeof rows;
}
