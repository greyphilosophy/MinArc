// Independent state tests, including causal template lookups. Build with -Icore.
#include "codec.h"
#include "spatial_experts.h"
int main(){
    for(U mask:{1,2,4,8,16,31}){
        SpatialExperts state(mask);
        U rows[9]{},keys[80]{};
        vector<B> bits(65536);
        mt19937 rng(13);
        for(U i=0;i<bits.size();i++){
            int x[SpatialExperts::features]{};
            U stride=128;
            state.prepare(bits.data(),i,stride,rows,keys,0,x);
            for(auto t:state.tracks)if(t.length)assert(t.source<i);
            for(int f:x)assert(abs(f)<=4096);
            int z=int(i%8193)-4096;
            int corrected=state.correct(z,31,1023,511,36,31,31,~0u,~0u);
            assert(corrected>=-4096&&corrected<=4096);
            if(!i||!(mask&1))assert(corrected==z);
            U bit=i<32768?(i%11==0):rng()%2;
            int q=bit?1:65535;
            state.finish(bit,q);
            state.observe(bits.data(),i,stride,bit,q,false);
            bits[i]=bit;
            if(i==32767&&(mask&4))assert(state.period[0]%11==0&&state.period[0]>0);
            if(i>=31)assert(state.misses==~0u);
        }
        if(mask&8)for(auto h:state.cells){
            assert(h->count[0]+h->count[1]==bits.size());
            assert(h->fast<=32768);
        }
    }
}
