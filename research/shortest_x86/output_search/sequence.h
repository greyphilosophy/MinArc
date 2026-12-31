// Called before predicting byte pos. Every even position consumes the
// preceding completed big-endian word. No disassembly is assumed.
static U sequence(U *h, U n, U pos, U field, U phase, U a) {
    static U op, prior, operand, remaining, depth, history;
    static U next[4096];
    if (!phase && pos) {
        if (remaining) {
            operand=field;
            ++depth;
            --remaining;
        } else {
            next[history&4095]=field;
            // Keep a bounded two-opcode key for recurring phrases.
            history=hash((op<<16)|field);
            prior=op;
            op=field;
            depth=0;
            U mode=(op>>3)&7;
            remaining=(mode==5 || mode==6 || (mode==7 && (op&7)<=4));
#if BOUNDARY
            if ((op>>12)==6) remaining=(op&255)==0;
            else if ((op&63)==57 || ((op&63)==60 && ((op>>6)&3)==2))
                remaining=2;
#endif
        }
    }
    U role=(phase<<24)|(depth<<20)|((remaining!=0)<<19);
    h[n++]=role|op;
#if FEATURES & 1
    h[n++]=role|((op&0xf1f8)^((field-operand)&65535))|(a<<24);
#endif
#if FEATURES & 2
    h[n++]=role|(next[history&4095]&65535)|((prior>>12)<<26);
#endif
    (void)prior;
    (void)operand;
    (void)next;
    return n;
}
