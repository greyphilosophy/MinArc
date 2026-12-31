// Training accepts one raw file. There are no trigger labels or reference parameters.
#include "learner.h"
using namespace study;
int main(int argc,char**argv){
    if(argc!=2)return 1;
    auto data=readfile(argv[1]);
    if(data.size()<65536||data.size()>10000000)return 2;
    // Evaluate the signal at the end of a block against the next block's
    // counterfactual benefit from discounting stale observations.
    const U span=lround(sqrt(sqrt(data.size())));
    vector<int> scales{1};
    for(int k=3;k<int(data.size()/50);k*=3)scales.push_back(k);
    vector<double> accum(scales.size());
    vector<vector<double>> samples;
    vector<double> improvement;
    Model base; double util=0;U t=0;
    for(U c:data){
        double g;
        double z=base.byte<0>(c,nullptr,&g);
        for(U j=0;j<scales.size();j++)accum[j]+=(z-accum[j])/scales[j];
        util+=g;
        if(++t%span==0){samples.push_back(accum);improvement.push_back(util);util=0;}
    }
    struct Entry{double score;Rule rule;};
    vector<Entry> pool;
    // Single states and signed sums. Search thresholds derived from observed
    // order statistics.
    for(U j=0;j<scales.size();j++)for(U k=0;k<=scales.size();k++){
        if(k==j)continue;
        for(int sign:{-1,1}){
            bool single=k==scales.size();
            if(sign==1 && (single||k<j))continue;
            vector<double> v;
            for(auto &row:samples)v.push_back(row[j]+(single?0:sign*row[k]));
            auto ordered=v;sort(ordered.begin(),ordered.end());
            Entry best{-INFINITY,{}};
            for(U n=2;n<ordered.size()/3;n*=3){
                double threshold=ordered[ordered.size()-n];
                for(U gap:{1u,7u,49u,343u}){
                    double value=0;
                    for(U i=0;i+1<v.size();++i)if(v[i]>threshold){
                        value+=improvement[i+1];i+=gap-1;
                    }
                    if(value>best.score)
                        best={value,{scales[j],single?0:scales[k],single?0:sign,threshold,gap*span}};
                }
            }
            pool.push_back(best);
        }
    }
    stable_sort(pool.begin(),pool.end(),[](auto &a,auto &b){return a.score>b.score;});
    // Price a shortlist on the training file itself. Retain the winner for
    // evaluation on a second file passed only to the separate evaluator.
    double best=INFINITY;Rule chosen;
    cout.precision(17);
    array<int,3> quota{8,8,8};
    for(U i=0;i<pool.size();++i){
        if(quota[1+pool[i].rule.sign]--<=0)continue;
        Rule r=pool[i].rule;
        Gate g{r};
        double cost=run<0>(data,g);
        cout<<r.a<<" "<<r.b<<" "<<r.sign<<" "<<r.threshold<<" "<<r.pause<<" "<<cost<<" "<<g.count<<" "<<pool[i].score<<endl;
        if(cost<best){best=cost;chosen=r;}
    }
    // Refine the fitted decision on the actual state trajectory. The
    // proxy alone cannot account for repeated events after an action.
    for(int pass=0;pass<2;pass++){
        Rule center=chosen;
        for(double multiplier:{.60,.8,.9,1.0,1.1})for(U separation:{span,span*9,span*81,span*729}){
            Rule r=center;r.threshold*=multiplier;r.pause=separation;
            Gate g{r};
            double cost=run<0>(data,g);
            cout<<r.a<<" "<<r.b<<" "<<r.sign<<" "<<r.threshold<<" "<<r.pause<<" "<<cost<<" "<<g.count<<" 0"<<endl;
            if(cost<best){best=cost;chosen=r;}
        }
    }
    ofstream f("policy");
    f<<setprecision(17)<<chosen.a<<" "<<chosen.b<<" "<<chosen.sign<<" "<<chosen.threshold<<" "<<chosen.pause<<"\n";
    stats();
}
