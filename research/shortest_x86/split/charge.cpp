// Replay exact U32 coding, charging complete bytes to the emitting file.
#include "../../dynamics_interval.h"
#include "fork.h"
#include <cassert>

struct Row { uint16_t p; uint8_t file, y; };
static unsigned char obj[246814];

int main(int argc, char **argv) {
    assert(argc == 2);
    int mode = atoi(argv[1]); // -1 for joint, otherwise file index
    Coder joint, restart;
    int previous = -1;
    size_t start = 0, bits = 0, implied = 0;
    auto finish = [&](bool last) {
        restart.finish("isolated");
        if (last) joint.finish("coded");
        printf("%d %zu %zu\n", previous, joint.data.size()-start, restart.data.size());
        restart = Coder{};
        start = joint.data.size();
    };
    Row t;
    int predicted = -1;
    while (fread(&t, sizeof t, 1, stdin)==1) {
        assert(t.file<12 && t.y<2 && (mode<0 || mode==t.file));
        if (previous != t.file) {
            if (previous>=0) { assert(t.file==previous+1); finish(false); }
            previous = t.file;
        }
        static int prefix=8;
        if (t.file==11 && prefix>0) --prefix;
        else if (t.file==11) {
            unsigned j=bits/8;
            assert(j<sizeof obj);
            if (!(bits%8)) {
                predicted=field(obj,j-245639u);
                if (predicted<0) predicted=entry(obj,j);
            }
            obj[j]=obj[j]*2+t.y;
            ++bits;
            if (predicted>=0) {
                if (!(bits%8)) assert(predicted==obj[j]);
                ++implied;
                continue;
            }
        }
        joint.add(t.p,t.y);
        restart.add(t.p,t.y);
    }
    assert(feof(stdin) && previous>=0);
    if (previous==11) assert(bits==8*sizeof obj && implied==8064);
    finish(true);
}
