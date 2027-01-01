#include "core/codec.h"
template U AC::code<false>(U,U);
template U AC::code<true>(U,U);
void finish(AC& a){a.finish();}
void check(AC& a){a.check_end();}

// Use the very same out-of-line symbols for encoder and decoder.
int main() {
    AC enc;
    vector<pair<U,U>> seq;
    U p, b;
    while (cin >> p >> b) {
        if (p > (1u<<30) || b > 1) abort();
        seq.emplace_back(p, b);
        enc.code<false>(p,b);
    }
    enc.finish();
    AC dec;
    dec.b.v = enc.b.v;
    dec.x = dec.b.get(32);
    for (auto entry : seq)
        if (dec.code<true>(entry.first) != entry.second) abort();
    dec.check_end();
    cout.write(reinterpret_cast<const char*>(enc.b.v.data()), enc.b.v.size());
}
