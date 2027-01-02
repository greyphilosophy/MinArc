// Offline paired replay. Keep the full model learning on its original path.
#include "../../dynamics_interval.h"
#include "fork.h"
#include "local.h"
#include "inversion.h"
#include <cassert>
#include <cmath>

struct Stream {
    Coder main;
    unsigned low=0, high=~0u, bytes=0;
    double gain=0;
    void add(int p,int y,bool raster,double baseline);
};
static double loss(int p,int y,bool raster) {
    int mass=raster ? p : 2*p+1;
    int observed=y ? mass : 65536-mass;
    assert(observed>0);
    return 16-std::log2(double(observed));
}
void Stream::add(int p,int y,bool raster,double baseline) {
    gain+=baseline-loss(p,y,raster);
    if(!raster) {main.add(p,y); return;}
    unsigned mid=low+((uint64_t(high-low)*(65536-p))>>16);
    if(y) low=mid+1; else high=mid;
    while((low^high)<(1u<<24)){
        ++bytes; low<<=8; high=high*256+255;
    }
}
static unsigned char obj[246814];
static bool implied(unsigned t,int y) {
    if(t<8) return false;
    t-=8;
    unsigned j=t/8;
    assert(j<sizeof obj);
    static int prediction;
    if(t%8==0){
        prediction=field(obj,j-245639u);
        if(prediction<0) prediction=entry(obj,j);
    }
    obj[j]=obj[j]*2+y;
    if(t%8==7 && prediction>=0) assert(obj[j]==prediction);
    return prediction>=0;
}
static int output(int p,int n,int sum) {
    return p+(sum/128)*(p<n-p?p:n-p)/32768;
}
int main(int argc,char** argv) {
    using namespace spectral;
    if(argc!=4) return 1;
    int file=atoi(argv[1]);
    bool raster=file==13;
    int n=raster?65536:32768;
    unsigned long v=strtoul(argv[2],nullptr,10);
    unsigned char spec[7];
    for(int j=0;j<7;j++) spec[j]=v>>(8*j);
    load(spec);
    FILE* frames=fopen(argv[3],"wb");
    assert(frames && policy==7);
    unsigned rec, prior=0, current=0, skip=0;
    double score[11]={}, delta[11]={}, total[11]={};
    unsigned events[11]={}, positive[11]={}, negative[11]={};
    Stream streams[10];
    reversal::History history;
    while(fread(&rec,4,1,stdin)==1){
        int p=rec&65535,y=rec>>24;
        assert(p<n && y<2 && (raster || int((rec>>16)&255)==file));
        if(tick%64==0){
            prior=current;
            for(unsigned i=0;i<count;i++){
                score[i]=score[i]*15/16+delta[i];
                delta[i]=0;
            }
        }
        int q=forecast(p,n);
        current=active;
        if(tick%64==0) history.boundary(tick/64,active,count);
        if(file==11 && implied(tick,y)) ++skip;
        else {
            int reversed=0,signedScore=0,rotated=0;
            int parts[11]={},sum=0,repeat=0,earned=0,both=0;
            for(unsigned i=0;i<count;i++) if(active>>i&1){
                int j=2*i;
                int a=parts[i]=weights[j]*activation[j]+weights[j+1]*activation[j+1];
                sum+=a;
                if(history.reverse>>i&1){
                    reversed+=a;
                    // Half a cycle negates both signed inputs before the ReLU.
                    int bias=(2*p-n)*4/n;
                    for(int k=j;k<j+2;k++)
                        rotated+=weights[k]*(relu(bias-feature[k])-relu(bias));
                }
                if(score[i]!=0) signedScore+=score[i]>0?a:-a;
                if(prior>>i&1) repeat+=a;
                if(score[i]>0){
                    earned+=a;
                    if(prior>>i&1) both+=a;
                }
            }
            assert(q==output(p,n,sum));
            double ref=loss(p,y,raster);
            int z[]={p,q,output(p,n,repeat),output(p,n,earned),output(p,n,both),
                     output(p,n,-sum),output(p,n,sum-reversed),
                     output(p,n,sum-2*reversed),output(p,n,signedScore),
                     output(p,n,sum-reversed+rotated)};
            for(int i=0;i<10;i++) streams[i].add(z[i],y,raster,ref);
            for(unsigned i=0;i<count;i++) if(active>>i&1){
                double gain=loss(output(p,n,sum-parts[i]),y,raster)-loss(q,y,raster);
                delta[i]+=gain;
                total[i]+=gain;
            }
        }
        learn(y);
        if(tick%64==0){
            assert(fwrite(acc,sizeof(unsigned),2*count,frames)==2*count);
            for(unsigned i=0;i<count;i++) if(active>>i&1){
                events[i]++;
                positive[i]+=delta[i]>0;
                negative[i]+=delta[i]<0;
            }
        }
    }
    assert(feof(stdin) && fclose(frames)==0);
    printf("%u %u\n",tick,skip);
    for(auto& st:streams){
        if(!raster) st.main.finish("scratch");
        printf("%zu %.12f\n",(raster?st.bytes:st.main.data.size())+4,st.gain);
    }
    for(auto& row:history.outcomes)
        printf("%u %u %u\n",row[0],row[1],row[2]);
    for(unsigned i=0;i<count;i++)
        printf("%u %u %u %u %.12f\n",bins[i],events[i],positive[i],negative[i],total[i]);
}
