// Differential test. Synthetic words exercise the transition even for
// rarely occurring heads. This file never enters a measured reader.
#include <stdint.h>
#include <stdio.h>
typedef uint32_t U;
static U hash(U x) {
    x ^= x>>16;
    x *= 0x7feb352d;
    return x ^ (x>>15);
}
#include "sequence.h"
#include "learned.h"
extern void compact_grammar(U *, U, U, U);

int main(void) {
    U field=0, random=42, seen=0, modes=0, heads=0;
    for (U pos=0; pos<2000000; ++pos) {
        random=random*1664525+1013904223;
        if (pos && !(pos&1)) {
            // Force every word through the fixed boundary rule, then
            // alternate a recurring head with related or noisy operands.
            if (heads<65536) field=heads;
            else if (pos<600000) field=(pos&2) ? 0x1234 : (0xabcd-pos)&65535;
            else if (pos<900000) field=(pos&2) ? 0x1057 : (0x8b00|(random>>24));
            else if (pos<1200000) field=(pos&2) ? 0x2039 : 0x8000;
            else field=random>>16;
        }
        U a=random&255, h[6], out[8]={42,0,0,0,0,0,0,43};
        U n=sequence(h,0,pos,field,pos&1,a);
        grammar(h,n,pos,field,pos&1,a);
        compact_grammar(out+1,pos,field,a);
        if (out[0]!=42 || out[7]!=43) return 1;
        for (U j=0;j<6;++j) {
            if (h[j]!=out[1+j]) {
                fprintf(stderr,"pos %u slot %u expected %x got %x\n",pos,j,h[j],out[1+j]);
                return 2;
            }
        }
        if (pos && !(pos&1) && !((h[0]>>20)&3) && heads<65536) ++heads;
        seen |= 1u<<((h[3]>>20)&3);
        modes |= 1u<<((h[3]>>16)&3);
    }
    if (heads!=65536 || seen!=7 || modes!=7) {
        fprintf(stderr,"heads %u depth mask %u kind mask %u\n",heads,seen,modes);
        return 3;
    }
    return 0;
}
