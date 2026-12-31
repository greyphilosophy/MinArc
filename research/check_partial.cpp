#include "codec.h"
#include "joint_src/image_patch.h"
#include "partial_shapes.h"

int main(){
    PartialShapes p;
    U row[9]{};
    int x[PartialShapes::features]{};
    auto prepare=[&](U col){
        fill_n(x,PartialShapes::features,0);
        p.prepare(row,col,16,x);
    };
    prepare(0);
    assert(!p.bucket);
    // A single pixel one line above must work before component closure.
    row[1]=1u<<12;
    prepare(0);
    assert(p.bucket && !p.bucket->size && !p.votes);
    auto *first=p.bucket;
    p.finish(1);
    prepare(0);
    assert(p.bucket==first && p.votes==1 && p.early==1 && x[0]>0 && x[2]==0);
    p.finish(1);
    prepare(0);
    assert(x[2]>0 && x[2]<=x[0]);
    p.finish(0);
    // A gap is distinct from ordinary matches and preserves distance.
    row[1]=0;
    row[2]=1u<<12;
    prepare(0);
    auto *second=p.bucket;
    assert(second && second!=first && !second->size);
    p.finish(0);
    prepare(0);
    assert(p.detached==1 && x[0]<0);
    p.finish(0);
    row[2]=0;
    row[3]=1u<<12;
    prepare(0);
    assert(p.bucket && p.bucket!=second && !p.bucket->size);
    p.finish(0);
    // Adjacent scanlines must not leak through the edges.
    row[3]=0;
    row[1]=1u<<13;
    row[0]=~0u;
    prepare(0);
    assert(!p.bucket);
    row[1]=1u<<11;
    row[0]=0;
    prepare(15);
    assert(!p.bucket);
    row[1]=0;
    row[0]=1;
    for(int i=0;i<512;i++){
        prepare(1);
        assert(p.bucket && p.bucket->size<=PartialShapes::capacity);
        p.finish(i>=64);
    }
    prepare(1);
    assert(p.bucket->size==PartialShapes::capacity && x[0]>0);
    PartialShapes::Trust t;
    assert(t.scale(128)==0);
    for(int i=0;i<1024;i++){
        t.observe(false);
        assert(t.correct+t.wrong<256);
        assert(t.scale(128)<0 && t.scale(-128)>0);
    }
    mt19937 rng(23);
    for(int j=0;j<10000;j++){
        for(auto &r:row)r=rng();
        prepare(j%16);
        for(int v:x)assert(abs(v)<=4096);
        p.finish(rng()&1);
    }
}
