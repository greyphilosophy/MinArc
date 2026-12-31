// Teacher error, grouped by *past* history. These sums are only used to
// propose keys. The linked predictor has no access to the teacher trace.
#include <cstdint>
#include <cstdio>
int main(){
    uint32_t hist=0;
    static int64_t sums[32][256];
    uint16_t batch[4096][16];
    for(int i=0;i<18022496;){
        unsigned n=18022496-i;
        if(n>4096)n=4096;
        if(fread(batch,32,n,stdin)!=n)return 1;
        for(unsigned j=0;j<n;j++){
            unsigned p=batch[j][0]>>1, y=batch[j][0]&1;
            if(p>=4096)return 2;
            sums[hist&31][(hist>>8)&255]+=8192*int(y)-int(2*p+1);
            hist=2*hist+y;
        }
        i+=n;
    }
    if(getchar()!=EOF || fwrite(sums,1,sizeof sums,stdout)!=sizeof sums)return 3;
}
