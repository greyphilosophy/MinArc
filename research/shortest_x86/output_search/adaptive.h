// Included only by output-rate. All state starts in zero-initialized BSS.
// Gain is in eighths of the fixed 2^-13 step. State follows each weight row.
typedef struct {
    U visits;
    int credit;
    int trace[24];
} RateState;
static RateState rates[512];

#if POLICY == 9
#ifdef SCREEN
#include <stdlib.h>
static int selected[3];
#else
static const int selected[3]={GLOBAL_GAIN,LOCAL_GAIN,CONTEXT_GAIN};
#endif
#endif

static void adaptive_learn(U row, int *x, int n, int error) {
    RateState *r=&rates[row];
    int *w=weights[row];
    int gain=8;
#if POLICY == 9
    gain = r->visits++ < 64 ? 16 : selected[row==0 ? 0 : row<256 ? 1 : 2];
#elif POLICY == 1
    // A newly encountered function learns faster.
    gain = r->visits < 64 ? 16 : r->visits < 1024 ? 10 : 6;
    ++r->visits;
#elif POLICY == 2
    // Limit the change in the log odds on a high-energy example.
    int energy=0;
    for (int j=0; j<n; ++j) energy+=x[j]*x[j];
    gain = energy<16384 ? 16 : energy<65536 ? 10 : energy<131072 ? 6 : 3;
#elif POLICY == 3
    // Favor persistent errors over individual surprises.
    int magnitude=error<0 ? -error : error;
    r->credit+=(magnitude-r->credit)/32;
    gain = r->credit<384 ? 4 : r->credit<1024 ? 7 : 11;
#else
    // Compare this gradient with a decaying trace on the same learned row.
    int agreement=0;
    for (int j=0; j<n; ++j) {
        int g=x[j]*error/4096;
        agreement+=r->trace[j]*g;
        r->trace[j]=g+(r->trace[j]*7)/8;
    }
    int direction=(agreement>0)-(agreement<0);
    r->credit=clip(r->credit+direction,64);
    gain=8+r->credit/10;
#if POLICY == 5
    // Faster adaptation on rare rows, independent of global history.
    if (r->visits++ < 128) gain=16;
#elif POLICY == 6
    // Double the base rate of the two specialized functions.
    if (row) gain*=2;
    else gain=(gain+1)/2;
#endif
#endif
    (void)r;
    for (int j=0; j<n; ++j) {
        int step=(x[j]*error*gain)/65536;
        w[j]=clip(w[j]+step,32767);
    }
}
