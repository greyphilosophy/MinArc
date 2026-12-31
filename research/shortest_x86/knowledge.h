// Each expert sees its own forecast at update time. A disabled expert
// has no state or update in the emitted binary.
#include "relation.h"
static inline unsigned bounded(int x){return x<0?0:x>4095?4095:x;}
template<unsigned mask> struct Team {
    static constexpr unsigned count=__builtin_popcount(mask);
    Relation member[count];
    unsigned last[count];
    int delta[5];
    unsigned forecast(unsigned p){
        unsigned j=0;
        int sum=p;
        for(unsigned i=0;i<5;i++)if(mask>>i&1){
            unsigned shift=(i==1 || i==2)?11:14;
            unsigned q=last[j]=member[j].forecast(p,i+1,shift);
            delta[i]=int(q)-int(p);
            sum+=delta[i];
            j++;
        }
        return bounded(sum);
    }
    void learn(unsigned y){
        unsigned j=0;
        for(unsigned i=0;i<5;i++)if(mask>>i&1){
            member[j].learn(last[j],y,i+1);
            j++;
        }
    }
};
