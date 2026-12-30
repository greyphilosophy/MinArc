#include "../../core/codec.h"
#include "../../core/online_model.h"

int main() {
    GlnHistory history;
    B prev = 0;
    for (U i=0; i<65536; ++i) {
        for (U x : {i>>8, i&255}) {
            history.advance(prev, x);
            prev = x;
            if (std::fwrite(history.keys, sizeof(U), extra, stdout) != extra) return 1;
        }
    }
}
