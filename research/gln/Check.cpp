// Test the very same inverse included in the self-extractor.
#include <cstdio>
using B = unsigned char;
using U = unsigned;
constexpr U pad = 0, LENGTH = 2;
int main() {
    B table[65536];
    if (std::fread(table, 1, sizeof table, stdin) != sizeof table) return 2;
    for (U a = 0; a < 256; ++a) {
        for (U x = 0; x < 256; ++x) {
            B data_bytes[] = {table[a], table[256*a+x]};
            #include "inverse.inc"
            if (data_bytes[0] != a || data_bytes[1] != x) return 1;
        }
    }
}
