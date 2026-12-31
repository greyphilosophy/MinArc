#include "stream.h"
#include "../../dynamics_interval.h"
#include "fork_fields.h"
#include "fork_short.h"
constexpr unsigned start=N-8*246814;
uint8_t obj[246814];
Row out[N];
int implied(unsigned n){
    if(n<start)return -1;
    unsigned off=(n-start)/8;
    int r=entry(obj,off);
    return r>=0?r:field(obj,off-245639);
}
struct Rule {int j,k,equal,invert;float factor;};
int main(){
    inputs();
    FILE *f=fopen("wrap","rb");unsigned char side[4];if(!f||fread(side,1,4,f)!=4)return 2;
    char name[80];int count;
    while(scanf("%70s%d",name,&count)==2){
        if(count<0||count>10)return 3;
        Rule rules[10];
        for(int k=0;k<count;k++){
            auto &r=rules[k];
            if(scanf("%d%d%d%d%f",&r.j,&r.k,&r.equal,&r.invert,&r.factor)!=5||r.j<0||r.j>=22)return 4;
            if(r.k<0 || (r.j==19 && r.k>=17) || (r.j==18 && r.k>=16) || !isfinite(r.factor))return 4;
        }
        auto t=clock();memset(Expert::weights,0,sizeof Expert::weights);
        memset(obj,0,sizeof obj);
        Expert m{};cursorPPM=0;Coder ac;double kl=0;unsigned skips=0;
        FILE* featurefile=fopen("/tmp/m15/signals","rb");if(!featurefile)abort();
        for(unsigned i=0;i<N;i++){
            if(i%8192==0)block(i,featurefile);
            auto s=student[i];unsigned y=s.y;
            unsigned p=m.forecast(signals[i%8192]);
            if(count==0&&p!=s.p)abort();
            out[i]={uint16_t(p),s.f,s.y};
            int skip=implied(i);
            if(skip<0)ac.add(p,y);
            else {if(((skip>>(7-i%8))&1)!=y)abort();++skips;}
            if(i>=start){auto &b=obj[(i-start)/8];b=2*b+y;}
            double target=(teacher[i].p+.5)/32768.,q=(p+.5)/32768.;
            kl+=target*log(target/q)+(1-target)*log((1-target)/(1-q));
            multiplier=1;
            Predicates bins(m,i,p);
            float e=(float(y)-m.prob)*(18.f/(16*(1<<RATE)));
            if(m.file>=10)e*=2.f;
            for(int k=0;k<count;k++){
                auto r=rules[k];if(r.j>=18)continue;
                int v=bins.x[r.j];
                if((r.equal?v==r.k:v<=r.k)!=r.invert)multiplier*=r.factor;
            }
            e*=multiplier;
            float gains[17];fill_n(gains,17,1.f);
            for(int k=0;k<count;k++)if(rules[k].j==19)gains[rules[k].k]*=rules[k].factor;
            for(int k=0;k<count;k++)if(rules[k].j==21){
                auto r=rules[k];for(int l=0;l<17;l++)gains[l]*=(r.k>>l)&1?r.factor:(r.invert?2-r.factor:1);
            }
            for(int j=0;j<16;j++){
                float a=e;
                for(int k=0;k<count;k++)if(rules[k].j==18&&rules[k].k==j)a*=rules[k].factor;
                for(int k=0;k<count;k++)if(rules[k].j==20){
                    auto r=rules[k];a*=(r.k>>j)&1?r.factor:(r.invert?2-r.factor:1);
                }
                for(int k=0;k<17;k++)m.rows[j][k]+=(a*gains[k])*m.features[k];
            }
            m.fails=2*m.fails+(y^m.guess);m.hist=2*m.hist+y;
        }
        fclose(featurefile);if(skips!=8064)abort();
        ac.finish(name);Reader rd;rd.init(name,side);
        for(unsigned i=0;i<N;i++){
            int skip=implied(i);auto y=skip<0?rd.read(out[i].p):((skip>>(7-i%8))&1);
            if(y!=out[i].y)abort();
        }
        if(ac.data.size()<496660){
            char path[90];snprintf(path,sizeof path,"%s.tape",name);
            FILE* t=fopen(path,"wb");if(!t||fwrite(out,sizeof(Row),N,t)!=N||fclose(t))abort();
        }
        printf("%s %zu %.5f %.5f\n",name,ac.data.size(),kl/log(256),double(clock()-t)/CLOCKS_PER_SEC);fflush(stdout);
    }
}
