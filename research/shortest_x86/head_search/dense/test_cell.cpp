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

int main() {
    static Expert e{};
    for (unsigned i = 0; i < 12; i++) {
        e.transition(i);
        e.delta.v[0] = 0.001f;
    }
    assert(e.filled == 12);
    e.transition(12);
    assert(e.filled == (e.stride == 4 ? 9 : 1));
    assert(e.progress == (e.stride == 4 ? 4 : 0));
    for (unsigned i = 0; i + 1 < e.filled; i++)
        assert(e.frames[i].error.v[0] == 0);
}
