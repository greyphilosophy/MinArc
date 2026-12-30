#pragma once
// GLN_CONTEXT is a compile-time subset. Key streams are derived only
// from previously recovered bytes. First update sees (0,0).
static_assert(GLN_CONTEXT > 0 && GLN_CONTEXT <= 31);
constexpr int extra = __builtin_popcount(GLN_CONTEXT);
static Cell glnCells[1u<<22];

#if defined(GLN_GENERATE) && (GLN_CONTEXT & 12)
// One visit per divisor. Only the low byte of each sum is consumed.
static B d2[256], e4[256];
static void make_coefficients(){
    for(U d=1;d<=256;++d)
        for(U n=d;n<=256;n+=d){
#if GLN_CONTEXT & 4
            ++d2[n-1];
#endif
#if GLN_CONTEXT & 8
            e4[n-1]+=240u*d*d*d;
#endif
        }
}
#endif

struct GlnHistory {
    U keys[extra] = {};
    static B swap4(B x) { return B((x<<4)|(x>>4)); }
    void advance(B b, B a) {
        int j = 0;
        auto push = [&](U digit, int bits, U mask) {
            keys[j] = ((keys[j]<<bits) | digit) & mask;
            ++j;
        };
#if GLN_CONTEXT & 1
        push(swap4(a)&15, 4, 0xffffff);
#endif
#if GLN_CONTEXT & 2
        push(swap4(B(swap4(a)-swap4(b))), 8, 0xffff);
#endif
#if GLN_CONTEXT & 4
#ifndef GLN_GENERATE
        static constexpr B d2[256] = {GLN_D2};
#endif
        push(B(a-d2[b])&15, 4, 0xffff);
#endif
#if GLN_CONTEXT & 8
#ifndef GLN_GENERATE
        static constexpr B e4[256] = {GLN_E4};
#endif
        push(B(a-e4[b])>>4, 4, 0xffff);
#endif
#if GLN_CONTEXT & 16
        push(B(3*a)>>5, 3, 0x3ffff);
#endif
    }
};
