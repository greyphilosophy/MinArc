// Refine every shortlisted family against the same training bytes. No access
// to either the transfer corpus or the evaluation-only detector.
#include "learner.h"
using namespace study;
int main(int argc,char **argv){
    if(argc!=3)return 1;
    auto data=readfile(argv[1]);if(data.size()<65536||data.size()>10000000)return 2;ifstream candidates(argv[2]);
    const U unit=lround(sqrt(sqrt(data.size())));
    double best=INFINITY;Rule winner;
    cout.precision(17);
    for(int i=0;i<24;i++){
        Rule start;double price,proxy;U fires;
        if(!(candidates>>start.a>>start.b>>start.sign>>start.threshold>>start.pause>>price>>fires>>proxy))return 2;
        if(start.a<=0||start.b<0||start.sign < -1||start.sign>1||!isfinite(start.threshold))return 2;
        for(double ratio:{.35,.6,.85,1.0})for(U scale:{27u,81u,243u}){
            Rule r=start;r.pause=unit*scale;r.threshold*=ratio;
            Gate g{r};
            double loss=run<0>(data,g);
            cout<<r.a<<" "<<r.b<<" "<<r.sign<<" "<<r.threshold<<" "<<r.pause<<" "<<loss<<" "<<g.count<<endl;
            if(loss<best){best=loss;winner=r;}
        }
    }
    ofstream out("refined");
    out<<setprecision(17)<<winner.a<<" "<<winner.b<<" "<<winner.sign<<" "<<winner.threshold<<" "<<winner.pause<<"\n";
    stats();
}
