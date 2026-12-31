#pragma once
#include "paq_contexts.h"

// OCF2. Fixed recurrent gates and learned readouts avoid serializing a network.
// Gates use a clipped affine sigmoid in 1/64 units, candidates a hard tanh.
struct GatedCell {
    int memory=0, hidden=0;
    void observe(int x,int residual,int retention){
        int forget=clamp(retention-abs(residual)/4+hidden/16,0,64);
        int input=clamp(48-retention/2+abs(residual)/4,0,64);
        int output=clamp(40+x/4+hidden/8,0,64);
        int candidate=clamp(x+residual/2+hidden/4,-64,64);
        memory=clamp((forget*memory+input*candidate)/64,-256,256);
        hidden=output*clamp(memory,-64,64)/64;
    }
};

struct Forest : PaqContexts {
    CloneGraph fast,slow;
    GatedCell recurrent[3];
    struct Match {
        vector<U> index=vector<U>(1<<17);
        U next=0, length=0, value=0;
        void start(const B *p,U i,U hash){
            U &last=index[hash32(hash)>>15];
            const B *data=p-i;
            if(next && data[next]==p[-1]){
                ++next;
                length=min(length+1,255u);
            }else{
                next=last;
                length=0;
                // Check the preceding eight bytes and allow two substitutions.
                if(next && next>=pad+8 && i>=pad+8){
                    int errors=0;
                    for(int j=1;j<=8;j++)errors+=data[next-j]!=p[-j];
                    if(errors<=2)length=8-errors;
                }
                if(!length)next=0;
            }
            last=i;
            if(next)value=data[next];
        }
        int vote(U pre,int k) const {
            if(!length || ((256+value)>>(8-k))!=pre)return 0;
            return (value>>(7-k)&1 ? 1 : -1)*(16+logs[length]);
        }
    } match[2];
    static constexpr int width=9;
    int bank[128][width]{}, *selected[3]{}, signals[width]{}, prior=0;
    U kind=0;
    void start(const B *p,U i,U h,U word,U prev,U classes){
        PaqContexts::start(p,i,h,word,prev,classes);
        match[0].start(p,i,p[-1]+256u*p[-3]+65536u*p[-6]);
        match[1].start(p,i,h&0xdfdfdfdfu);
        kind=level?0:word?1:p[-1]>=128?2:3;
    }
    int forecast(int base,int q,const int *teacher,U pre,int depth,int k,bool active){
        prior=PaqContexts::forecast(base,q,teacher,pre,depth,k,active);
        signals[0]=fast.predict();
        signals[1]=slow.predict();
        for(int j=0;j<3;j++)signals[2+j]=recurrent[j].hidden;
        for(int j=0;j<2;j++)signals[5+j]=match[j].vote(pre,k);
        signals[7]=graph.predict();
        signals[8]=16;
        selected[0]=bank[k];
        selected[1]=bank[8+kind*16+depth+8*active];
        selected[2]=bank[72+(prior>>12)+16*(signals[5]!=0)];
        int dot=0;
        for(auto w:selected)for(int j=0;j<width;j++)dot+=w[j]*signals[j];
        // Recover the logit directly from the parent mixer, without inverting
        // its rounded probability, then apply the specialized residual.
        int parent=0;
        for(auto w:rows)for(int j=0;j<K;j++)parent+=w[j]*x[j];
        return prob[4096+clamp(base+(parent>>12)+(dot>>12),-4096,4096)];
    }
    void update(int bit,int q,int teacher){
        int error=bit*65536-q;
        for(int j=0;j<width;j++){
            int step=(error*signals[j]+32768)>>16;
            for(auto w:selected)w[j]=clamp(w[j]+step,-16384,16384);
        }
        fast.observe(bit,4,64);
        slow.observe(bit,16,256);
        for(int j=0;j<3;j++)recurrent[j].observe(bit?48:-48,error/1024,24+18*j);
        PaqContexts::update(bit,prior,teacher);
    }
};
