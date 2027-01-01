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
    static Expert e{};
    e.ppm.forecast();
    static_assert(VOCAB==22000 && Expert::WordDim==256);
    for(unsigned i=1;i<=VOCAB;i++) {e.rankWord[i]=i-1; e.vocab[i].uses=1;}
    e.countWords=VOCAB;
    assert(e.activeWord(0)==256 && e.activeWord(128)==64);
    assert(e.activeWord(129)==128 && e.activeWord(1152)==128);
    assert(e.activeWord(1153)==256);
    // A cold word receives its full gradient before promotion.
    auto &word=e.vocab[1153];
    word.length=1;
    word.text[0]='a';
    e.thought.v[255]=1;
    e.observeWord('a');
    e.observeWord(' ');
    assert(word.weights.v[255]==.125f && e.activeWord(1153)==64);
    assert(e.activeWord(128)==128 && e.activeWord(1152)==256);
    assert(e.wordDot(e.activeWord(1153),word.weights,e.thought)==0);
    e.observeWord('a');
    e.observeWord(' ');
    assert(word.weights.v[255]==.125f);
    // Force replacement of the second candidate. Its old weights must clear.
    e.probWord[1]=1;
    e.vocab[11001].weights.v[0]=1;
    e.observeWord('b');
    e.observeWord(' ');
    assert(e.rankWord[11001]==0 && e.vocab[11001].weights.v[0]==0);
    bool seen[VOCAB]={};
    for(unsigned i=1;i<=VOCAB;i++){
        auto r=e.rankWord[i];
        assert(r<VOCAB && !seen[r]);
        seen[r]=true;
    }
}
