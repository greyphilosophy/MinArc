// Stable profile IDs shared by framed members and self-extracting images.
#define MODE 1
#define MATCH_FEATURE 2
#define RATE64 2
#if PROFILE == 0
#define PARALLEL 8
#define EXPERT_WIDTH 16
#define DIFFER 5
#elif PROFILE == 1
#define PARALLEL 16
#define EXPERT_WIDTH 24
#define BANKS 2
#define TRANSFER 0
#define SAT_BLOCK 0
#define AUX_END 0
#define DIFFER 12
#define GUIDE 8
#define STEER 1
#define STOP 1
#define INITIAL 6
#define BOOST 5
#define PERSIST 64
#define GENERAL_PHRASES 1
#define WINDOW 8
#define ADAPT 1
#elif PROFILE >= 2 && PROFILE <= 4
#define GENERAL_SYNTH 1
#define PARALLEL 8
#define EXPERT_WIDTH (8 << (PROFILE-2))
#define DIFFER 5
#include "general_spectral.h"
#else
#error Unknown General neural profile
#endif

#ifdef GENERAL_STREAM
#include <cstdio>
#include <cstdlib>
static constexpr unsigned limit = 1u << 26;
static unsigned char result[limit];
static unsigned length() {
    unsigned n = 0;
    for (unsigned shift=0; shift<32; shift+=8) {
        int b=getchar();
        if (b==EOF) std::exit(2);
        n |= unsigned(b)<<shift;
    }
    if (n<4 || n>limit) std::exit(2);
    return n;
}
#if !defined(ENCODE) || defined(GENERAL_SYNTH)
static unsigned nextByte() {
    int c=getchar();
    if (c==EOF) std::exit(2);
    return unsigned(c);
}
#endif
#endif
#include "../research/shortest_x86/capacity/dual.cpp"
