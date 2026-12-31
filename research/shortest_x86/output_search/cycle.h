// Fold complementary forecasts. Within each group of four cells the
// seed selects a successor permutation. Share signed residuals along edges.
static int error_sum[128];
static U cycle_step(U p, U y, int update) {
    int flip = p > 2048;
    int q = flip ? 4096-p : p;
    int i = (q-1)>>4;
    int j = (i & ~3) | ((i+CYCLE)&3);
    if (update) {
        int e = error_sum[i];
        error_sum[i] = e - e/256 + 4096*(int)(y^flip)-q;
        return 0;
    }
    q += (error_sum[i]+error_sum[j])/4096;
    if (q<1) q=1;
    if (q>4095) q=4095;
    return flip ? 4096-q : q;
}
