#define JOINT_TEST
#include "joint.cpp"
int main(){
    for(unsigned p=0;p<32768;p++)loss[p]=cost(2*p+1);
    auto m=std::make_unique<Learner>();
    constexpr unsigned base=16384;
    auto cold=m->predict(base,0,0,0);
    for(auto p:cold)assert(p==base);
    m->hist[0].error=0;
    m->hist[m->idx[0]].error=6400;
    m->longer[m->idx[1]].error=-6400;
    auto &g=m->gates[0][m->bucket];
    g.score[0]=2;g.score[1]=1;
    auto q=m->predict(base,0,0,0);
    for(unsigned mask=0;mask<M;mask++)
        assert(q[mask]==((mask&1)?base+24:(mask&2)?base-24:base));
    g.score[0]=g.score[1]=0;
    m->update(base,0,1,true);
    assert(g.score[0]>0 && g.score[1]<0);
    unsigned before=m->h;
    m->update(base,0,0,false);
    assert(m->h==2*before);
    m->h=0;
    m->predict(base,0,0,0);
    assert(m->v[4]>base);
    m->h=1u<<18; // same slot but different 24-bit tag
    m->predict(base,0,0,0);
    assert(m->v[4]==base);
}
