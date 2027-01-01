// Stream state starts in BSS. Length counts completed equal bytes only.
namespace runmodel {
using U = unsigned;
static U length, previous, prefix, k, forecast, cell, repeat;
static int bias[2*32*8*2];

static U bucket(U n) {
    U b = 0;
    while (n >= ((b&1) ? SECOND : FIRST)) {
        n /= (b&1) ? SECOND : FIRST;
        ++b;
    }
    return b;
}

static U predict(U p) {
    if (!prefix) { prefix=1; k=7; }
    cell=0;
    if (!length || (previous>>(k+1)) != prefix-(1u<<(7-k))) return p;
    // Continuation remains possible until the first mismatching bit.
    repeat=(previous>>k)&1;
    U q=repeat ? p : 32767-p;
    cell=1+8*bucket(length)+k;
    if (SPLIT && q>=16384) cell+=256;
    // Bound the update by distance to both endpoints, including p=0.
    U margin=q<16384 ? q : 32767-q;
    q=int(q)+(1LL*margin*bias[cell])/1048576;
    forecast=q;
    return repeat ? q : 32767-q;
}

static void learn(U y) {
    if (cell) {
        int e=(y==repeat ? 32767 : 0)-int(forecast);
        int v=bias[cell]+e/STEP;
        bias[cell]=v>1048576 ? 1048576 : v< -1048576 ? -1048576 : v;
    }
    prefix=2*prefix+y;
    if (k) --k;
    else {
        U c=prefix-256;
        length=c==previous ? length+1 : 1;
        previous=c;
        prefix=1;
        k=7;
    }
}
}
