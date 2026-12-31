// Cached trace format: native 32-bit ints in causal scan order.
// y, eight symbol channels, neighborhood, runs, conflict flag,
// baseline, eight symbol alternatives, twelve leave-one-out probabilities.
#include "../core/codec.h"
#include "../core/credit.h"
struct Record {int y,raw[8],near,run,ht,conflict,p[21];};
int main(int argc,char **argv){
    if(argc!=3)return 2;
    U stride=stoul(argv[1]);
    if(stride<16||stride>65536)return 2;
    vector<unique_ptr<Credit>> models;
    for(int mask:{1,2,4,8,16,31})for(int rate:{1,4,16,64})
        models.emplace_back(make_unique<Credit>(mask,rate,stride));
    vector<AC> coders(models.size()+1);
    Record r;
    U n=0,hits=0;
    size_t used;
    while((used=fread(&r,1,sizeof r,stdin))==sizeof r){
        if(r.y<0||r.y>1||r.near<0||r.near>=32||r.conflict<0||r.conflict>1)return 2;
        for(int j=0;j<21;j++)if((j==0||(r.conflict&&j>=9))&&(r.p[j]<1||r.p[j]>65535))return 2;
        int p=r.p[0];
        coders[0].code<false>(U(p)<<14,r.y);
        hits+=r.conflict;
        for(size_t i=0;i<models.size();i++){
            auto &m=*models[i];
            int q=r.conflict?m.predict(p,r.p+9,r.near,n):p;
            coders[i+1].code<false>(U(q)<<14,r.y);
            if(r.conflict)m.learn(q,r.p+9,r.near,n,r.y);
        }
        n++;
    }
    if(used||n!=stoul(argv[2])||!feof(stdin))return 2;
    cerr<<n<<" pixels, "<<hits<<" disagreements\n";
    for(size_t i=0;i<coders.size();i++){
        auto &ac=coders[i];
        ac.finish();
        cout<<(i?models[i-1]->mask:0)<<" "<<(i?models[i-1]->rate:0)<<" "<<105+ac.b.v.size()<<"\n";
    }
}
