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
    e.observe(1);
    for(int h=0;h<4;h++){
        float err=1-e.prediction[h];
        assert(e.risk[0][h]==0 && e.risk[1][h]==err*err/32);
        assert(e.outputs[1].v[h*512]==1+.03125f*.5f*err*(.5f+.25f*h));
    }
    e.risk[1][0]=1;
    e.consult(2,10);
    e.outputs[2].v[0]=1;
    e.consult(2,10);
    assert(e.prediction[0]==e.power(.25f)/(1+e.power(.25f)));
    // Complete a byte and check the exact update support using the old keys.
    e.bitNode=128;
    unsigned keys[]={e.key(0),e.key(1),e.key(2)};
    for(int h=0;h<4;h++)e.delta.v[h*512]=1;
    e.observe(0);
    for(int h=0;h<4;h++)for(int j=0;j<3;j++)
        assert((e.inputRows[keys[j]].v[h*512]!=0)==(h==3||h==j));
}
