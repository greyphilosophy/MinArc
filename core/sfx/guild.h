// Called with constant opcodes in reverse program order. The compiler
// discards unused cases. A short final block never enters the program.
static byte scratch[8192];

static inline __attribute__((always_inline)) void ungather(byte *x, word stride) {
    for (word i=0;i<8192;i++)
        scratch[i]=x[(i%stride)*(8192/stride)+i/stride];
    for (word i=0;i<8192;i++) x[i]=scratch[i];
}

static inline __attribute__((always_inline)) void undo_guild(byte *x, byte op) {
    for (word i=0;i<8192;i++) {
        byte v=x[i];
        switch (op) {
            case 's': if (i>=4) v+=x[i-4]; break;
            case 'd': if (i) v+=x[i-1]; break;
            case 'x': if (i) v^=x[i-1]; break;
            case 'p': v++; break;
            case 't': v+=i>=256 && x[i-256]==1; break;
            case 'q': v+=(i>=256 && x[i-256]==15) ? 7 : 15; break;
            case 'g': v^=v>>1; v^=v>>2; v^=v>>4; break;
            case 'G': v^=v>>1; break;
            case 'f': v^=v>>2; v^=v>>4; break;
            case 'F': v^=v>>2; break;
        }
        x[i]=v;
    }
}
