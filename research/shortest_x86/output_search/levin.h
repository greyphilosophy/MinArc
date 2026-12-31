// Prefix choices: stop at the current model or descend with equal mass.
// Truncate at DEPTH. Leaves predict the same two output classes.
static struct History { U ones, n; } history[3][4096];
static U aggregate(U base, U y, int update) {
    U q = 0;
    for (int d=DEPTH; d>0; --d) {
        struct History *h = &history[d-1][base >> (12-4*d)];
        if (update) {
            h->ones += y;
            if (++h->n == 2048) {
                h->n >>= 1;
                h->ones >>= 1;
            }
        } else {
            // Smooth toward the original forecast with 32 pseudo-observations.
            U member = (4096*h->ones + 32*base + (h->n+32)/2)/(h->n+32);
            if (!member) member=1;
            if (member>4095) member=4095;
            q = d==DEPTH ? member : (member+q+1)/2;
        }
    }
    return (base+q+1)/2;
}
