#include <cassert>
#include <cmath>
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#define PPM_ESCAPE 1
#define PPM_UPDATE 1
static unsigned fnu,order;
#include "adaptive_expert.h"
int main(){
    static_assert(VOCAB==22000 && Expert::Heads==4 && Expert::Span==512);
    Expert e{};
    for(int h=0;h<4;h++){
        e.state.v[h*512]=.5f;
        e.outputs[1].v[h*512]=1;
    }
    e.ppm.forecast();
    e.consult(1,10);
    for(int h=0;h<4;h++){
        float m=e.power(.5f*(h+1));
        assert(e.prediction[h]==m/(1+m));
    }
    e.bitNode=128;
    unsigned keys[]={e.key(0),e.key(1),e.key(2)};
    for(int h=0;h<4;h++)e.delta.v[h*512]=1;
    e.observe(0);
    for(int h=0;h<4;h++)for(int j=0;j<3;j++)
        assert((e.inputRows[keys[j]].v[h*512]!=0)==(h==3||h==j));
}
