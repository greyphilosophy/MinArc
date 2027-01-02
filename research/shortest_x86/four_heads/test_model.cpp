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
    static_assert(Expert::Heads==4 && Expert::Span==512);
    static_assert(Expert::Channels==21 && Expert::WordDim==80);
    // Each head reaches the same word feature through both the fixed
    // residual and the learned dense projection, including its last lane.
    for(int h=0;h<4;h++){
        int start=h*512;
        e.state={};
        e.state.v[start]=1;
        e.scoreWords();
        assert(e.thought.v[0]==Expert::squash(.25f));
        e.state={};
        e.state.v[start+511]=1;
        e.projection[1].v[start+511]=.5f;
        e.scoreWords();
        assert(e.thought.v[1]==Expert::squash(.5f));
        e.projection[1].v[start+511]=0;
        e.outputs[1].v[start+511]=1;
        e.ppm.forecast();
        e.consult(1,10);
        for(int i=0;i<4;i++)
            assert(i==h ? e.prediction[i]>.5f : e.prediction[i]==.5f);
        e.outputs[1].v[start+511]=0;
    }
    // Push a word gradient after the recurrent state has moved.
    e.countWords=1;
    e.vocab[1].length=e.vocab[1].uses=1;
    e.vocab[1].text[0]='a';
    e.vocab[1].weights.v[0]=1;
    e.state={};
    e.state.v[2047]=1;
    e.scoreWords();
    e.observeWord('a');
    e.state={};
    e.state.v[3]=1;
    e.observeWord(' ');
    assert(e.projection[0].v[2047]>0 && e.projection[0].v[3]==0);
    // Last slot must pair with the last slot of the opposite half.
    e.countWords=VOCAB;
    for(unsigned j=1;j<=VOCAB;j++)e.vocab[j].uses=1;
    e.slot=VOCAB-1;
    e.scoreWords();
    e.probWord[VOCAB]=1;
    e.probWord[VOCAB/2]=0;
    e.observeWord('b');
    e.observeWord(' ');
    assert(e.vocab[VOCAB/2].text[0]=='b');
}
