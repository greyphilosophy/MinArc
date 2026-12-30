// Trusted encoder-generated plans live immediately after the OCM1 payload.
// Each block starts with zero history. Byte conversion implements mod 256.
for (U base=0, k=0; base<LENGTH; base+=16384, k+=3) {
    B *x=data_bytes.data()+pad+base;
    const B *p=packet+OPERATOR_PLAN+k;
    U tag=p[0], a=p[1], b=p[2];
    if (!tag) continue;
    for (U i=0; i<16384 && i<LENGTH-base; ++i) {
        U u=i<a ? 0 : x[i-a], v=i<b ? 0 : x[i-b];
        if (tag==2) {
            if (i & a) x[i]^=u;
        } else if (tag==3) {
            x[i]^=u;
        } else {
            x[i]+=tag==1 ? 2*u-v : tag==4 ? u+v : u-v;
        }
    }
}
