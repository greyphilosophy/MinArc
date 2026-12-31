// Differentiate the sequential student against soft teacher targets and
// against observed bits. No teacher output is needed by the emitted rule.
#include "base.h"
struct State {unsigned hist,fails;float prob,slope;};
static State trace[N];
struct Delta {float t,y;};
static Delta g[24064][17];
struct Group {
    double soft=0,hard=0,t2=0,h2=0;int n=0;
    void add(double t,double y){soft+=t;hard+=y;t2+=t*t;h2+=y*y;n++;}
};
Group groups[DIMS][256],layers[16],cols[17];double gap=0,kl=0;
int main(){
    inputs();Expert m{};
    for(unsigned i=0;i<N;i++){
        auto s=student[i];auto v=teacher[i];
        auto p=m.forecast(signals[i]);if(p!=s.p)abort();
        trace[i]={m.hist,m.fails,m.prob,m.slope};
        double t=(v.p+.5)/32768.,q=(p+.5)/32768.;
        kl+=t*log(t/q)+(1-t)*log((1-t)/(1-q));
        gap+=log(s.y?t/q:(1-t)/(1-q));
        m.learn(s.y);
    }
    fprintf(stderr,"teacher KL bytes %.6f gap bytes %.6f cpu %.4f\n",kl/log(256),gap/log(256),double(clock())/CLOCKS_PER_SEC);
    for(int i=N-1;i>=0;i--){
        auto s=student[i];auto v=teacher[i];auto a=trace[i];
        m.hist=a.hist;m.fails=a.fails;cursorPPM=i;
        m.forecast(signals[i]);
        auto &x=m.features;float rate=18.f/(16*(1<<RATE))*(1+(s.f>=10));
        float e=(s.y-a.prob)*rate;
        float t=0,y=0;
        Delta *r[16];
        for(int j=0;j<16;j++){
            r[j]=g[(reinterpret_cast<char*>(m.rows[j])-reinterpret_cast<char*>(Expert::weights))/sizeof Expert::weights[0]];
            float u=0,b=0;
            for(int k=0;k<17;k++){
                auto d=r[j][k];u+=x[k]*d.t;b+=x[k]*d.y;
                cols[k].add(e*x[k]*d.t,e*x[k]*d.y);
            }
            layers[j].add(e*u,e*b);t+=u;y+=b;
        }
        Predicates bins(m,i,s.p);
        for(int j=0;j<DIMS;j++)groups[j][bins.x[j]].add(e*t,e*y);
        float scale=rate*a.prob*(1-a.prob);
        float dt=a.slope*((a.prob-(v.p+.5f)/32768)-scale*t);
        float dy=a.slope*((a.prob-s.y)-scale*y);
        if(!isfinite(dt)||!isfinite(dy))abort();
        for(auto row:r)for(int k=0;k<17;k++){
            row[k].t+=x[k]*dt;row[k].y+=x[k]*dy;
        }
    }
    auto print=[](int j,int k,Group&a){
        if(a.n)printf("%d %d %d %.8f %.8f %.8f %.8f\n",j,k,a.n,a.soft/log(256),a.hard/log(256),a.t2,a.h2);
    };
    for(int j=0;j<DIMS;j++)for(int k=0;k<256;k++)print(j,k,groups[j][k]);
    for(int k=0;k<16;k++)print(18,k,layers[k]);
    for(int k=0;k<17;k++)print(19,k,cols[k]);
    fprintf(stderr,"total cpu %.4f\n",double(clock())/CLOCKS_PER_SEC);
}
