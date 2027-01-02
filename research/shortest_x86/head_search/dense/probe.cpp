#include <initializer_list>
#define INPUTS 16
#define LAYERS 16
#define RATE 13
#define BANKS 7
#define PPM_DEPTH 12
#define PPM_ESCAPE 1
#define PPM_UPDATE 1
#define POLICY 0
static unsigned fnu, order;
#include "adaptive_expert.h"
extern "C" long read(int, void*, unsigned long);
extern "C" long write(int, const void*, unsigned long);
static Expert e{};
extern "C" int main() {
    unsigned short x[4096][16];
    unsigned out[4096];
    for (;;) {
        long n = read(0, x, sizeof x);
        if (!n)return 0;
        if (n < 0 || n % 32)return 1;
        for (int j = 0; j < n / 32; j++) {
            auto p = x[j];
            unsigned y = p[0] & 1;
            p[0] -= y;
            fnu = p[6] >> 8;
            order = p[6] & 255;
            out[j] = e.forecast(p) | (fnu << 16) | (y << 24);
            e.learn(y);
        }
        if (write(1, out, n / 8) != n / 8)return 2;
    }
}
