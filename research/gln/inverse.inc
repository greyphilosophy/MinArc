// Included inside start(), after OCM1 decoding. No external tables.
{
    B prev = 0;
    auto swap4 = [](B x) -> B { return (x << 4) | (x >> 4); };
#ifdef GLN_COEFF
    static constexpr B coeff[256] = {GLN_COEFF};
#endif
    for (U i = pad; i < LENGTH + pad; ++i) {
        B &x = data_bytes[i];
#if GLN_ROUTE == 1
        x = swap4(x);
#elif GLN_ROUTE == 2
        x += prev;
#elif GLN_ROUTE == 3
        x = swap4(swap4(x) + swap4(prev));
#elif GLN_ROUTE == 4 || GLN_ROUTE == 5
        x += coeff[prev];
#elif GLN_ROUTE == 6
        x *= 171;
#else
#error Unknown GLN route
#endif
        prev = x;
    }
}
