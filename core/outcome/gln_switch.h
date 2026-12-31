#pragma once
#include "../gln_context.h"

// The prefix and each rolling history address an independent residual
// calibrator. Updates use its own probability, regardless of grid or mask.
namespace glnsw {
static GlnHistory history;
static int bank[extra][1<<18];
static int *slots[extra], delta[extra];

static void prepare(int pre,int k,const B *p){
    if(!k) history.advance(p[-2],p[-1]);
    for(int j=0;j<extra;++j){
        auto &bias=bank[j][hash32(history.keys[j]+U(pre)*0x9e3779b9u)>>14];
        slots[j]=&bias;
        delta[j]=(bias+2048)>>12;
    }
}
static void learn(int bit,int index){
    for(int j=0;j<extra;++j){
        int q=prob[clamp(index+delta[j],0,8192)];
        int &v=*slots[j];
        v=clamp(v+((bit*65536-q)>>3),-393216,393216);
    }
}
static Forecasts corrected(int qp,int index,int depth,int offset){
    int z=clipScore(index-4096+offset);
    return {fine[depth][4096+z], U(qp)<<14,
            fine[depth][4096+clipScore(z*15/16)],
            fine[depth][4096+clipScore(z*17/16)]};
}
#ifdef GLN_BATCH
static Reader readers[32];
static AC streams[32];
static int step(int qp,const Model &layer,int pre,int k,const B *p,U pos){
    prepare(pre,k,p);
    int bit=-1;
    for(int m=0;m<32;++m){
        Reader &r=readers[m];
        AC &ac=streams[m];
        if(!k && pos%r.width==0)r.start(ac);
        int offset=0;
        for(int j=0;j<5;++j)if(m&(1<<j))offset+=delta[j];
        auto f=corrected(qp,layer.index,layer.depth,offset);
        int decoded=ac.code<true>(f[r.choice]);
        if(m && bit!=decoded)throw runtime_error("subset divergence at byte "+to_string(pos)+" mask "+to_string(m));
        bit=decoded;
    }
    learn(bit,layer.index);
    return bit;
}
#elif defined(MINARC_SWITCH_ELF)
static int step(AC &ac,int qp,const Model &layer,int pre,int k,const B *p){
    prepare(pre,k,p);
    int offset=0;
    for(int d:delta)offset+=d;
#ifdef GLN_SINGLE
    int z=clipScore(layer.index-4096+offset);
    if(reader.choice>=2)z=clipScore(z*(reader.choice==2?15:17)/16);
    int bit=ac.code<true>(reader.choice==1 ? U(qp)<<14 : fine[layer.depth][4096+z]);
#else
    auto f=corrected(qp,layer.index,layer.depth,offset);
    int bit=ac.code<true>(f[reader.choice]);
#endif
    learn(bit,layer.index);
    return bit;
}
#endif
}
