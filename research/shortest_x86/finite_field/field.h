// Fit every GF(2) linear recurrence up to order three on the last
// 32 transitions. Ascending masks break ties toward lower degree.
static unsigned history, errors[8], seen;
static unsigned predict(unsigned mask) {
    unsigned x=history & mask;
    return (x ^ (x>>1) ^ (x>>2)) & 1;
}
static unsigned adjust(unsigned p, unsigned scale) {
    if (seen<35) return p;
    unsigned best=33, winner=0;
    for(unsigned m=0;m<8;++m) {
        unsigned count;
        asm("popcnt %1,%0":"=r"(count):"r"(errors[m]));
        if(count<best) best=count,winner=m;
    }
    if(best>2) return p;
    // Smooth the empirical success rate, mix at 1/16.
    unsigned target=(predict(winner)?33-best:1+best)*scale/34;
    return (15*p+target+8)/16;
}
static void observe(unsigned bit) {
    for(unsigned m=0;m<8;++m)
        errors[m]=2*errors[m]+(predict(m)^bit);
    history=2*history+bit;
    if(seen<35) ++seen;
}
